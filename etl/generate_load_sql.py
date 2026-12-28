"""Validate the Day 1 demo and generate an Oracle 10g SQL*Plus import script."""
from pathlib import Path
from datetime import date, time
from decimal import Decimal
import csv
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_data import validate

TABLES = {
    "suppliers": ("supplier_id", "supplier_name", "city"),
    "products": ("product_id", "product_name", "category", "pack_size", "supplier_id", "cost_price", "selling_price", "reorder_level"),
    "sales": ("sale_id", "bill_id", "sale_date", "sale_time", "product_id", "quantity", "unit_price", "discount_amount", "total_amount", "payment_method"),
    "inventory": ("inventory_id", "product_id", "snapshot_date", "opening_stock", "stock_received", "stock_sold", "current_stock", "reorder_level"),
}
DATES = {"sale_date", "snapshot_date"}
INTS = {"quantity", "reorder_level", "opening_stock", "stock_received", "stock_sold", "current_stock"}
MONEY = {"cost_price", "selling_price", "unit_price", "discount_amount", "total_amount"}

def literal(column, value):
    if column in DATES:
        return "DATE '" + date.fromisoformat(value).isoformat() + "'"
    if column in INTS:
        return str(int(value))
    if column in MONEY:
        number = Decimal(value)
        if not number.is_finite():
            raise ValueError("Non-finite money value")
        return format(number, "f")
    if column == "sale_time":
        value = time.fromisoformat(value).isoformat()
    if "\n" in value or "\r" in value:
        raise ValueError("Multiline text is not supported")
    return "'" + value.replace("'", "''") + "'"

def merge(table, columns, row):
    pk = columns[0]
    source = ", ".join(f"{literal(c, row[c])} {c}" for c in columns)
    updates = ", ".join(f"t.{c} = s.{c}" for c in columns[1:])
    names = ", ".join(columns)
    values = ", ".join(f"s.{c}" for c in columns)
    return (f"MERGE INTO {table} t\nUSING (SELECT {source} FROM dual) s\n"
            f"ON (t.{pk} = s.{pk})\nWHEN MATCHED THEN UPDATE SET {updates}\n"
            f"WHEN NOT MATCHED THEN INSERT ({names}) VALUES ({values});\n")

def main():
    validate()
    output = ROOT / "database" / "load_data.sql"
    temporary = output.with_suffix(".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as out:
            out.write("WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK\n"
                      "WHENEVER OSERROR EXIT FAILURE ROLLBACK\n"
                      "SET DEFINE OFF\nSET ECHO OFF\nSET FEEDBACK OFF\n")
            for table, columns in TABLES.items():
                with (ROOT / "data" / "raw" / f"{table}.csv").open(newline="", encoding="utf-8") as source:
                    reader = csv.DictReader(source)
                    if tuple(reader.fieldnames or ()) != columns:
                        raise ValueError(f"Unexpected columns in {table}.csv")
                    count = 0
                    for row in reader:
                        out.write(merge(table, columns, row))
                        count += 1
                    print(f"Prepared {count:,} rows for {table}")
            out.write("COMMIT;\nSET FEEDBACK ON\nPROMPT Load committed successfully.\n")
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    print(f"Generated: {output}")

if __name__ == "__main__":
    main()
