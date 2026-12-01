"""RAG over clinic policy markdown files.

Loads data/policies/*.md, chunks them, builds a TF-IDF matrix, and searches with
FAISS when installed (numpy cosine fallback otherwise). Every hit returns a source.
"""

from __future__ import annotations

import logging
import pickle
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from ..config import POLICIES_DIR, RAG_INDEX_DIR, RAG_TOP_K
from ..models import PolicyChunk

logger = logging.getLogger("slotsaver.rag")

# Below this cosine score we treat the question as a "no match".
MIN_SCORE = 0.08

_vectorizer: TfidfVectorizer | None = None
_matrix = None  # scipy sparse or ndarray
_chunk_ids: list[int] = []
_faiss_index = None


@dataclass
class RagHit:
    source_file: str
    title: str
    chunk_index: int
    score: float
    content: str


def _split_chunks(text: str, max_chars: int = 700) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        if buf and len(buf) + len(para) + 2 > max_chars:
            chunks.append(buf.strip())
            buf = para
        else:
            buf = f"{buf}\n\n{para}" if buf else para
    if buf.strip():
        chunks.append(buf.strip())
    return chunks or [text.strip()]


def _title_from_file(path: Path, body: str) -> str:
    for line in body.splitlines():
        if line.startswith("#"):
            return line.lstrip("#").strip()
    return path.stem.replace("-", " ").replace("_", " ").title()


def load_policy_files(policies_dir: Path | None = None) -> list[tuple[str, str, str]]:
    """Return list of (source_file, title, chunk_text)."""
    root = policies_dir or POLICIES_DIR
    if not root.exists():
        logger.warning("Policies folder missing: %s", root)
        return []

    rows: list[tuple[str, str, str]] = []
    for path in sorted(root.glob("*.md")):
        body = path.read_text(encoding="utf-8")
        title = _title_from_file(path, body)
        for i, chunk in enumerate(_split_chunks(body)):
            rows.append((path.name, title if i == 0 else f"{title} (part {i + 1})", chunk))
    return rows


def sync_policy_chunks(db: Session, policies_dir: Path | None = None) -> int:
    """Replace policy_chunks rows from markdown files. Returns chunk count."""
    rows = load_policy_files(policies_dir)
    db.query(PolicyChunk).delete()
    per_file: dict[str, int] = {}
    for source_file, title, content in rows:
        idx = per_file.get(source_file, 0)
        per_file[source_file] = idx + 1
        db.add(
            PolicyChunk(
                source_file=source_file,
                title=title,
                chunk_index=idx,
                content=content,
            )
        )
    db.commit()
    return len(rows)


def _try_faiss(vectors: np.ndarray):
    try:
        import faiss  # type: ignore
    except ImportError:
        return None
    # TF-IDF rows are L2-normalized below so inner product == cosine.
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors.astype(np.float32))
    return index


