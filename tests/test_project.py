import json
from io import BytesIO
from datetime import date, datetime
from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from dashboard.data_access import REQUIRED_FILES, export_csv, load_processed, missing_processed_files
from src.cleaning import classify, merge_sheets
from src.config import OUT, TEST_CUTOFF, TRAIN_CUTOFFS, VALID_CUTOFF, window_end
from src.model import _metrics
from src.rfm import labelled
from src.spark_utils import get_spark, SCHEMA

APP = str(Path(__file__).resolve().parents[1] / "dashboard/app.py")


@pytest.fixture(scope="module")
def spark():
    s = get_spark()
    yield s
    s.stop()


def row(inv, day, qty=1, price=2.0, code="12345", cid=1):
    return (inv, code, "x", qty, datetime(2011, *day, 12), price, cid, "United Kingdom")


def expected_compact_money(value):
    amount = float(value)
    if abs(amount) >= 1_000_000:
        return f"£{amount / 1_000_000:,.2f}M"
    if abs(amount) >= 1_000:
        return f"£{amount / 1_000:,.1f}K"
    return f"£{amount:,.2f}"


def test_classification(spark):
    rows = [row("1", (1, 1)), row("C2", (1, 1), -1), row("3", (1, 1), price=0.0),
            row("4", (1, 1), code="POST"), row("A5", (1, 1))]
    got = [r.disposition for r in classify(spark.createDataFrame(rows, SCHEMA)).orderBy("invoice").collect()]
    assert got == ["sale", "zero_or_nonpositive", "non_merchandise", "accounting_adjustment",
                   "cancellation_or_return"]


def test_overlap_removed_once(spark):
    a = spark.createDataFrame([row("1", (1, 1)), row("2", (1, 5))], SCHEMA)
    b = spark.createDataFrame([row("2", (1, 5)), row("3", (1, 9))], SCHEMA)
    merged, stats = merge_sheets(a, b)
    assert merged.count() == 3 and stats["overlap_rows_removed"] == 1


def test_no_leakage_and_window_boundaries(spark):
    rows = [row("1", (10, 10)), row("2", (12, 9)), row("3", (10, 10), cid=2),
            row("4", (10, 11), cid=2), row("5", (10, 11), cid=3)]
    df = classify(spark.createDataFrame(rows, SCHEMA))
    out = labelled(df, TEST_CUTOFF, window_end(TEST_CUTOFF)).toPandas().set_index("customer_id")
    assert sorted(out.index) == [1, 2]  # customer 3 has no history before the cutoff
    assert out.repurchased.tolist() == [1, 1] and (out.frequency == 1).all()


def test_split_order():
    assert (window_end(TEST_CUTOFF) - TEST_CUTOFF).days == 59
    assert all(window_end(c) < VALID_CUTOFF for c in TRAIN_CUTOFFS)
    assert window_end(VALID_CUTOFF) < TEST_CUTOFF


def test_outputs_reconcile():
    s = json.loads((OUT / "summary.json").read_text())
    assert s["raw_rows"] == 1067371
    assert s["raw_rows"] - s["overlap_rows_removed"] - s["exact_duplicates_removed"] == s["rows_after_dedup"]
    assert sum(v["rows"] for v in s["disposition"].values()) == s["rows_after_dedup"]
    for name in ["daily_country", "daily_product", "monthly", "countries"]:
        assert pd.read_parquet(OUT / f"{name}.parquet").revenue.sum() == pytest.approx(s["revenue"], abs=1)
    all_predictions = pd.read_parquet(OUT / "test_predictions_all.parquet")
    assert set(all_predictions.model) == {"logistic_regression", "random_forest"}
    for model_name, metrics in s["model"]["test"].items():
        if model_name == "recency_baseline":
            continue
        predictions = all_predictions[all_predictions.model == model_name]
        assert len(predictions) == s["model"]["test_rows"]
        assert predictions.score.between(0, 1).all()
        assert sum(map(sum, metrics["confusion_matrix"])) == len(predictions)
    assert sum(s["model"]["class_distribution"]["test"][key] for key in ("negative", "positive")) == \
        s["model"]["test_rows"]


def test_model_binary_metrics():
    predictions = pd.DataFrame({
        "customer_id": [1, 2, 3, 4],
        "repurchased": [0, 0, 1, 1],
        "score": [0.1, 0.8, 0.4, 0.9],
    })
    result = _metrics(predictions)
    assert result["accuracy"] == 0.5
    assert result["precision"] == result["recall"] == result["f1"] == 0.5
    assert result["confusion_matrix"] == [[1, 1], [1, 1]]
    assert result["roc_auc"] == 0.75


def test_model_metrics_reject_single_class():
    predictions = pd.DataFrame({"customer_id": [1, 2], "repurchased": [0, 0], "score": [0.1, 0.2]})
    with pytest.raises(ValueError, match="both target classes"):
        _metrics(predictions)


def test_processed_path_validation_and_csv_export(tmp_path):
    missing = missing_processed_files(tmp_path)
    assert missing == list(REQUIRED_FILES)
    with pytest.raises(FileNotFoundError, match="not found"):
        load_processed("daily_country", tmp_path)
    with pytest.raises(ValueError, match="Unknown processed dataset"):
        load_processed("../outside", tmp_path)

    frame = pd.DataFrame({"country": ["France"], "revenue": [12.5]})
    payload = export_csv(frame)
    assert payload.startswith(b"\xef\xbb\xbf")
    pd.testing.assert_frame_equal(pd.read_csv(BytesIO(payload)), frame)


