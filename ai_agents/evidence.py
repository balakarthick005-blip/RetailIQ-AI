"""Fetch deterministic retail metrics from the existing FastAPI service."""
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
import json

def fetch(base_url, source, day=None):
    query = {"source": source}
    if day is not None:
        query["report_date"] = day.isoformat()
    try:
        with urlopen(base_url.rstrip("/") + "/report?" + urlencode(query), timeout=20) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404 and day is not None:
            return None
        raise RuntimeError(f"RetailIQ API returned HTTP {exc.code}. Check your source/export and FastAPI logs.") from exc
    except URLError as exc:
        raise RuntimeError("Cannot reach RetailIQ API. Start FastAPI on port 8001.") from exc

def revenue_total(rows):
    return sum((Decimal(str(r["revenue"])) for r in rows), Decimal("0"))

def build_evidence(base_url, source, fetch_fn=fetch):
    latest = fetch_fn(base_url, source)
    end = date.fromisoformat(latest["report_date"])
    # Compare two nonoverlapping seven-day periods; missing data is not zero.
    records = [latest]
    for offset in range(1,14):
        records.append(fetch_fn(base_url,source,end-timedelta(days=offset)))
    complete = all(r is not None for r in records)
    if complete:
        recent = revenue_total(records[:7])
        previous = revenue_total(records[7:])
        change = float(round((recent-previous)/previous*100,2)) if previous else None
        weekly = {"status":"complete", "recent_start":(end-timedelta(days=6)).isoformat(),
                  "recent_end":end.isoformat(), "recent_revenue":float(recent),
                  "prior_start":(end-timedelta(days=13)).isoformat(),
                  "prior_end":(end-timedelta(days=7)).isoformat(),
                  "prior_revenue":float(previous),"change_percent":change}
    else:
        weekly = {"status":"insufficient_data", "missing_days":[(end-timedelta(days=i)).isoformat() for i,r in enumerate(records) if r is None]}
    evidence = {
        "META": {"source": latest["source"], "report_date":latest["report_date"],
                 "inventory_snapshot_date":latest["inventory_snapshot_date"],"data_stale":latest["data_stale"],
                 "limitations": "Manual export, current catalog cost estimates, no forecast, lead time, supplier availability, historical costs, returns or taxes."},
        "SALES_DAILY": {k:latest[k] for k in ["report_date","revenue","total_bills","units_sold","average_bill","gross_profit_estimate"]},
        "SALES_WEEKLY": weekly,
        "STOCK_SUMMARY": {k:latest[k] for k in ["inventory_snapshot_date","low_stock_count","out_of_stock_count","has_stock_alerts"]},
    }
    for item in latest["stock_alerts"]:
        evidence["STOCK_"+item["product_id"]] = item
    return evidence
