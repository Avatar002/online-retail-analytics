from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_XLSX = ROOT / "data/raw/online_retail_II.xlsx"
INTERIM = ROOT / "data/interim"
OUT = ROOT / "data/processed"
HORIZON = 60  # days, both boundary dates counted
TEST_CUTOFF = date(2011, 10, 11)  # window = 2011-10-11 .. 2011-12-09 (last date in data)
VALID_CUTOFF = date(2011, 8, 11)
TRAIN_CUTOFFS = [date(2010, 10, 11), date(2011, 4, 11), date(2011, 6, 11)]
FEATURES = ["recency", "frequency", "monetary", "tenure", "avg_order_value", "products", "orders_90d"]


def window_end(cutoff):
    return cutoff + timedelta(days=HORIZON - 1)
