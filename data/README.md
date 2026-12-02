# Data

- `download.py` (Amal): downloads the Kaggle dataset into `data/raw/` (ignored by Git).
- `backend/app/seed.py`: creates the synthetic patients, appointments and waitlist.
- `policies/` (Jatin): short clinic policy documents for RAG. Reindex with `POST /rag/reindex` after edits.
- `rag_index/` (generated, gitignored): TF-IDF / FAISS files built from `policies/`.

No real personal data in this repo.