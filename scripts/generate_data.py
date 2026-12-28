"""Generate reproducible synthetic supermarket data. No third-party packages."""
import argparse
import csv
import random
from collections import Counter
from datetime import date, datetime, time, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw"

# Each entry: product family, approximate price (INR) of one typical unit.
CATALOG = {
    "Grains & Rice": [("Ponni Rice", 70), ("Basmati Rice", 130), ("Idli Rice", 60), ("Wheat Flour", 55)],
    "Pulses": [("Toor Dal", 150), ("Moong Dal", 140), ("Chana Dal", 95), ("Urad Dal", 145)],
    "Oils & Ghee": [("Sunflower Oil", 150), ("Groundnut Oil", 185), ("Coconut Oil", 205), ("Ghee", 620)],
    "Dairy": [("Milk", 31), ("Curd", 45), ("Paneer", 100), ("Butter", 60)],
    "Bakery": [("Bread", 45), ("Rusk", 55), ("Buns", 32), ("Cake", 80)],
    "Snacks": [("Potato Chips", 25), ("Mixture", 45), ("Murukku", 55), ("Popcorn", 35)],
    "Beverages": [("Orange Juice", 40), ("Lemon Drink", 25), ("Cola", 40), ("Buttermilk", 20)],
    "Spices": [("Turmeric Powder", 35), ("Chilli Powder", 55), ("Coriander Powder", 40), ("Garam Masala", 75)],
    "Fresh Produce": [("Potato", 35), ("Onion", 40), ("Tomato", 35), ("Carrot", 55)],
    "Breakfast": [("Oats", 85), ("Corn Flakes", 115), ("Muesli", 145), ("Vermicelli", 42)],
    "Personal Care": [("Soap", 35), ("Shampoo", 120), ("Toothpaste", 65), ("Face Wash", 110)],
    "Household": [("Detergent Powder", 90), ("Dishwash Liquid", 70), ("Floor Cleaner", 95), ("Scrub Pad", 25)],
    "Packaged Foods": [("Noodles", 18), ("Pasta", 65), ("Pickle", 75), ("Tomato Sauce", 90)],
    "Tea & Coffee": [("Tea Powder", 120), ("Filter Coffee", 145), ("Instant Coffee", 160), ("Green Tea", 110)],
    "Sugar & Salt": [("Sugar", 48), ("Jaggery", 65), ("Iodised Salt", 24), ("Rock Salt", 45)],
}
PACKS = {
    "Grains & Rice": ("500 g", "1 kg", "2 kg", "5 kg"),
    "Pulses": ("250 g", "500 g", "1 kg", "2 kg"),
    "Oils & Ghee": ("250 ml", "500 ml", "1 L", "2 L"),
    "Dairy": ("Small", "Regular", "Family", "Value"),
    "Bakery": ("Mini", "Regular", "Family", "Value"),
    "Snacks": ("Small", "Regular", "Family", "Value"),
    "Beverages": ("200 ml", "500 ml", "1 L", "2 L"),
    "Spices": ("50 g", "100 g", "200 g", "500 g"),
    "Fresh Produce": ("250 g", "500 g", "1 kg", "2 kg"),
    "Breakfast": ("Small", "Regular", "Family", "Value"),
    "Personal Care": ("Mini", "Regular", "Family", "Value"),
    "Household": ("Small", "Regular", "Family", "Value"),
    "Packaged Foods": ("Small", "Regular", "Family", "Value"),
    "Tea & Coffee": ("50 g", "100 g", "250 g", "500 g"),
    "Sugar & Salt": ("500 g", "1 kg", "2 kg", "5 kg"),
}
FACTORS = {
    "Grains & Rice": (.5, 1, 2, 5), "Pulses": (.25, .5, 1, 2),
    "Oils & Ghee": (.25, .5, 1, 2), "Beverages": (.4, 1, 2, 4),
    "Spices": (.5, 1, 2, 5), "Fresh Produce": (.25, .5, 1, 2),
    "Tea & Coffee": (.5, 1, 2.5, 5), "Sugar & Salt": (.5, 1, 2, 5),
}
FIELDS = {
    "suppliers": ["supplier_id", "supplier_name", "city"],
    "products": ["product_id", "product_name", "category", "pack_size", "supplier_id", "cost_price", "selling_price", "reorder_level"],
    "sales": ["sale_id", "bill_id", "sale_date", "sale_time", "product_id", "quantity", "unit_price", "discount_amount", "total_amount", "payment_method"],
    "inventory": ["inventory_id", "product_id", "snapshot_date", "opening_stock", "stock_received", "stock_sold", "current_stock", "reorder_level"],
}

def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"

def save(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS[name])
        writer.writeheader()
        writer.writerows(rows)

