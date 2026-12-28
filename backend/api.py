"""Local demo API. Start: python -m uvicorn backend.api:app --host 0.0.0.0 --port 8000"""
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from dashboard.analytics import load_data, metrics, filter_sales

app = FastAPI(title="RetailIQ Automation API", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/report")
def report(source: Literal["processed", "raw"] = "processed", report_date: date | None = None):
    try:
        sales, inventory = load_data(source)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, "Data unavailable or invalid. Verify CSV exports or explicitly select source=raw.") from exc
    if sales.empty or inventory.empty:
        raise HTTPException(422, "Sales or inventory is empty")
    latest = sales["sale_date"].max().date()
    day = report_date or latest
    daily = filter_sales(sales, day, day, list(sales["category"].unique()))
    if daily.empty:
        raise HTTPException(404, "No sales lines on requested date; cannot distinguish a closed store from missing data")
    m = metrics(daily)
    yesterday = datetime.now(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=1)
    low = inventory[inventory["status"] == "Low stock"]
    out = inventory[inventory["status"] == "Out of stock"]
    if inventory["snapshot_date"].nunique() != 1:
        raise HTTPException(422, "Inventory snapshot dates differ")
    stock_date = inventory["snapshot_date"].max().date()
    alerts = []
    for row in inventory[inventory["status"] != "Available"].sort_values(["current_stock","product_name"]).itertuples():
        alerts.append({"product_id": row.product_id, "product_name": row.product_name,
                       "current_stock": int(row.current_stock), "reorder_level": int(row.reorder_level),
                       "status": row.status})
    source_label = "Oracle CSV export" if source == "processed" else "Synthetic demo CSVs"
    stale = latest < yesterday or stock_date < yesterday
    title = f"RetailIQ report — {day.isoformat()}"
    message = (
        f"{title}\nSource: {source_label}\nRevenue: INR {m['revenue']:,.2f}\n"
        f"Bills: {m['bills']}\nUnits sold: {m['units']}\n"
        f"Estimated gross profit: INR {m['profit']:,.2f}\n"
        f"Inventory snapshot: {stock_date.isoformat()}\n"
        f"Low stock: {len(low)} | Out of stock: {len(out)}\n"
        + ("WARNING: Data is older than yesterday (India time). Refresh the source.\n" if stale else "")
        + "\n".join(f"{a['product_name']}: {a['current_stock']} left ({a['status']}; reorder at {a['reorder_level']})" for a in alerts)
    )
    return {
        "source": source_label, "report_date": day.isoformat(), "latest_sales_date": latest.isoformat(),
        "inventory_snapshot_date": stock_date.isoformat(), "data_stale": stale,
        "revenue": round(m["revenue"],2), "total_bills":m["bills"], "units_sold":m["units"],
        "average_bill": round(m["average_bill"],2), "gross_profit_estimate":round(m["profit"],2),
        "low_stock_count":len(low), "out_of_stock_count":len(out),
        "has_stock_alerts":bool(len(alerts)), "stock_alerts":alerts, "subject":title, "message":message
    }

# Day 6: add read-only report integration and local notification deduplication.
import hashlib
import json
from pydantic import BaseModel, Field
from ai_agents.evidence import build_evidence
from ai_agents.report_cache import read_cached
from backend.delivery import claim, complete

def local_fetch(_base_url, source, day=None):
    try:
        return report(source=source,report_date=day)
    except HTTPException as exc:
        if exc.status_code==404 and day is not None:
            return None
        raise

def notification_key(data):
    fields=("source","report_date","inventory_snapshot_date","revenue","total_bills",
            "units_sold","gross_profit_estimate","low_stock_count","out_of_stock_count","stock_alerts")
    return hashlib.sha256(json.dumps({f:data[f] for f in fields},sort_keys=True,ensure_ascii=False).encode()).hexdigest()

@app.get("/report-with-ai")
def report_with_ai(source: Literal["processed","raw"]="processed"):
    data=report(source=source)
    evidence=build_evidence("",source,local_fetch)
    cached=read_cached(evidence,source)
    data["ai_status"]="ready" if cached else "unavailable_or_changed"
    data["ai_report"]=cached.model_dump() if cached else None
    data["notification_key"]=notification_key(data)
    if cached:
        lines=["","AI recommendations (review before acting):",cached.summary]
        for item in cached.recommendations:
            lines.append(f"[{item.priority.upper()}] {item.action} — {item.rationale} (Evidence: {', '.join(item.evidence_ids)})")
        lines.append("Limitations: "+"; ".join(cached.limitations))
        data["ai_message"]="\n".join(lines)
    else:
        data["ai_message"]="AI report unavailable or data changed. Generate a current report separately."
    data["message"]+="\n\n"+data["ai_message"]
    return data

class DeliveryRequest(BaseModel):
    report: dict
    recipient_scope: str=Field(min_length=1,max_length=100)

class CompleteRequest(BaseModel):
    delivery_key: str
    claim_token: str

@app.post("/delivery/claim")
def claim_delivery(body: DeliveryRequest):
    supplied=body.report
    try:
        source={"Oracle CSV export":"processed","Synthetic demo CSVs":"raw"}[supplied["source"]]
        # Re-read current metrics before reserving: stale and changed data are not sent.
        current=report(source=source)
        key=notification_key(current)
        if supplied.get("notification_key")!=key:
            raise HTTPException(409,"Report changed. Fetch a new combined report.")
        if current["data_stale"]:
            return {**supplied,"should_send":False,"delivery_reason":"stale data; refresh source"}
        return {**supplied,**claim(key,body.recipient_scope)}
    except KeyError as exc:
        raise HTTPException(422,"Invalid report") from exc

@app.post("/delivery/complete")
def complete_delivery(body: CompleteRequest):
    if not complete(body.delivery_key,body.claim_token):
        raise HTTPException(409,"Delivery reservation not found")
    return {"status":"sent"}
