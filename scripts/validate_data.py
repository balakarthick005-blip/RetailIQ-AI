"""Validate generated CSV keys, bill integrity, revenue and inventory balances."""
import csv
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw"

def read(name):
    with (ROOT / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def require(test, message):
    if not test:
        raise ValueError(message)

def validate():
    suppliers, products, sales, inventory = [read(n) for n in ("suppliers","products","sales","inventory")]
    for rows, key, expected in [(suppliers,"supplier_id",20), (products,"product_id",200),
                                 (sales,"sale_id",10000), (inventory,"inventory_id",200)]:
        require(len(rows)==expected, f"Wrong count for {key}")
        require(len({r[key] for r in rows})==expected, f"Duplicate {key}")
        require(all(all(v is not None and v!="" for v in r.values()) for r in rows), f"Missing data in {key}")
    supplier_ids = {r["supplier_id"] for r in suppliers}
    product_map = {r["product_id"]: r for r in products}
    require(len({r["category"] for r in products})==15, "Invalid categories")
    for p in products:
        require(p["supplier_id"] in supplier_ids, "Unknown supplier")
        require(0 < Decimal(p["cost_price"]) <= Decimal(p["selling_price"]), "Invalid product price")
    sold, bills = Counter(), defaultdict(list)
    revenue = Decimal("0.00")
    for s in sales:
        p = product_map[s["product_id"]]
        q = int(s["quantity"])
        price, discount, total = (Decimal(s[k]) for k in ("unit_price", "discount_amount", "total_amount"))
        require(q>0 and price==Decimal(p["selling_price"]), "Invalid sale quantity or price")
        require(0<=discount<=q*price and total==q*price-discount, "Incorrect sale amount")
        sold[s["product_id"]] += q
        revenue += total
        bills[s["bill_id"]].append(s)
    for rows in bills.values():
        require(len({(r["sale_date"],r["sale_time"],r["payment_method"]) for r in rows})==1, "Inconsistent bill")
        require(len({r["product_id"] for r in rows})==len(rows), "Repeated product within bill")
    dates = {date.fromisoformat(s["sale_date"]) for s in sales}
    require(len(dates)==90 and (max(dates)-min(dates)).days==89, "Invalid date coverage")
    require({r["product_id"] for r in inventory}==set(product_map), "Inventory does not match product catalog")
    low, out = 0, 0
    for i in inventory:
        p = i["product_id"]
        opening, receipts, sold_qty, closing, reorder = [int(i[k]) for k in ("opening_stock","stock_received","stock_sold","current_stock","reorder_level")]
        require(min(opening, receipts, sold_qty, closing, reorder)>=0, "Negative inventory")
        require(sold_qty==sold[p] and opening+receipts-sold_qty==closing, "Inventory reconciliation failed")
        require(reorder==int(product_map[p]["reorder_level"]), "Reorder level mismatch")
        require(i["snapshot_date"]==max(dates).isoformat(), "Snapshot date mismatch")
        low += 0<closing<=reorder
        out += closing==0
    require(low==16 and out==4, "Alert counts differ from generation targets")
    print("PASS: row counts, keys, missing values, price arithmetic, bill integrity, 90-day coverage, stock reconciliation, alerts")
    print(f"Revenue after discounts: INR {revenue:,.2f}")
    print(f"Unique bills: {len(bills):,}; units sold: {sum(sold.values()):,}; average bill: INR {revenue/len(bills):,.2f}")
    print(f"Low stock (nonzero): {low}; out of stock: {out}")

if __name__ == "__main__":
    validate()
