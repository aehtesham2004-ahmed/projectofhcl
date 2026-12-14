"""Populate the scaffolded PBIP report with slicers, KPI cards, charts and drill-through pages."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "powerbi" / "FoodDeliveryAnalysis" / "FoodDeliveryAnalysis.Report"
DEF = REPORT / "definition"
PAGES = DEF / "pages"
PAGE_ID = "4070aa53240e4415b524"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"

def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def col(table: str, name: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}

def measure(table: str, name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}

def visual(page_id: str, vis_id: str, kind: str, x: int, y: int, w: int, h: int,
           roles: dict[str, list[tuple[str, str, str, str]]], z: int, sort: dict | None = None) -> None:
    query_state = {}
    for role, projections in roles.items():
        query_state[role] = {"projections": [
            {"field": measure(table, field) if field_type == "Measure" else col(table, field),
             "queryRef": f"{table}.{field}", "nativeQueryRef": label}
            for table, field, label, field_type in projections
        ]}
    item = {
        "$schema": SCHEMA,
        "name": vis_id,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {"visualType": kind, "query": {"queryState": query_state}, "drillFilterOtherVisuals": True}
    }
    if sort:
        item["visual"]["query"]["sortDefinition"] = sort
    folder = PAGES / page_id / "visuals" / vis_id
    write_json(folder / "visual.json", item)

def page(page_id: str, name: str, display_name: str, *, drill_field: tuple[str, str] | None = None) -> None:
    body = {"$schema": PAGE_SCHEMA, "name": page_id, "displayName": display_name,
            "displayOption": "FitToPage", "height": 720, "width": 1280}
    if drill_field:
        table, field = drill_field
        filter_name = "Filter" + "a" * 24
        body["filterConfig"] = {"filters": [{
            "name": filter_name,
            "field": col(table, field),
            "type": "Categorical",
            "howCreated": "Drillthrough"
        }]}
        body["pageBinding"] = {"name": "Pod", "type": "Drillthrough", "parameters": [{
            "name": "Param_" + filter_name,
            "boundFilter": filter_name,
            "fieldExpr": col(table, field)
        }]}
    write_json(PAGES / page_id / "page.json", body)
    (PAGES / page_id / "visuals").mkdir(parents=True, exist_ok=True)

def main() -> None:
    rank_page = "74a1b3e8c5914d3a9f20"
    detail_page = "86b2c4f9d6a14e0ba731"
    quality_page = "98c3d5a0e7b24f1ca842"
    page(PAGE_ID, "Overview", "Overview")
    page(rank_page, "Restaurant Ranking", "Restaurant Ranking")
    page(detail_page, "Restaurant Detail", "Restaurant Detail", drill_field=("TopRestaurants", "restaurant"))
    page(quality_page, "Data Quality", "Data Quality")
    write_json(DEF / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [PAGE_ID, rank_page, detail_page, quality_page], "activePageName": PAGE_ID
    })
    i = 0
    def add(p: str, kind: str, x: int, y: int, w: int, h: int, roles: dict, sort=None) -> None:
        nonlocal i
        i += 1
        visual(p, f"{i:020x}", kind, x, y, w, h, roles, i * 1000, sort)
    # Overview: KPI cards, delivery trend, reported issue counts, and date/city/cuisine slicers.
    cards = [
        ("Order Count", "Order Count", 20), ("Average Delivery (min)", "Average Delivery (min)", 330),
        ("Average Rating", "Average Rating", 640), ("Long Deliveries", "Long Deliveries", 950)
    ]
    for label, field, x in cards:
        add(PAGE_ID, "cardVisual", x, 18, 290, 94, {"Data": [("Orders", field, label, "Measure")]})
    add(PAGE_ID, "lineChart", 20, 130, 610, 330, {
        "Category": [("Orders", "order_date", "Order date", "Column")],
        "Y": [("Orders", "Average Delivery (min)", "Average Delivery (min)", "Measure")]})
    add(PAGE_ID, "clusteredBarChart", 650, 130, 610, 330, {
        "Category": [("Orders", "support_issue", "Reported support issue", "Column")],
        "Y": [("Orders", "Order Count", "Orders", "Measure")],
        "Tooltips": [("Orders", "Average Delivery (min)", "Average Delivery (min)", "Measure")]})
    add(PAGE_ID, "slicer", 20, 480, 390, 210, {"Values": [("Orders", "city", "City", "Column")]})
    add(PAGE_ID, "slicer", 335, 480, 290, 210, {"Values": [("Orders", "cuisine", "Cuisine", "Column")]})
    add(PAGE_ID, "slicer", 650, 480, 290, 210, {"Values": [("Orders", "order_date", "Order date", "Column")]})
    add(PAGE_ID, "slicer", 965, 480, 290, 210, {"Values": [("Orders", "restaurant", "Restaurant", "Column")]})
    # Pre-ranked top ten table. The related detail page drills through by restaurant.
    add(rank_page, "tableEx", 20, 20, 1240, 660, {"Values": [
        ("TopRestaurants", "rating_rank", "Rating rank", "Column"),
        ("TopRestaurants", "restaurant", "Restaurant", "Column"),
        ("TopRestaurants", "rating_count", "Review count", "Column"),
        ("TopRestaurants", "avg_rating", "Average rating", "Column"),
        ("TopRestaurants", "avg_delivery_time_min", "Average delivery (min)", "Column"),
        ("TopRestaurants", "order_count", "Orders", "Column")
    ]}, {"sort": [{"field": "TopRestaurants.avg_rating", "direction": "Descending"}], "isDefaultSort": True})
    add(detail_page, "tableEx", 20, 20, 1240, 660, {"Values": [
        ("Orders", "order_id", "Order ID", "Column"), ("Orders", "order_date", "Order date", "Column"),
        ("Orders", "delivery_time_min", "Delivery time (min)", "Column"), ("Orders", "rating", "Rating", "Column"),
        ("Orders", "support_issue", "Support issue", "Column")
    ]})
    # Data quality cards. The report preserves null ratings and does not impute them.
    quality_cards = [
        ("Missing Ratings", "Missing Ratings", 20), ("Invalid Durations", "Invalid Durations", 330),
        ("Extreme Durations", "Extreme Durations", 640), ("Duplicate Order IDs", "Duplicate Order IDs", 950)
    ]
    for label, field, x in quality_cards:
        add(quality_page, "cardVisual", x, 24, 290, 100, {"Data": [("Orders", field, label, "Measure")]})
    add(quality_page, "tableEx", 20, 160, 1240, 500, {"Values": [
        ("Orders", "order_id", "Order ID", "Column"), ("Orders", "duration_valid", "Duration valid", "Column"),
        ("Orders", "duration_extreme", "Extreme duration", "Column"), ("Orders", "rating_out_of_range", "Rating out of range", "Column")
    ]})

if __name__ == "__main__":
    main()
