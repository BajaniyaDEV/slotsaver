"""Get the Kaggle "Medical Appointment No Shows" CSV into data/raw/.

    python data/download.py

Uses the Kaggle API if it's installed and you have a token in ~/.kaggle/kaggle.json.
Otherwise it tells you where to download the file by hand.
"""

import shutil
import sys
import zipfile
from pathlib import Path

DATASET = "joniarroba/noshowappointments"
FILENAME = "KaggleV2-May-2016.csv"
RAW_DIR = Path(__file__).resolve().parent / "raw"
EXPECTED_ROWS = 110_527


def manual_steps() -> str:
    return (
        f"Download it by hand:\n"
        f"  1. Open https://www.kaggle.com/datasets/{DATASET} (free account needed)\n"
        f"  2. Click Download, unzip, and put {FILENAME} in {RAW_DIR}\n"
    )


def check(path: Path) -> None:
    with path.open(encoding="utf-8") as f:
        rows = sum(1 for _ in f) - 1
    print(f"{path.name}: {rows:,} rows")
    if rows != EXPECTED_ROWS:
        print(f"  warning: expected {EXPECTED_ROWS:,} rows, is this the right file?")


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / FILENAME
    if target.exists():
        check(target)
        return 0

    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        print("Kaggle package not installed (pip install kaggle).\n" + manual_steps())
        return 1

    api = KaggleApi()
    try:
        api.authenticate()
    except Exception as exc:  # noqa: BLE001 - kaggle raises plain exceptions for a missing token
        print(f"Kaggle login failed: {exc}\n" + manual_steps())
        return 1

    api.dataset_download_files(DATASET, path=RAW_DIR, quiet=False)
    for zipped in RAW_DIR.glob("*.zip"):
        with zipfile.ZipFile(zipped) as zf:
            zf.extractall(RAW_DIR)
        zipped.unlink()
    # Older versions of the dataset used a different file name.
    if not target.exists():
        found = next(RAW_DIR.glob("*.csv"), None)
        if found is None:
            print("Download finished but no CSV was found.\n" + manual_steps())
            return 1
        shutil.move(found, target)

    check(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
