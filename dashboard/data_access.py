import json
from pathlib import Path

import pandas as pd


REQUIRED_FILES = (
    "summary.json",
    "daily_country.parquet",
    "daily_product.parquet",
    "monthly.parquet",
    "countries.parquet",
    "hourly.parquet",
    "returns_monthly.parquet",
    "top_products.parquet",
    "customers.parquet",
    "snapshot.parquet",
    "test_predictions.parquet",
    "test_predictions_all.parquet",
    "feature_weights.parquet",
)


def missing_processed_files(directory: Path) -> list[str]:
    return [name for name in REQUIRED_FILES if not (directory / name).is_file()]


def load_summary(directory: Path) -> dict:
    path = directory / "summary.json"
    if not path.is_file():
        raise FileNotFoundError(f"Processed project summary not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_processed(name: str, directory: Path) -> pd.DataFrame:
    allowed = {Path(file).stem for file in REQUIRED_FILES if file.endswith(".parquet")}
    if name not in allowed:
        raise ValueError(f"Unknown processed dataset: {name}")
    path = directory / f"{name}.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"Processed data file not found: {path}")
    frame = pd.read_parquet(path, engine="pyarrow")
    if "date" in frame.columns:
        frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    return frame


def export_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8-sig")