def app(page="Executive Overview"):
    at = AppTest.from_file(APP, default_timeout=90).run()
    assert not at.exception
    if page != "Executive Overview":
        at.radio(key="active_section").set_value(page).run()
        assert not at.exception
    return at


@pytest.mark.parametrize(("page", "chart_count"), [
    ("Executive Overview", 2),
    ("Sales Analytics", 3),
    ("Product Analytics", 2),
    ("Customer Segmentation", 3),
    ("Repurchase Analysis", 1),
    ("Machine Learning Performance", 4),
    ("Data Quality and Methodology", 1),
])
def test_dashboard_pages_render(page, chart_count):
    at = app(page)
    assert len(at.get("plotly_chart")) == chart_count
    assert len(at.get("download_button")) == 1


def test_overview_kpis_use_filtered_processed_data():
    at = app()
    daily = pd.read_parquet(OUT / "daily_country.parquet")
    summary = json.loads((OUT / "summary.json").read_text())
    assert at.metric[0].value == expected_compact_money(summary["revenue"])
    assert at.metric[1].value == f"{int(daily.orders.sum()):,}"


def test_sales_country_and_date_filters():
    daily = pd.read_parquet(OUT / "daily_country.parquet")
    at = app("Sales Analytics")
    at.multiselect(key="sales_countries").select("France").run()
    france_revenue = daily[daily.country == "France"].revenue.sum()
    assert at.metric[0].value == expected_compact_money(france_revenue)
    at = app("Sales Analytics")
    at.date_input(key="sales_dates").set_value((date(2011, 1, 1), date(2011, 1, 31))).run()
    jan = daily[pd.to_datetime(daily.date).dt.strftime("%Y-%m") == "2011-01"]
    assert at.metric[0].value == expected_compact_money(jan.revenue.sum())


def test_product_filter_and_reset_button():
    products = pd.read_parquet(OUT / "daily_product.parquet")
    code = pd.read_parquet(OUT / "top_products.parquet").iloc[0].stock_code
    at = app("Product Analytics")
    at.multiselect(key="product_codes").select(code).run()
    expected = products[products.stock_code == code].revenue.sum()
    assert at.metric[0].value == expected_compact_money(expected)

    at = app("Sales Analytics")
    at.date_input(key="sales_dates").set_value((date(2011, 1, 1), date(2011, 1, 31))).run()
    at.button(key="reset_all").click().run()
    assert at.date_input(key="sales_dates").value == (
        pd.to_datetime(daily_date_min()).date(), pd.to_datetime(daily_date_max()).date())


def daily_date_min():
    return pd.read_parquet(OUT / "daily_country.parquet").date.min()


def daily_date_max():
    return pd.read_parquet(OUT / "daily_country.parquet").date.max()


def test_customer_repurchase_and_model_filters():
    customers = pd.read_parquet(OUT / "customers.parquet")
    at = app("Customer Segmentation")
    at.multiselect(key="customer_segments").select("Champions").run()
    assert at.metric[0].value == f"{int((customers.segment == 'Champions').sum()):,}"
    at.slider(key="customer_recency").set_value((1, 30)).run()
    assert not at.exception
    expected_customers = customers[
        customers.recency.between(1, 30) & customers.segment.eq("Champions")]
    assert at.metric[0].value == f"{len(expected_customers):,}"
    assert at.metric[1].value == expected_compact_money(expected_customers.monetary.sum())

    at = app("Repurchase Analysis")
    at.multiselect(key="repurchase_segments").select("Hibernating").run()
    assert not at.exception
    at = app("Machine Learning Performance")
    at.multiselect(key="ml_models").select("logistic_regression").run()
    assert not at.exception
    assert len(at.get("plotly_chart")) == 4
    model_summary = json.loads((OUT / "summary.json").read_text())["model"]
    selected_metrics = model_summary["test"][model_summary["chosen"]]
    assert at.metric[1].value == f"{selected_metrics['roc_auc']:.3f}"
    assert at.metric[2].value == f"{selected_metrics['pr_auc']:.3f}"


def test_sales_empty_selection_shows_empty_state():
    at = app("Sales Analytics")
    at.date_input(key="sales_dates").set_value((date(2009, 12, 1), date(2009, 12, 1))).run()
    at.multiselect(key="sales_countries").select("Belgium").run()
    assert not at.exception
    assert any("No sales records match" in item.value for item in at.info)


def test_repurchase_kpis_match_segment_filter():
    snapshot = pd.read_parquet(OUT / "snapshot.parquet")
    segment = snapshot.segment.value_counts().index[0]
    expected = snapshot[snapshot.segment == segment]

    at = app("Repurchase Analysis")
    at.multiselect(key="repurchase_segments").select(segment).run()
    assert not at.exception
    assert at.metric[0].value == f"{len(expected):,}"
    assert at.metric[1].value == f"{int(expected.repurchased.sum()):,}"
    assert at.metric[2].value == f"{expected.repurchased.mean():.1%}"


def test_ml_empty_model_selection_has_empty_curve_state():
    at = app("Machine Learning Performance")
    at.multiselect(key="ml_models").set_value([]).run()
    assert not at.exception
    assert len(at.get("plotly_chart")) == 2
    assert any("Select at least one model" in item.value for item in at.info)
