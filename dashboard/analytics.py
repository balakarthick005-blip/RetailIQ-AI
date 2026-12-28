"""Data loading and KPI calculations for RetailIQ."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    "products": {"product_id", "product_name", "category", "cost_price", "selling_price", "reorder_level"},
    "sales": {"sale_id", "bill_id", "sale_date", "sale_time", "product_id", "quantity", "unit_price", "discount_amount", "total_amount", "payment_method"},
    "inventory": {"inventory_id", "product_id", "snapshot_date", "opening_stock", "stock_received", "stock_sold", "current_stock", "reorder_level"},
}

def load_data(source):
    folder = ROOT / "data" / source
    data = {}
    for name, columns in FIELDS.items():
        path = folder / f"{name}.csv"
        df = pd.read_csv(path)
        missing = columns - set(df.columns)
        if missing:
            raise ValueError(f"{path.name} missing columns: {', '.join(sorted(missing))}")
        if df[list(columns)].isna().any().any():
            raise ValueError(f"{path.name} has missing data")
        key = {"products":"product_id", "sales":"sale_id", "inventory":"inventory_id"}[name]
        if df[key].duplicated().any():
            raise ValueError(f"{path.name} has duplicate {key}")
        data[name] = df
    p, s, i = [data[n] for n in ("products","sales","inventory")]
    s["sale_date"] = pd.to_datetime(s["sale_date"], format="%Y-%m-%d", errors="raise")
    i["snapshot_date"] = pd.to_datetime(i["snapshot_date"], format="%Y-%m-%d", errors="raise")
    if not set(s["product_id"]).issubset(p["product_id"]) or not set(i["product_id"]).issubset(p["product_id"]):
        raise ValueError("Unknown product IDs")
    if i["product_id"].duplicated().any():
        raise ValueError("More than one snapshot per product")
    if not (i["opening_stock"] + i["stock_received"] - i["stock_sold"] == i["current_stock"]).all():
        raise ValueError("Stock reconciliation failed")
    if not ((s["quantity"] * s["unit_price"] - s["discount_amount"] - s["total_amount"]).abs() < .005).all():
        raise ValueError("Sales reconciliation failed")
    sales = s.merge(p[["product_id","product_name","category","cost_price"]], on="product_id", validate="many_to_one")
    sales["cogs"] = sales["quantity"] * sales["cost_price"]
    sales["gross_profit"] = sales["total_amount"] - sales["cogs"]
    stock = i.merge(p[["product_id","product_name","category","cost_price"]], on="product_id", validate="one_to_one")
    stock["status"] = "Available"
    stock.loc[stock["current_stock"] <= stock["reorder_level"], "status"] = "Low stock"
    stock.loc[stock["current_stock"] == 0, "status"] = "Out of stock"
    return sales, stock

def metrics(sales):
    revenue = float(sales["total_amount"].sum())
    bills = int(sales["bill_id"].nunique())
    units = int(sales["quantity"].sum())
    profit = float(sales["gross_profit"].sum())
    return {
        "revenue": revenue, "bills": bills, "units": units,
        "average_bill": revenue / bills if bills else 0,
        "profit": profit, "margin": profit / revenue * 100 if revenue else 0,
    }

def filter_sales(sales, start, end, categories):
    return sales.loc[
        sales["sale_date"].between(pd.Timestamp(start), pd.Timestamp(end)) &
        sales["category"].isin(categories)
    ].copy()
