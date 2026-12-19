from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


HERE = Path(__file__).parent
NAVY = "#102A43"
TEAL = "#0F8B8D"
BLUE = "#2878A5"
PALE = "#E8F5F4"
INK = "#243B53"


def box(ax, x, y, width, height, title, detail, color):
    patch = FancyBboxPatch(
        (x, y), width, height, boxstyle="round,pad=0.025,rounding_size=0.12",
        facecolor=color, edgecolor="#D9E2EC", linewidth=1.2,
    )
    ax.add_patch(patch)
    ax.text(x + width / 2, y + height * 0.67, title, ha="center", va="center",
            color="white" if color in (NAVY, TEAL, BLUE) else INK,
            fontsize=11, weight="bold", wrap=True)
    ax.text(x + width / 2, y + height * 0.34, detail, ha="center", va="center",
            color="white" if color in (NAVY, TEAL, BLUE) else INK,
            fontsize=8.5, linespacing=1.25, wrap=True)


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=14, linewidth=1.5, color="#627D98",
    ))


def save(fig, name):
    fig.savefig(HERE / f"{name}.png", dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(HERE / f"{name}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def architecture():
    fig, ax = plt.subplots(figsize=(13, 5.2))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    ax.text(0.1, 4.8, "Online Retail II · Project Architecture", fontsize=18,
            color=NAVY, weight="bold")
    box(ax, 0.2, 2.45, 2.0, 1.35, "Source", "UCI workbook\n2 Excel year sheets", NAVY)
    box(ax, 2.75, 2.45, 2.1, 1.35, "Ingestion", "openpyxl stream\nCSV + explicit schema", BLUE)
    box(ax, 5.4, 2.45, 2.1, 1.35, "Spark processing", "DataFrames · SQL\njoins · windows", TEAL)
    box(ax, 8.05, 2.45, 2.0, 1.35, "Analytics outputs", "RFM · 60-day labels\nmodels · Parquet", NAVY)
    box(ax, 10.6, 2.45, 2.0, 1.35, "Consumers", "Streamlit / Plotly\nreport · slides", BLUE)
    for left, right in ((2.2, 2.75), (4.85, 5.4), (7.5, 8.05), (10.05, 10.6)):
        arrow(ax, (left + 0.05, 3.12), (right - 0.05, 3.12))
    box(ax, 3.0, 0.45, 2.4, 1.05, "Validation", "row reconciliation\nsource fingerprint", PALE)
    box(ax, 6.05, 0.45, 2.4, 1.05, "Tests & notebooks", "pytest · AppTest\nexecuted notebooks", PALE)
    box(ax, 9.1, 0.45, 2.4, 1.05, "Dashboard startup", "cached Parquet reads\nno Spark session", PALE)
    arrow(ax, (3.8, 2.4), (4.0, 1.55))
    arrow(ax, (7.2, 2.4), (7.25, 1.55))
    arrow(ax, (11.25, 2.4), (10.3, 1.55))
    save(fig, "project_architecture")


def processing_flow():
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")
    ax.text(0.2, 7.55, "Spark Data Processing Flow", fontsize=18, color=NAVY, weight="bold")
    box(ax, 4.3, 6.35, 3.4, 0.85, "1 · Read source", "Two year sheets → explicit Spark schema", NAVY)
    box(ax, 4.3, 5.05, 3.4, 0.85, "2 · Reconcile overlap", "exceptAll verification → remove overlap once", BLUE)
    box(ax, 4.3, 3.75, 3.4, 0.85, "3 · Clean & classify", "exact duplicates · returns · invalid · non-merchandise", TEAL)
    box(ax, 0.3, 2.15, 3.0, 1.0, "4A · Sales aggregates", "daily · monthly · country\nproduct · hourly", PALE)
    box(ax, 4.5, 2.15, 3.0, 1.0, "4B · Customer features", "RFM windows\nsegment rules", PALE)
    box(ax, 8.7, 2.15, 3.0, 1.0, "4C · Model evaluation", "time splits\nLR · Random Forest", PALE)
    box(ax, 3.6, 0.35, 4.8, 1.0, "5 · Publish verified results", "Parquet outputs + summary.json → dashboard, report and presentation", NAVY)
    for y1, y2 in ((6.35, 5.9), (5.05, 4.6)):
        arrow(ax, (6.0, y1), (6.0, y2))
    for x in (1.8, 6.0, 10.2):
        arrow(ax, (6.0, 3.7), (x, 3.2))
        arrow(ax, (x, 2.1), (6.0, 1.4))
    save(fig, "data_processing_flow")


if __name__ == "__main__":
    architecture()
    processing_flow()
    print("Architecture and data-flow diagrams generated.")