def build_index(db: Session) -> int:
    """Build TF-IDF (+ FAISS if available) from policy_chunks. Persists to RAG_INDEX_DIR."""
    global _vectorizer, _matrix, _chunk_ids, _faiss_index

    chunks = db.query(PolicyChunk).order_by(PolicyChunk.id).all()
    if not chunks:
        _vectorizer, _matrix, _chunk_ids, _faiss_index = None, None, [], None
        logger.warning("No policy chunks to index")
        return 0

    texts = [c.content for c in chunks]
    _chunk_ids = [c.id for c in chunks]
    _vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=5000)
    sparse = _vectorizer.fit_transform(texts)
    dense = sparse.astype(np.float32).toarray()
    # L2 normalize for cosine via inner product
    norms = np.linalg.norm(dense, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    dense = dense / norms
    _matrix = dense
    _faiss_index = _try_faiss(dense)

    RAG_INDEX_DIR.mkdir(parents=True, exist_ok=True)
    with open(RAG_INDEX_DIR / "vectorizer.pkl", "wb") as f:
        pickle.dump(_vectorizer, f)
    np.save(RAG_INDEX_DIR / "matrix.npy", dense)
    with open(RAG_INDEX_DIR / "chunk_ids.pkl", "wb") as f:
        pickle.dump(_chunk_ids, f)
    if _faiss_index is not None:
        import faiss  # type: ignore

        faiss.write_index(_faiss_index, str(RAG_INDEX_DIR / "index.faiss"))
        logger.info("RAG index built with FAISS (%s chunks)", len(chunks))
    else:
        logger.info("RAG index built with numpy cosine fallback (%s chunks)", len(chunks))
    return len(chunks)


def ensure_index(db: Session) -> int:
    """Load index from disk if present; otherwise sync policies and build."""
    global _vectorizer, _matrix, _chunk_ids, _faiss_index

    if _vectorizer is not None and _matrix is not None and _chunk_ids:
        return len(_chunk_ids)

    vec_path = RAG_INDEX_DIR / "vectorizer.pkl"
    mat_path = RAG_INDEX_DIR / "matrix.npy"
    ids_path = RAG_INDEX_DIR / "chunk_ids.pkl"
    if vec_path.exists() and mat_path.exists() and ids_path.exists():
        with open(vec_path, "rb") as f:
            _vectorizer = pickle.load(f)
        _matrix = np.load(mat_path)
        with open(ids_path, "rb") as f:
            _chunk_ids = pickle.load(f)
        faiss_path = RAG_INDEX_DIR / "index.faiss"
        if faiss_path.exists():
            try:
                import faiss  # type: ignore

                _faiss_index = faiss.read_index(str(faiss_path))
            except ImportError:
                _faiss_index = None
        return len(_chunk_ids)

    if db.query(PolicyChunk).count() == 0:
        sync_policy_chunks(db)
    return build_index(db)


def reindex(db: Session, policies_dir: Path | None = None) -> int:
    sync_policy_chunks(db, policies_dir)
    return build_index(db)


def _search_vectors(query_vec: np.ndarray, top_k: int) -> list[tuple[int, float]]:
    """Return list of (row_index, score)."""
    global _matrix, _faiss_index
    if _matrix is None or len(_matrix) == 0:
        return []

    q = query_vec.astype(np.float32)
    q_norm = np.linalg.norm(q)
    if q_norm > 0:
        q = q / q_norm

    if _faiss_index is not None:
        scores, indices = _faiss_index.search(q.reshape(1, -1), min(top_k, len(_matrix)))
        return [(int(i), float(s)) for i, s in zip(indices[0], scores[0], strict=False) if i >= 0]

    scores = (_matrix @ q.ravel()).tolist()
    ranked = sorted(enumerate(scores), key=lambda x: -x[1])[:top_k]
    return ranked


def query(db: Session, question: str, top_k: int | None = None) -> dict:
    ensure_index(db)
    k = top_k or RAG_TOP_K

    if _vectorizer is None or _matrix is None or not _chunk_ids:
        return {
            "question": question,
            "match": False,
            "answer": "No policy documents are indexed yet.",
            "sources": [],
        }

    q_sparse = _vectorizer.transform([question])
    q_dense = q_sparse.astype(np.float32).toarray()[0]
    hits_raw = _search_vectors(q_dense, k)

    sources: list[RagHit] = []
    for row_idx, score in hits_raw:
        if score < MIN_SCORE:
            continue
        chunk_id = _chunk_ids[row_idx]
        chunk = db.get(PolicyChunk, chunk_id)
        if chunk is None:
            continue
        sources.append(
            RagHit(
                source_file=chunk.source_file,
                title=chunk.title,
                chunk_index=chunk.chunk_index,
                score=round(float(score), 4),
                content=chunk.content,
            )
        )

    if not sources:
        return {
            "question": question,
            "match": False,
            "answer": "No match in clinic policy documents for that question.",
            "sources": [],
        }

    # Short answer: top chunk, with a clear source line (LLM synthesis is Pratik's job).
    top = sources[0]
    answer = f"{top.content}\n\n(Source: {top.source_file} — {top.title})"
    return {
        "question": question,
        "match": True,
        "answer": answer,
        "sources": [
            {
                "source_file": s.source_file,
                "title": s.title,
                "chunk_index": s.chunk_index,
                "score": s.score,
                "content": s.content,
            }
            for s in sources
        ],
    }
