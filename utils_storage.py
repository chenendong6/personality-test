from pathlib import Path
from datetime import datetime

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data" / "storage"
CSV_PATH = DATA_DIR / "responses.csv"


def ensure_storage_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def save_response_row(payload):
    ensure_storage_dir()
    df = pd.DataFrame([payload])
    if CSV_PATH.exists():
        df.to_csv(CSV_PATH, mode="a", index=False, header=False, encoding="utf-8-sig")
    else:
        df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    return CSV_PATH
