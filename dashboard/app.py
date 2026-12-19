from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dashboard.data_access import load_processed, load_summary as read_summary
from dashboard.data_access import export_csv as make_csv
from dashboard.data_access import missing_processed_files


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
PAGES = [
    "Executive Overview",
    "Sales Analytics",
    "Product Analytics",
    "Customer Segmentation",
    "Repurchase Analysis",
    "Machine Learning Performance",
    "Data Quality and Methodology",
]
FILTER_KEYS = (
    "overview_dates", "overview_countries",
    "sales_dates", "sales_countries",
    "product_dates", "product_countries", "product_codes",
    "customer_segments", "customer_recency",
    "repurchase_segments", "ml_models", "ml_selected_model",
)
NAVY = "#102A43"
TEAL = "#0F8B8D"
BLUE = "#2878A5"
GOLD = "#D49B32"
PALETTE = [TEAL, NAVY, BLUE, GOLD, "#7656A5", "#4A9A75", "#B85C5C"]

st.set_page_config(
    page_title="Online Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
    <style>
    :root {
        --navy: #102A43;
        --teal: #0F8B8D;
        --ink: #243B53;
        --muted: #627D98;
        --canvas: #F3F7FA;
        --line: #D9E2EC;
    }
    .stApp { background: var(--canvas); color: var(--ink); }
    [data-testid="stMainBlockContainer"] { max-width: 1540px; padding-top: 1.5rem; }
    [data-testid="stSidebar"] { background: var(--navy); }
    [data-testid="stSidebar"] * { color: #F0F6FA; }
    [data-testid="stSidebar"] [data-testid="stDateInput"] input {
        color: var(--ink) !important; -webkit-text-fill-color: var(--ink);
        background: #FFFFFF !important;
    }
    [data-testid="stSidebar"] [data-testid="stDateInput"] [role="spinbutton"] {
        color: var(--ink) !important;
    }
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] input[role="combobox"] {
        color: var(--ink) !important; -webkit-text-fill-color: var(--ink);
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        color: var(--ink) !important; background: #FFFFFF !important;
        border-color: var(--line) !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: var(--ink) !important; -webkit-text-fill-color: var(--ink);
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label { padding: .18rem 0; }
    [data-testid="stSidebar"] [data-testid="stButton"] button {
        border: 1px solid #5B7891; background: #193B57; color: #FFFFFF;
    }
    [data-testid="stSidebar"] [data-testid="stButton"] button:hover {
        border-color: #57C7C4; color: #FFFFFF;
    }
    [data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid var(--line); border-radius: 14px;
        padding: 1rem 1.15rem; box-shadow: 0 3px 12px rgba(16, 42, 67, .045);
    }
    [data-testid="stMetricLabel"] {
        color: var(--muted); font-weight: 600; font-size: .72rem;
        white-space: normal; line-height: 1.2;
    }
    [data-testid="stMetricValue"] { color: var(--navy); font-size: 1rem; }
    [data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {
        background: #FFFFFF; border: 1px solid var(--line); border-radius: 14px;
        padding: .25rem; box-shadow: 0 3px 12px rgba(16, 42, 67, .035);
    }
    .brand { color: #FFFFFF; font-size: 1.18rem; font-weight: 750; letter-spacing: .02em; }
    .brand-sub { color: #B7CBD9; font-size: .78rem; margin-top: -.25rem; }
    .hero {
        background: linear-gradient(115deg, #102A43 0%, #174F68 72%, #0F8B8D 100%);
        border-radius: 18px; padding: 1.55rem 1.8rem; margin: .15rem 0 1.2rem;
        color: #FFFFFF; box-shadow: 0 8px 22px rgba(16, 42, 67, .14);
    }
    .hero .eyebrow { color: #8FE0DA; font-size: .72rem; font-weight: 750; letter-spacing: .13em; }
    .hero h1 { color: #FFFFFF; margin: .25rem 0 .35rem; font-size: 2rem; }
    .hero p { color: #E1EDF4; margin: 0; max-width: 1000px; }
    .insight {
        background: #E8F5F4; border-left: 4px solid var(--teal); border-radius: 8px;
        padding: .85rem 1rem; color: var(--ink); margin: .35rem 0 .8rem;
    }
    .subtle { color: var(--muted); font-size: .88rem; }
    div[data-testid="stDownloadButton"] button {
        border-color: var(--teal); color: var(--teal); font-weight: 650;
    }
    @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] { padding: .8rem .7rem; }
        .hero { padding: 1.1rem; }
        .hero h1 { font-size: 1.55rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_summary():
    return read_summary(OUT)


@st.cache_data(show_spinner="Loading processed analytics...")
def load_data(name: str) -> pd.DataFrame:
    return load_processed(name, OUT)


def money(value, decimals=0):
    return f"£{float(value):,.{decimals}f}"


def compact_money(value):
    amount = float(value)
    if abs(amount) >= 1_000_000:
        return f"£{amount / 1_000_000:,.2f}M"
    if abs(amount) >= 1_000:
        return f"£{amount / 1_000:,.1f}K"
    return money(amount, 2)


def hero(title, subtitle, eyebrow):
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{eyebrow}</div>'
        f"<h1>{title}</h1><p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )


def chart(fig, key, height=390):
    fig.update_layout(
        template="plotly_white",
        colorway=PALETTE,
        font={"family": "Aptos, Segoe UI, sans-serif", "color": NAVY, "size": 12},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        margin={"l": 22, "r": 18, "t": 58, "b": 24},
        height=height,
        hoverlabel={"bgcolor": "#FFFFFF", "font_color": NAVY},
        legend={"orientation": "h", "y": -0.22, "title": ""},
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E9EFF4", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#E9EFF4", zeroline=False)
    st.plotly_chart(fig, use_container_width=True, key=key)


def export_csv(label, frame, filename, key):
    st.download_button(
        label,
        data=make_csv(frame),
        file_name=filename,
        mime="text/csv",
        key=key,
        use_container_width=True,
    )


def date_filter(daily, key, countries_key):
    low, high = daily.date.min().date(), daily.date.max().date()
    value = st.sidebar.date_input(
        "Date range",
        value=(low, high),
        min_value=low,
        max_value=high,
        key=key,
    )
    if isinstance(value, (tuple, list)):
        start = value[0] if value and value[0] is not None else low
        end = value[-1] if value and value[-1] is not None else high
    elif value is not None:
        start = end = value
    else:
        start, end = low, high
    if start > end:
        start, end = end, start
    countries = st.sidebar.multiselect(
        "Country",
        sorted(daily.country.dropna().unique()),
        key=countries_key,
        help="Applies to sales and product results on this page.",
    )
    return pd.Timestamp(start), pd.Timestamp(end), countries


def filter_sales(frame, start, end, countries):
    selected = frame[frame.date.between(start, end)]
    if countries:
        selected = selected[selected.country.isin(countries)]
    return selected


def section_title(title, note=None):
    st.subheader(title)
    if note:
        st.markdown(f'<p class="subtle">{note}</p>', unsafe_allow_html=True)


missing_files = missing_processed_files(OUT)
if missing_files:
    st.error("Processed project results are incomplete.")
    st.write("Missing files: " + ", ".join(missing_files))
    st.caption("The dashboard will not start Spark or rebuild data automatically.")
    st.code("python -m src.pipeline")
    st.stop()

summary = load_summary()
daily_country = load_data("daily_country")
date_min = daily_country.date.min().date()
date_max = daily_country.date.max().date()

with st.sidebar:
    st.markdown('<div class="brand">NORTHSTAR</div><div class="brand-sub">RETAIL INTELLIGENCE</div>',
                unsafe_allow_html=True)
    st.divider()
    page = st.radio("Workspace", PAGES, key="active_section", label_visibility="collapsed")
    st.divider()
    if st.button("Reset all filters", use_container_width=True, key="reset_all"):
        for filter_key in FILTER_KEYS:
            st.session_state.pop(filter_key, None)
        st.rerun()
    st.caption("Sales filters affect sales and product views. Customer and model views use fixed analytical windows.")


if page == "Executive Overview":
    start, end, countries = date_filter(daily_country, "overview_dates", "overview_countries")
    data = filter_sales(daily_country, start, end, countries)
    hero(
        "Online Retail Intelligence",
        "A decision-ready view of sales, product performance, customer value and 60-day repurchase behavior.",
        "EXECUTIVE OVERVIEW",
    )
    st.caption(f"Sales view: {start:%d %b %Y} – {end:%d %b %Y} · "
               f"{len(countries) if countries else 'All'} countries · filters apply to this page only.")
    if data.empty:
        st.info("No sales records match this date and country selection.")
    else:
        revenue = data.revenue.sum()
        orders = int(data.orders.sum())
        units = int(data.units.sum())
        kpis = st.columns(4)
        kpis[0].metric("Gross sales", compact_money(revenue),
                       help=f"Exact gross sales: {money(revenue, 2)}")
        kpis[1].metric("Orders", f"{orders:,}")
        kpis[2].metric("Units", f"{units:,}")
        kpis[3].metric("Sales / order", money(revenue / orders, 2) if orders else "—")
        monthly = data.assign(month=data.date.dt.to_period("M").astype(str)).groupby(
            "month", as_index=False).revenue.sum()
        country_totals = data.groupby("country", as_index=False).revenue.sum().nlargest(10, "revenue")
        left, right = st.columns([1.5, 1])
        with left:
            section_title("Sales trajectory", "Gross sales by month; the final month may be partial.")
            fig = px.line(monthly, x="month", y="revenue", markers=True, hover_data={"revenue": ":,.0f"})
            fig.update_xaxes(type="category", title="")
            fig.update_yaxes(title="Gross sales (£)", tickprefix="£", tickformat=",.0f")
            chart(fig, "overview_monthly", 360)
        with right:
            section_title("Leading markets", "Countries ranked by filtered gross sales.")
            fig = px.bar(country_totals.sort_values("revenue"), x="revenue", y="country",
                         orientation="h", hover_data={"revenue": ":,.0f"})
            fig.update_xaxes(title="Gross sales (£)", tickprefix="£", tickformat=",.0f")
            fig.update_yaxes(title="")
            chart(fig, "overview_country_chart", 360)
        if not country_totals.empty:
            leader = country_totals.iloc[0]
            st.markdown(
                f'<div class="insight"><b>Business signal:</b> {leader.country} leads this selection '
                f'with {money(leader.revenue)} in gross sales. Returns are tracked separately and are '
                f'not netted from these sales figures.</div>',
                unsafe_allow_html=True,
            )
        export_csv("Export filtered sales summary", data, "filtered_sales_daily.csv", "overview_export")

elif page == "Sales Analytics":
    start, end, countries = date_filter(daily_country, "sales_dates", "sales_countries")
    data = filter_sales(daily_country, start, end, countries)
    hero("Sales Analytics", "Understand sales momentum, geographic mix and transaction timing.",
         "COMMERCIAL PERFORMANCE")
    st.caption(f"Date and country filters apply to all sales KPIs and exports on this page. "
               f"Hourly profile below is full-period and independent of these filters.")
    if data.empty:
        st.info("No sales records match the selected filters.")
    else:
        revenue, orders, units = data.revenue.sum(), int(data.orders.sum()), int(data.units.sum())
        kpis = st.columns(4)
        kpis[0].metric("Gross sales", compact_money(revenue),
                       help=f"Exact gross sales: {money(revenue, 2)}")
        kpis[1].metric("Orders", f"{orders:,}")
        kpis[2].metric("Units", f"{units:,}")
        kpis[3].metric("Average order value", money(revenue / orders, 2) if orders else "—")
        monthly = data.assign(month=data.date.dt.to_period("M").astype(str)).groupby(
            "month", as_index=False).revenue.sum()
        country_totals = data.groupby("country", as_index=False).agg(
            revenue=("revenue", "sum"), orders=("orders", "sum")).nlargest(15, "revenue")
        left, right = st.columns(2)
        with left:
            section_title("Monthly gross sales")
            fig = px.line(monthly, x="month", y="revenue", markers=True,
                          hover_data={"revenue": ":,.0f"})
            fig.update_xaxes(type="category", title="")
            fig.update_yaxes(title="GBP", tickprefix="£", tickformat=",.0f")
            chart(fig, "sales_monthly")
        with right:
            section_title("Country contribution")
            fig = px.bar(country_totals.sort_values("revenue"), x="revenue", y="country",
                         orientation="h", hover_data=["orders"])
            fig.update_xaxes(title="Gross sales (£)", tickprefix="£", tickformat=",.0f")
            fig.update_yaxes(title="")
            chart(fig, "sales_country")
        hourly = load_data("hourly")
        day_names = {1: "Sun", 2: "Mon", 3: "Tue", 4: "Wed", 5: "Thu", 6: "Fri", 7: "Sat"}
        hourly["day"] = hourly.weekday.map(day_names)
        section_title("Transaction timing", "Full-period sales by weekday and hour from the Spark aggregation.")
        fig = px.density_heatmap(
            hourly, x="hour", y="day", z="revenue", histfunc="sum",
            category_orders={"day": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]},
            color_continuous_scale=["#E8F5F4", TEAL, NAVY], hover_data={"revenue": ":,.0f"},
        )
        fig.update_layout(coloraxis_colorbar={"title": "GBP"})
        chart(fig, "sales_timing", 330)
        export_csv("Export filtered daily sales", data, "filtered_daily_sales.csv", "sales_export")

elif page == "Product Analytics":
    start, end, countries = date_filter(daily_country, "product_dates", "product_countries")
    catalog = load_data("top_products").sort_values("revenue", ascending=False)
    product_labels = dict(zip(catalog.stock_code, catalog.description))
    selected_codes = st.sidebar.multiselect(
        "Featured products",
        list(catalog.stock_code),
        format_func=lambda code: f"{code} · {product_labels.get(code, '')}",
        key="product_codes",
        help="Select from the 20 highest-revenue products across the full dataset.",
    )
    st.sidebar.caption("The product selector is limited to the top 20 all-time products.")
    products = load_data("daily_product")
    filtered = products[products.date.between(start, end)]
    if countries:
        filtered = filtered[filtered.country.isin(countries)]
    if selected_codes:
        filtered = filtered[filtered.stock_code.isin(selected_codes)]
    hero("Product Analytics", "Track product contribution, units and sales trends across the selected period.",
         "ASSORTMENT PERFORMANCE")
    st.caption("Date, country and featured-product filters apply to every result and CSV export on this page.")
    if filtered.empty:
        st.info("No product sales match the selected filters.")
    else:
        totals = filtered.groupby(["stock_code", "description"], as_index=False).agg(
            revenue=("revenue", "sum"), units=("units", "sum")).sort_values("revenue", ascending=False)
        kpis = st.columns(3)
        kpis[0].metric("Product sales", compact_money(filtered.revenue.sum()),
                       help=f"Exact product sales: {money(filtered.revenue.sum(), 2)}")
        kpis[1].metric("Units", f"{int(filtered.units.sum()):,}")
        kpis[2].metric("Products with sales", f"{filtered.stock_code.nunique():,}")
        top = totals.head(15)
        left, right = st.columns(2)
        with left:
            section_title("Top products by revenue")
            fig = px.bar(top.sort_values("revenue"), x="revenue", y="description",
                         orientation="h", hover_data=["stock_code", "units"])
            fig.update_xaxes(title="Gross sales (£)", tickprefix="£", tickformat=",.0f")
            fig.update_yaxes(title="")
            chart(fig, "product_ranking", 450)
        with right:
            section_title("Monthly sales by leading products")
            line_codes = top.head(6).stock_code.tolist()
            trend = filtered[filtered.stock_code.isin(line_codes)].copy()
            trend["month"] = trend.date.dt.to_period("M").astype(str)
            trend = trend.groupby(["month", "description"], as_index=False).revenue.sum()
            fig = px.line(trend, x="month", y="revenue", color="description", markers=True,
                          hover_data={"revenue": ":,.0f"})
            fig.update_xaxes(type="category", title="")
            fig.update_yaxes(title="Gross sales (£)", tickprefix="£", tickformat=",.0f")
            chart(fig, "product_trend", 450)
        section_title("Filtered product table", "Aggregated from daily-country-product Parquet output.")
        st.dataframe(totals.head(100), hide_index=True, use_container_width=True)
        export_csv("Export filtered product totals", totals, "filtered_product_totals.csv", "product_export")

elif page == "Customer Segmentation":
    customers = load_data("customers")
    hero("Customer Segmentation", "Explore full-period RFM groups and how purchase histories differ.",
         "CUSTOMER VALUE")
    st.sidebar.subheader("Customer filters")
    segment_options = sorted(customers.segment.dropna().unique())
    segments = st.sidebar.multiselect("RFM segment", segment_options, key="customer_segments")
    max_recency = int(customers.recency.max())
    recency = st.sidebar.slider(
        "Recency (days)", 1, max_recency, (1, max_recency), key="customer_recency")
    st.caption(f"Filters apply to the full-period customer file. RFM is measured as of the day after "
               f"{summary['last_date']}; unidentified customers are excluded.")
    selected = customers[customers.recency.between(*recency)]
    if segments:
        selected = selected[selected.segment.isin(segments)]
    if selected.empty:
        st.info("No customers match the selected segment and recency filters.")
    else:
        kpis = st.columns(4)
        kpis[0].metric("Customers", f"{len(selected):,}")
        kpis[1].metric("Customer spend", compact_money(selected.monetary.sum()),
                       help=f"Exact customer spend: {money(selected.monetary.sum(), 2)}")
        kpis[2].metric("Median orders", f"{selected.frequency.median():,.0f}")
        kpis[3].metric("Median recency", f"{selected.recency.median():,.0f} days")
        profile = selected.groupby("segment", as_index=False).agg(
            customers=("customer_id", "size"), spend=("monetary", "sum"),
            median_recency=("recency", "median"), median_orders=("frequency", "median"))
        left, right = st.columns(2)
        with left:
            section_title("Customer count by segment")
            chart(px.bar(profile, x="segment", y="customers", color="segment",
                         hover_data=["spend"]), "customer_count")
        with right:
            section_title("Spend by segment")
            chart(px.bar(profile.sort_values("spend", ascending=False), x="segment", y="spend",
                         color="segment", hover_data={"spend": ":,.0f"}), "customer_spend")
        section_title("Recency and monetary value")
        scatter = px.scatter(
            selected, x="recency", y="monetary", color="segment", log_y=True,
            hover_data=["customer_id", "frequency", "avg_order_value"],
            labels={"recency": "Recency (days)", "monetary": "Gross spend (£)"},
        )
        chart(scatter, "customer_scatter", 420)
        st.dataframe(profile, hide_index=True, use_container_width=True)
        export_csv("Export filtered customers", selected, "filtered_customers.csv", "customer_export")

elif page == "Repurchase Analysis":
    snapshot = load_data("snapshot")
    hero("Repurchase Analysis", "Measure customer return behavior in the defined 60-day holdout window.",
         "RETENTION SIGNALS")
    st.sidebar.subheader("Repurchase filters")
    segments = st.sidebar.multiselect(
        "Segment at cutoff", sorted(snapshot.segment.dropna().unique()), key="repurchase_segments")
    selected = snapshot[snapshot.segment.isin(segments)] if segments else snapshot
    st.caption(f"Fixed evaluation period: features before {summary['test_cutoff']}; outcome window "
               f"{summary['test_cutoff']} through {summary['window_end']} inclusive. "
               "This filter does not change the date window.")
    if selected.empty:
        st.info("No eligible customers match this segment selection.")
    else:
        repurchased = int(selected.repurchased.sum())
        kpis = st.columns(4)
        kpis[0].metric("Eligible customers", f"{len(selected):,}")
        kpis[1].metric("Repurchased", f"{repurchased:,}")
        kpis[2].metric("Repurchase rate", f"{selected.repurchased.mean():.1%}")
        kpis[3].metric("Window length", "60 days")
        rates = selected.groupby("segment", as_index=False).agg(
            customers=("customer_id", "size"), repurchased=("repurchased", "sum"),
            rate=("repurchased", "mean"))
        rates["rate_pct"] = rates.rate * 100
        section_title("Repurchase rate by segment", "Counts and rates are calculated from the filtered holdout snapshot.")
        fig = px.bar(rates.sort_values("rate"), x="rate_pct", y="segment", orientation="h",
                     hover_data=["customers", "repurchased"],
                     labels={"rate_pct": "Repurchase rate (%)"})
        chart(fig, "repurchase_rates", 400)
        st.dataframe(rates[["segment", "customers", "repurchased", "rate"]].assign(
            rate=lambda frame: frame.rate.map(lambda value: f"{value:.1%}")),
            hide_index=True, use_container_width=True)
        export_csv("Export filtered holdout customers", selected,
                   "filtered_repurchase_customers.csv", "repurchase_export")

elif page == "Machine Learning Performance":
    model_summary = summary["model"]
    predictions = load_data("test_predictions_all")
    importance = load_data("feature_weights")
    hero("Machine Learning Performance", "Compare time-based holdout results with a recency-only ranking baseline.",
         "PREDICTIVE VALIDATION")
    st.caption("All model charts use the stored test predictions. Classification metrics use a 0.50 probability threshold.")
    model_names = [name for name in ("logistic_regression", "random_forest")
                   if name in model_summary["test"]]
    chosen = model_summary["chosen"]
    selected_models = st.multiselect(
        "Models in ROC and precision–recall charts", model_names,
        default=model_names, format_func=lambda name: name.replace("_", " ").title(),
        key="ml_models")
    displayed_model = st.selectbox(
        "Confusion matrix model", model_names, index=model_names.index(chosen),
        format_func=lambda name: name.replace("_", " ").title(),
        key="ml_selected_model")
    chosen_metrics = model_summary["test"][chosen]
    kpis = st.columns(4)
    compact_model = "Forest" if chosen == "random_forest" else "Logistic"
    kpis[0].metric("Selected model", compact_model,
                   help=f"Selected on validation data: {chosen.replace('_', ' ').title()}")
    kpis[1].metric("Test ROC AUC", f"{chosen_metrics['roc_auc']:.3f}")
    kpis[2].metric("Test PR AUC", f"{chosen_metrics['pr_auc']:.3f}")
    kpis[3].metric("Test F1 @ 0.50", f"{chosen_metrics['f1']:.3f}")
    left, right = st.columns(2)
    roc_frames, pr_frames = [], []
    from sklearn.metrics import precision_recall_curve, roc_curve

    for model_name in selected_models:
        model_predictions = predictions[predictions.model == model_name]
        fpr, tpr, _ = roc_curve(model_predictions.repurchased, model_predictions.score)
        roc_frames.append(pd.DataFrame({"False positive rate": fpr, "True positive rate": tpr,
                                        "Model": model_name.replace("_", " ").title()}))
        precision, recall, _ = precision_recall_curve(
            model_predictions.repurchased, model_predictions.score)
        pr_frames.append(pd.DataFrame({"Recall": recall, "Precision": precision,
                                       "Model": model_name.replace("_", " ").title()}))
    with left:
        section_title("ROC curves", "Curves are computed from held-out predictions, not training data.")
        if roc_frames:
            fig = px.line(pd.concat(roc_frames), x="False positive rate", y="True positive rate",
                          color="Model", hover_data={"False positive rate": ":.3f",
                                                     "True positive rate": ":.3f"})
            fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1,
                          line={"dash": "dash", "color": "#9FB3C8"})
            chart(fig, "ml_roc", 350)
        else:
            st.info("Select at least one model to display ROC curves.")
    with right:
        section_title("Precision–recall curves", "The table reports average precision (PR AUC).")
        if pr_frames:
            chart(px.line(pd.concat(pr_frames), x="Recall", y="Precision", color="Model"),
                  "ml_pr", 350)
        else:
            st.info("Select at least one model to display precision–recall curves.")
    metric_rows = []
    for split in ("validation", "test"):
        for model_name, values in model_summary[split].items():
            metric_rows.append({
                "Split": split.title(),
                "Model": model_name.replace("_", " ").title(),
                **{key: values.get(key) for key in
                   ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc",
                    "precision_top20", "recall_top20", "brier")},
            })
    section_title("Model comparison", "Classification measures use threshold 0.50; ranking baseline has no probability threshold.")
    st.dataframe(pd.DataFrame(metric_rows), hide_index=True, use_container_width=True)
    left, right = st.columns(2)
    with left:
        section_title(f"Confusion matrix · {displayed_model.replace('_', ' ').title()}")
        matrix = model_summary["test"][displayed_model]["confusion_matrix"]
        fig = go.Figure(go.Heatmap(
            z=matrix, x=["Predicted no", "Predicted yes"], y=["Actual no", "Actual yes"],
            text=matrix, texttemplate="%{text}", colorscale=[[0, "#E8F5F4"], [1, TEAL]],
            hovertemplate="Actual: %{y}<br>%{x}: %{z:,}<extra></extra>",
        ))
        chart(fig, "ml_confusion", 350)
    with right:
        section_title("Feature contribution", "From the validation-selected model; association, not causation.")
        fig = px.bar(importance.sort_values("weight"), x="weight", y="feature", orientation="h",
                     color="weight", color_continuous_scale=["#A9C9D7", TEAL])
        fig.update_layout(coloraxis_showscale=False)
        chart(fig, "ml_features", 350)
    distribution = pd.DataFrame(model_summary["class_distribution"]).T.reset_index(names="Split")
    section_title("Target class distribution")
    st.dataframe(distribution, hide_index=True, use_container_width=True)
    export_csv("Export test predictions", predictions, "model_test_predictions.csv", "ml_export")

elif page == "Data Quality and Methodology":
    hero("Data Quality and Methodology", "Trace the dataset, transformations and business rules behind every result.",
         "TRANSPARENCY & GOVERNANCE")
    dataset = summary["dataset"]
    st.markdown(
        f"**Source:** [{dataset['citation']}]({dataset['url']}) · {dataset['license']}  \n"
        f"**Workbook fingerprint (SHA-256):** `{summary['sha256']}`",
    )
    st.caption(f"Source sheets: {', '.join(f'{name}: {count:,} rows' for name, count in summary['sheets'].items())}. "
               f"Coverage: {summary['first_date']} – {summary['last_date']}.")
    kpis = st.columns(4)
    kpis[0].metric("Raw rows", f"{summary['raw_rows']:,}")
    kpis[1].metric("Overlap rows removed", f"{summary['overlap_rows_removed']:,}")
    kpis[2].metric("Exact duplicates removed", f"{summary['exact_duplicates_removed']:,}")
    kpis[3].metric("Rows after deduplication", f"{summary['rows_after_dedup']:,}")
    dispositions = pd.DataFrame([
        {"Disposition": name.replace("_", " ").title(), "Rows": values["rows"],
         "Signed line value (£)": values["amount"]}
        for name, values in summary["disposition"].items()
    ]).sort_values("Rows", ascending=False)
    left, right = st.columns([1.3, 1])
    with left:
        section_title("Line disposition")
        fig = px.bar(dispositions.sort_values("Rows"), x="Rows", y="Disposition",
                     orientation="h", hover_data={"Signed line value (£)": ":,.2f"})
        chart(fig, "quality_disposition", 380)
    with right:
        section_title("Missing values after overlap handling")
        missing = pd.DataFrame([
            {"Column": column, "Missing rows": count}
            for column, count in summary["missing_after_merge"].items()
        ]).sort_values("Missing rows", ascending=False)
        st.dataframe(missing, hide_index=True, use_container_width=True)
        st.markdown(
            '<div class="insight">No values are imputed. Transactions without a customer ID remain in '
            'sales totals but are excluded from customer and repurchase analyses.</div>',
            unsafe_allow_html=True,
        )
    section_title("Source schema")
    st.dataframe(pd.DataFrame(summary["schema"]), hide_index=True, use_container_width=True)
    section_title("Processing and business rules")
    st.markdown(
        f"""
        - Both workbook sheets are ingested with the explicit Spark schema above. The overlap
          ({summary['overlap_start']} to {summary['overlap_end']}) is checked with `exceptAll`;
          asymmetric rows: {summary['overlap_only_in_sheet1'] + summary['overlap_only_in_sheet2']}.
        - The verified overlap is removed once, then {summary['exact_duplicates_removed']:,} exact
          duplicate rows are removed. A line with a cancelled invoice or negative quantity is
          classified as a cancellation/return; zero quantity or nonpositive price is excluded from
          sales; accounting adjustments and non-merchandise codes are separated.
        - Gross sales are positive-quantity merchandise sales in GBP. Returns are reported
          separately, not netted off. Customer IDs are not imputed.
        - Spark DataFrames provide cleaning, aggregations, RFM windows, and joins; Spark SQL builds
          monthly, country and hourly summaries. Parquet outputs feed this dashboard; no Spark
          session or pipeline is started here.
        - The repurchase label is a purchase in the 60 days beginning at the cutoff (both endpoints
          included). Features use only transactions strictly before that cutoff.
        """,
    )
    export_csv("Export disposition audit", dispositions, "data_quality_disposition.csv", "quality_export")
