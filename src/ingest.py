"""Stream both Excel sheets to CSV without modifying the raw workbook."""
import csv, json, hashlib
import openpyxl
from .config import RAW_XLSX, INTERIM

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
COLUMNS = ["invoice", "stock_code", "description", "quantity", "invoice_ts", "price", "customer_id", "country"]


def download():
    if RAW_XLSX.exists():
        return
    import io, urllib.request, zipfile
    try:
        RAW_XLSX.parent.mkdir(parents=True, exist_ok=True)
        blob = urllib.request.urlopen(URL, timeout=120).read()
        zipfile.ZipFile(io.BytesIO(blob)).extractall(RAW_XLSX.parent)
    except Exception as exc:
        raise SystemExit(f"Download failed ({exc}). Download {URL} manually and put "
                         f"online_retail_II.xlsx in {RAW_XLSX.parent}")


def ingest(force=False):
    download()
    INTERIM.mkdir(parents=True, exist_ok=True)
    meta_path = INTERIM / "ingest.json"
    if meta_path.exists() and not force:
        return json.loads(meta_path.read_text())
    wb = openpyxl.load_workbook(RAW_XLSX, read_only=True)
    sheets = {}
    for i, ws in enumerate(wb, 1):
        rows = ws.iter_rows(values_only=True)
        header = next(rows)
        assert len(header) == 8, f"Unexpected schema: {header}"
        n = 0
        with open(INTERIM / f"sheet{i}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(COLUMNS)
            for r in rows:
                r = list(r)
                r[4] = r[4].strftime("%Y-%m-%d %H:%M:%S")
                if r[6] is not None:
                    r[6] = int(r[6])
                w.writerow(["" if v is None else v for v in r])
                n += 1
        sheets[ws.title] = n
    meta = {"sheets": sheets, "sha256": hashlib.sha256(RAW_XLSX.read_bytes()).hexdigest()}
    meta_path.write_text(json.dumps(meta, indent=2))
    return meta
