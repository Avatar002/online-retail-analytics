import os, sys
import ctypes
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, types as T
from .config import INTERIM, OUT

SCHEMA = T.StructType([T.StructField(n, t) for n, t in [
    ("invoice", T.StringType()), ("stock_code", T.StringType()), ("description", T.StringType()),
    ("quantity", T.IntegerType()), ("invoice_ts", T.TimestampType()), ("price", T.DoubleType()),
    ("customer_id", T.IntegerType()), ("country", T.StringType())]])


def _windows_short_path(path):
    if os.name != "nt" or not any(char in path for char in " ()"):
        return path
    get_short_path = ctypes.WinDLL("kernel32", use_last_error=True).GetShortPathNameW
    get_short_path.argtypes = (ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint)
    get_short_path.restype = ctypes.c_uint
    buffer = ctypes.create_unicode_buffer(32768)
    if not get_short_path(path, buffer, len(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())
    short_path = buffer.value
    if any(char in short_path for char in " ()"):
        raise OSError(f"Windows short paths are unavailable for Spark path: {path}")
    return short_path


def get_spark():
    if os.name == "nt":
        import pyspark
        python = _windows_short_path(os.environ.get("PYSPARK_PYTHON", sys.executable))
        driver_python = _windows_short_path(os.environ.get("PYSPARK_DRIVER_PYTHON", python))
        spark_home = _windows_short_path(os.environ.get(
            "SPARK_HOME", str(Path(pyspark.__file__).resolve().parent)))
        os.environ.update({
            "PYSPARK_PYTHON": python,
            "PYSPARK_DRIVER_PYTHON": driver_python,
            "SPARK_HOME": spark_home,
        })
    else:
        os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
        os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    spark = (SparkSession.builder.master("local[*]").appName("online-retail-ii")
             .config("spark.driver.memory", "2g").config("spark.sql.shuffle.partitions", "8")
             .config("spark.driver.host", "127.0.0.1").config("spark.sql.session.timeZone", "UTC")
             .config("spark.ui.showConsoleProgress", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def read_sheet(spark, i):
    return spark.read.csv(str(INTERIM / f"sheet{i}.csv"), header=True, schema=SCHEMA,
                          multiLine=True, quote='"', escape='"', mode="FAILFAST")


def save(df, name):
    """Write through pandas so Windows does not need Hadoop winutils."""
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = df.toPandas() if hasattr(df, "toPandas") else df
    pdf.to_parquet(OUT / f"{name}.parquet", index=False)
    return pdf