def generate(seed=42, end_date=date(2026, 12, 27)):
    rng = random.Random(seed)
    start = end_date - timedelta(days=89)
    cities = ["Hosur", "Bengaluru", "Krishnagiri", "Salem", "Coimbatore"]
    suppliers = [
        {"supplier_id": f"SUP{i:03}", "supplier_name": f"Demo Distributor {i:02}", "city": cities[(i-1) % 5]}
        for i in range(1, 21)
    ]
    products, prices, weights = [], {}, []
    for category_index, (category, families) in enumerate(CATALOG.items()):
        count = 14 if category_index < 5 else 13
        # Sample variants so that every family is present.
        variants = [(name, base, i) for name, base in families for i in range(4)]
        chosen = rng.sample(variants, count)
        for name, base, i in chosen:
            p = f"P{len(products)+1:04}"
            size = PACKS[category][i]
            price = max(5, round(base * FACTORS.get(category, (.6, 1, 1.8, 2.6))[i]))
            cost = max(1, round(price * rng.uniform(.68, .88)))
            reorder = rng.randint(6, 24)
            products.append({"product_id": p, "product_name": f"{name} {size}", "category": category,
                             "pack_size": size, "supplier_id": suppliers[(len(products)//5) % 20]["supplier_id"],
                             "cost_price": money(cost*100), "selling_price": money(price*100), "reorder_level": reorder})
            prices[p] = price * 100
            weights.append(rng.uniform(.25, 3) * (1.5 if category in {"Dairy", "Grains & Rice", "Fresh Produce", "Oils & Ghee"} else 1) / (1 + i*.25))
    product_ids = list(prices)
    days = [start + timedelta(days=i) for i in range(90)]
    day_weights = [1.4 if d.weekday() >= 5 else 1 for d in days]
    hours = list(range(8, 22))
    hour_weights = [3, 4, 5, 4, 3, 3, 3, 4, 5, 7, 8, 8, 6, 3]
    bills = []
    remaining = 10000
    while remaining:
        basket_size = min(remaining, rng.choices([1,2,3,4,5,6,7,8], [6,12,18,20,16,11,7,4])[0])
        d = rng.choices(days, day_weights)[0]
        t = time(rng.choices(hours, hour_weights)[0], rng.randrange(60), rng.randrange(60))
        payment = rng.choices(["UPI", "Cash", "Card"], [62, 27, 11])[0]
        basket = set()
        while len(basket) < basket_size:
            basket.add(rng.choices(product_ids, weights)[0])
        # Sort the set to ensure reproducibility across Python processes.
        bills.append((datetime.combine(d, t), payment, sorted(basket)))
        remaining -= basket_size
    bills.sort(key=lambda b: b[0])
    sales, sold = [], Counter()
    for b, (when, payment, basket) in enumerate(bills, 1):
        for p in basket:
            qty = rng.choices([1,2,3,4,5], [65,24,7,3,1])[0]
            gross = prices[p] * qty
            discount = round(gross * rng.choice([.05,.10])) if rng.random() < .12 else 0
            sales.append({"sale_id": f"S{len(sales)+1:06}", "bill_id": f"B{b:05}",
                          "sale_date": when.date().isoformat(), "sale_time": when.time().isoformat(),
                          "product_id": p, "quantity": qty, "unit_price": money(prices[p]),
                          "discount_amount": money(discount), "total_amount": money(gross-discount),
                          "payment_method": payment})
            sold[p] += qty
    inventory = []
    # End-of-period stock snapshot. Aggregate receipts, not dated stock movement.
    out_of_stock = set(rng.sample(product_ids, 4))
    low_stock = set(rng.sample([p for p in product_ids if p not in out_of_stock], 16))
    for i, product in enumerate(products, 1):
        p = product["product_id"]
        reorder = product["reorder_level"]
        closing = 0 if p in out_of_stock else rng.randint(1, reorder) if p in low_stock else rng.randint(reorder+1, reorder*4)
        total_available = sold[p] + closing
        opening = min(total_available, max(1, round(sold[p]*rng.uniform(.15,.55))))
        receipts = total_available - opening
        inventory.append({"inventory_id": f"I{i:04}", "product_id": p, "snapshot_date": end_date.isoformat(),
                          "opening_stock": opening, "stock_received": receipts, "stock_sold": sold[p],
                          "current_stock": closing, "reorder_level": reorder})
    for name, rows in [("suppliers", suppliers), ("products", products), ("sales", sales), ("inventory", inventory)]:
        save(name, rows)
        print(f"{name}.csv: {len(rows):,} rows")
    print(f"{len(bills):,} bills | Date range: {start} to {end_date}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--end-date", type=date.fromisoformat, default=date(2026,12,27))
    args = parser.parse_args()
    generate(args.seed, args.end_date)
