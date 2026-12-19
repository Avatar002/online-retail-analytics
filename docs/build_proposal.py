from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


HERE = Path(__file__).parent
NAVY = colors.HexColor("#102A43")
TEAL = colors.HexColor("#0F8B8D")
PALE = colors.HexColor("#E8F5F4")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="ProposalTitle", parent=styles["Title"], textColor=NAVY,
    fontSize=23, leading=29, alignment=TA_CENTER, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="ProposalH", parent=styles["Heading2"], textColor=TEAL,
    fontSize=13, leading=17, spaceBefore=12, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="ProposalBody", parent=styles["BodyText"], fontSize=9.5,
    leading=14, spaceAfter=6,
))

story = [
    Spacer(1, 1.0 * cm),
    Paragraph("BIG DATA ANALYTICS · PROJECT PROPOSAL", styles["ProposalH"]),
    Paragraph("Online Retail II: Sales, Customer Value and Repurchase", styles["ProposalTitle"]),
    Paragraph("Egyptian Chinese University · Big Data Analytics", styles["ProposalBody"]),
    Paragraph(
        "<b>Team roster — complete and verify before submission (5–7 students required).</b>",
        styles["ProposalBody"],
    ),
]
roster = [["No.", "Student name", "Student ID"]]
roster.extend([[str(i), "[Enter team member]", "[Enter student ID]"] for i in range(1, 6)])
roster.extend([[str(i), "[Optional]", "[Optional]"] for i in (6, 7)])
table = Table(roster, colWidths=[1.2 * cm, 8.0 * cm, 5.5 * cm], repeatRows=1)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2EC")),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
]))
story.extend([table, Spacer(1, 8)])

sections = [
    ("Problem and objective",
     "Retail teams need to understand when and where sales occur, which products contribute to "
     "revenue, how customer purchase histories differ, and whether earlier purchase behavior is "
     "associated with a purchase in a later 60-day window."),
    ("Dataset and attribution",
     "Chen, D. (2012). <i>Online Retail II</i> [Dataset]. UCI Machine Learning Repository. "
     "DOI 10.24432/C5CG6D. CC BY 4.0. "
     "https://archive.ics.uci.edu/dataset/502/online+retail+ii. "
     "The untouched workbook is retained in data/raw/."),
    ("Research questions",
     "1. How do gross sales, order counts and units vary by time, country and product?<br/>"
     "2. How do RFM customer segments differ in value and recency?<br/>"
     "3. Which prior purchase features are associated with a purchase in the next 60 days?<br/>"
     "4. Do time-split Logistic Regression and Random Forest models rank repurchasers better than "
     "a recency-only baseline?"),
    ("Method",
     "Use openpyxl for streaming ingestion and PySpark DataFrames/Spark SQL for schema enforcement, "
     "overlap reconciliation, cleaning, aggregations, joins and customer windows. Preserve missing "
     "values, report returns separately, and restrict customer analysis to identified customers. "
     "Construct features strictly before each cutoff and label a purchase in the next 60 inclusive "
     "days. Select models on validation data and report final test metrics without test-set tuning."),
    ("Phases and evidence",
     "Phase 1: complete team roster, select and attribute the UCI dataset, submit this proposal.<br/>"
     "Phase 2: execute ingestion/cleaning notebook and Spark pipeline.<br/>"
     "Phase 3: execute EDA, RFM/repurchase and model notebooks; report actual evaluation results.<br/>"
     "Phase 4: demonstrate the seven-section Streamlit dashboard, filters and exports.<br/>"
     "Phase 5: submit source, dataset/link, dashboard, report, presentation, README and audit."),
    ("Scope and limitations",
     "The project is descriptive and predictive, not causal. It covers one retailer and historical "
     "period; the holdout window is seasonal, missing customer identifiers limit customer coverage, "
     "and exact duplicate rows may include repeated scans. Gross sales are not netted for returns. "
     "Team members must verify all personal details and instructor-specific submission rules."),
]
for heading, text in sections:
    story.append(Paragraph(heading, styles["ProposalH"]))
    story.append(Paragraph(text, styles["ProposalBody"]))

SimpleDocTemplate(
    str(HERE / "Project_Proposal.pdf"),
    pagesize=A4,
    rightMargin=2 * cm,
    leftMargin=2 * cm,
    topMargin=1.6 * cm,
    bottomMargin=1.6 * cm,
    title="Online Retail II Project Proposal",
    author="Project team — to be completed",
).build(story)
print("Project proposal PDF generated.")
