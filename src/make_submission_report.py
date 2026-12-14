"""Build a submission-ready HTML/PDF report from the project's generated outputs."""
from __future__ import annotations

import base64
import argparse
import html
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
ASSETS = OUT / "report_assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def image_data(fig) -> str:
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def table(frame: pd.DataFrame, *, digits: int = 2) -> str:
    view = frame.copy()
    for col in view.select_dtypes(include="number"):
        view[col] = view[col].map(lambda v: "" if pd.isna(v) else f"{v:,.{digits}f}".rstrip("0").rstrip("."))
    view = view.fillna("")
    return view.to_html(index=False, border=0, classes="data", escape=True)


def code_block(path: Path, title: str) -> str:
    content = path.read_text(encoding="utf-8", errors="replace")
    return f'<section class="code-section"><h2>{html.escape(title)}</h2><p class="small">Source file: {html.escape(path.relative_to(ROOT).as_posix())}</p><pre><code>{html.escape(content)}</code></pre></section>'


def main(github_url: str = "") -> Path:
    orders = pd.read_csv(OUT / "clean_orders.csv")
    quality = (OUT / "data_quality_report.txt").read_text(encoding="utf-8")
    top = pd.read_csv(OUT / "top_10_restaurants.csv")
    issues = pd.read_csv(OUT / "support_issues.csv")
    restaurants = pd.read_csv(OUT / "restaurant_summary.csv")

    valid = orders.loc[orders["duration_valid"].astype(str).str.lower().eq("true")]
    durations = pd.to_numeric(valid["delivery_time_min"], errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(8.2, 3.0))
    ax.hist(durations, bins=14, color="#2374ab", edgecolor="white")
    ax.axvline(durations.mean(), color="#d1495b", linewidth=2, label=f"Mean {durations.mean():.2f} min")
    ax.set(title="Delivery duration distribution", xlabel="Pickup to delivered (minutes)", ylabel="Orders")
    ax.legend(frameon=False)
    duration_img = image_data(fig)

    ranked = top.sort_values(["avg_rating", "rating_count", "restaurant"], ascending=[True, True, False])
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    bars = ax.barh(ranked["restaurant"], ranked["avg_rating"], color="#238b7a")
    ax.set(xlim=(0, 5.5), xlabel="Average customer rating (out of 5)", title="Top 10 restaurants with available ratings")
    ax.grid(axis="x", alpha=.2)
    for bar, n in zip(bars, ranked["rating_count"]):
        ax.text(bar.get_width() + .05, bar.get_y() + bar.get_height()/2, f"{bar.get_width():.2f}  (n={int(n)})", va="center", fontsize=8)
    rating_img = image_data(fig)

    ticket_rows = issues.loc[~issues["support_issue"].eq("No ticket")].sort_values("order_count")
    fig, ax = plt.subplots(figsize=(8.2, 2.8))
    ax.barh(ticket_rows["support_issue"], ticket_rows["order_count"], color="#e09f3e")
    ax.set(xlabel="Linked tickets", title="Reported support ticket subjects")
    ax.grid(axis="x", alpha=.2)
    support_img = image_data(fig)

    cards = [
        ("Orders analyzed", f"{len(orders):,}"),
        ("Average delivery", f"{durations.mean():.2f} min"),
        ("Average rating", f"{orders['rating'].mean():.2f} / 5"),
        ("Missing ratings", f"{orders['rating'].isna().sum():,}"),
    ]
    card_html = "".join(f'<div class="card"><div>{html.escape(label)}</div><strong>{html.escape(value)}</strong></div>' for label, value in cards)
    top_view = top[["rating_rank", "restaurant", "rating_count", "avg_rating", "avg_delivery_time_min", "order_count"]].rename(columns={
        "rating_rank": "Rank", "restaurant": "Restaurant", "rating_count": "Reviews", "avg_rating": "Avg rating", "avg_delivery_time_min": "Avg delivery (min)", "order_count": "Orders"
    })
    restaurant_view = restaurants.rename(columns={
        "restaurant": "Restaurant", "order_count": "Orders", "avg_delivery_time_min": "Avg delivery (min)",
        "rating_count": "Reviews", "avg_rating": "Avg rating", "long_delivery_count": "Long deliveries", "rating_rank": "Rating rank"
    })
    issue_view = issues.rename(columns={"support_issue": "Reported subject", "order_count": "Orders", "avg_delivery_time_min": "Avg delivery (min)"})
    report_md = """
    <h2>Data quality checks</h2>
    <ul>
      <li>400 source orders joined to 400 delivery records.</li>
      <li>No duplicate IDs, missing required IDs/restaurants, invalid durations, extreme durations, or out-of-range ratings were found.</li>
      <li>300 ratings are missing and remain blank; no ratings were imputed.</li>
      <li>No delivery exceeded the 60-minute long-delivery threshold in this sample.</li>
    </ul>
    """
    for line in quality.splitlines():
        if line.startswith("Overall average"):
            report_md += f'<p class="callout">{html.escape(line)}</p>'

    source_paths = [
        (ROOT / "src/prepare_source.py", "Appendix A — Source preparation code"),
        (ROOT / "src/analyze.py", "Appendix B — Analysis and validation code"),
        (ROOT / "src/build_powerbi_project.py", "Appendix C — Power BI report definition builder"),
        (ROOT / "sql/oracle_schema.sql", "Appendix D — Oracle schema"),
        (ROOT / "sql/oracle_load_and_queries.sql", "Appendix E — Oracle load and analysis queries"),
        (ROOT / "powerbi/POWER_BI_GUIDE.md", "Appendix F — Power BI measures, pages, and acceptance checks"),
        (ROOT / "README.md", "Appendix G — Project README and run instructions"),
    ]
    appendices = "".join(code_block(path, title) for path, title in source_paths)
    github_url = github_url.strip()
    if github_url and not github_url.startswith(("https://github.com/", "http://github.com/")):
        raise ValueError("GitHub URL must point to https://github.com/...")
    github_html = (f'<a href="{html.escape(github_url, quote=True)}">{html.escape(github_url)}</a>'
                   if github_url else "<b>Repository URL pending:</b> add the public GitHub repository URL before submission.")
    output = OUT / "Food_Delivery_Analysis_Submission.html"
    html_doc = f'''<!doctype html><html><head><meta charset="utf-8"><title>Project 19 — Food Delivery Analysis</title>
    <style>
    @page {{ size: A4; margin: 16mm 15mm 17mm; }}
    * {{ box-sizing: border-box; }} body {{ font-family: Arial, sans-serif; color:#243247; font-size:10pt; line-height:1.42; }}
    h1 {{ font-size:26pt; color:#123b5d; margin:0 0 8px; }} h2 {{ color:#14577d; font-size:16pt; margin:22px 0 8px; }} h3 {{ color:#14577d; font-size:12pt; margin:14px 0 5px; }}
    p {{ margin:6px 0 9px; }} .cover {{ min-height:245mm; display:flex; flex-direction:column; justify-content:center; page-break-after:always; }}
    .eyebrow {{ text-transform:uppercase; letter-spacing:2px; color:#238b7a; font-weight:bold; }} .subtitle {{ font-size:15pt; color:#52657b; }} .meta {{ margin-top:30px; color:#52657b; }}
    .cards {{ display:flex; gap:10px; margin:16px 0; }} .card {{ flex:1; background:#edf4f8; border-top:3px solid #238b7a; padding:12px; min-height:67px; color:#52657b; font-size:9pt; }} .card strong {{ display:block; font-size:17pt; color:#123b5d; margin-top:4px; }}
    .data {{ width:100%; border-collapse:collapse; font-size:8.3pt; margin:10px 0 14px; }} .data th {{ background:#123b5d; color:white; text-align:left; padding:6px; }} .data td {{ padding:5px 6px; border-bottom:1px solid #d8e0e8; }} .data tr:nth-child(even) td {{ background:#f4f7f9; }}
    img.chart {{ width:100%; max-height:105mm; object-fit:contain; margin:5px 0 12px; }} .small {{ color:#63778c; font-size:8pt; }} .callout {{ background:#edf4f8; border-left:4px solid #e09f3e; padding:9px 12px; }}
    .note {{ background:#fff7e8; padding:10px 12px; border-left:4px solid #e09f3e; }} .page {{ page-break-before:always; }} .code-section {{ page-break-before:always; }} pre {{ white-space:pre-wrap; word-wrap:break-word; overflow-wrap:anywhere; font:7.1pt/1.23 Consolas, monospace; color:#172b3a; background:#f3f6f8; border:1px solid #d8e0e8; padding:9px; }}
    table {{ page-break-inside:auto; }} tr {{ page-break-inside:avoid; }}
    </style></head><body>
    <section class="cover"><div class="eyebrow">Project 19 · Data Analysis</div><h1>Food Delivery Analysis</h1><p class="subtitle">Delivery performance, restaurant ratings, support issues, and data quality</p>
    <p class="meta"><b>Prepared for:</b> Project Submission — Output Files<br><b>Student:</b> Aehtesham Ahmed<br><b>Dataset:</b> Generated Food Delivery Sample Database (CC0)<br><b>Analysis date:</b> 8 December 2026</p>
    <p class="note">This document consolidates the project findings, static dashboard views, implementation notes, and Python/Oracle SQL source appendices in PDF-compatible report form.</p><p><b>GitHub repository:</b> {github_html}</p></section>
    <h2>Executive summary</h2><p>This project joins order, delivery, restaurant-review, city, cuisine, and support-ticket data to measure delivery duration and restaurant ratings. It uses a public generated sample dataset; the results describe the sample only and are not claims about a real delivery business.</p>
    <div class="cards">{card_html}</div>
    <p>Mean pickup-to-delivered time is <b>{durations.mean():.2f} minutes</b>. The average available restaurant rating is <b>{orders['rating'].mean():.2f} out of 5</b>, based on 100 rated orders; 300 ratings remain missing. Ten linked support tickets are summarized by their reported subjects. Their subjects do not establish the cause of a delivery duration.</p>
    <h2>Business questions</h2><ol><li>What are average delivery time and rating by restaurant?</li><li>Which ten restaurants have the highest available average rating, and how many reviews support each value?</li><li>Which reported support-ticket subjects are linked to orders?</li><li>How many records are missing, duplicated, invalid, or unusually long?</li></ol>
    <h2>Dataset and method</h2><p>The source bundle contains 400 orders and 400 delivery records. The preparation step joins source tables by order, restaurant, address/city, and review keys. Delivery time is calculated from courier pickup to delivered timestamp. Restaurant reviews supply ratings.</p>
    <p>Required order ID and restaurant values are checked. Exact duplicates are removed and repeated order IDs retain their first row. Delivery durations must be greater than zero and no more than 180 minutes for KPI use. Durations over 60 minutes are flagged as long. Ratings outside 1–5 are nulled; missing ratings are preserved as blank.</p>
    <h2>Delivery performance</h2><p>The average delivery time is {durations.mean():.2f} minutes across {len(durations):,} valid rows. No order exceeds the 60-minute long-delivery threshold in this dataset.</p><img class="chart" src="{duration_img}" alt="Delivery duration histogram">
    <h2>Restaurant rating ranking</h2><p>The ranking includes restaurants with at least one valid review. Review counts are shown because several ratings are based on only one to five reviews; equal averages are ordered using review count and restaurant name.</p><img class="chart" src="{rating_img}" alt="Top ten restaurant ratings">{table(top_view)}
    <section class="page"><h2>Restaurant performance — complete summary</h2><p>This table includes all restaurants. Blank ratings mean no linked valid review was available.</p>{table(restaurant_view)}</section>
    <h2>Support issue subjects</h2><p>Ten orders have linked support tickets. “No ticket” means no linked ticket was found. Ticket labels are customer-reported subjects, not verified explanations for delivery performance.</p><img class="chart" src="{support_img}" alt="Support ticket subject frequency">{table(issue_view)}
    <h2>Data quality</h2>{report_md}<p>The quality report found no duplicate IDs, missing required IDs/restaurants, invalid or extreme durations, or out-of-range ratings. A total of 300 source-missing ratings were preserved as null.</p>
    <section class="page"><h2>Dashboard design and interpretation</h2><p>The Power BI report definition is organized into four pages:</p><ul><li><b>Overview:</b> order count, average delivery, average rating, long deliveries, delivery trend, support issue counts, and date/city/cuisine/restaurant slicers.</li><li><b>Restaurant Ranking:</b> prepared top-ten ranking with review counts, rating, order volume, and delivery-time context.</li><li><b>Restaurant Detail:</b> drill-through detail for order date, duration, rating, and reported support issue.</li><li><b>Data Quality:</b> missing ratings, invalid and extreme durations, duplicate order IDs, and row-level flags.</li></ul>
    <p class="note"><b>Power BI setup:</b> the included PBIP semantic model currently reads CSVs from absolute paths in the authoring workspace. After moving or cloning the project, update the <code>File.Contents</code> paths in the Orders and TopRestaurants model tables, then refresh in Power BI Desktop. A .pbix file has not been saved.</p>
    <p class="note"><b>PDF limitation:</b> this document presents static charts and the dashboard design. Slicers, cross-filtering, and drill-through are interactive Power BI features and do not operate inside a PDF. Use the included PBIP project in Power BI Desktop for interactive exploration.</p>
    <h2>Key findings and recommendations</h2><ul><li>Use the 26.08-minute sample average as a demonstration KPI, not an operational benchmark.</li><li>Interpret restaurant ratings alongside review counts; one-review perfect scores are not strong evidence of sustained quality.</li><li>Investigate the four “Order arrived late” reports as customer-reported issues; this sample has no deliveries above 60 minutes, so ticket subjects and measured duration should be examined separately.</li><li>For production analysis, use actual operational data, document the delivery-time definition, and monitor review coverage and timestamp quality.</li></ul>
    <h2>Reproducibility and outputs</h2><p>Run from the project folder: <code>python src/prepare_source.py</code>, then <code>python src/analyze.py --input data/interim/food_delivery_orders.csv --output outputs</code>. Dependencies are listed in <code>requirements.txt</code>.</p><p>Generated outputs: clean_orders.csv, restaurant_summary.csv, top_10_restaurants.csv, support_issues.csv, and data_quality_report.txt. These CSVs are accepted by the upload page and can be attached separately.</p>
    <h2>Project repository</h2><p>{github_html}</p><p>The repository contains the data preparation and analysis scripts, Jupyter notebook, Oracle SQL schema and queries, Power BI project definition and build guide, source documentation, and generated outputs used in this report.</p>
    <h2>Source and limitations</h2><p>Source: Food Delivery Sample Database, version 2, CC0 1.0, published by Database Sample / Zontroy Yazılım A.Ş. <span class="small">https://databasesample.com/datasets/food-delivery-sample-database</span></p><p>The publisher describes the database as generated. Rating coverage is sparse, support tickets reflect reported subjects, and sample patterns may not generalize to real operations.</p></section>
    {appendices}
    </body></html>'''
    output.write_text(html_doc, encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the food delivery submission report")
    parser.add_argument("--github-url", default="", help="Public GitHub repository URL to print in the report")
    args = parser.parse_args()
    print(main(args.github_url))
