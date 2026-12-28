"""Local, persistent delivery ledger for a single demo store."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sqlite3
import uuid

DB = Path(__file__).resolve().parents[1]/".retailiq_state"/"delivery.sqlite3"
LEASE_SECONDS=900

def open_db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB,timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS deliveries (delivery_key TEXT PRIMARY KEY, token TEXT NOT NULL, state TEXT NOT NULL, updated REAL NOT NULL)")
    return db

def claim(notification_key, recipient_scope):
    key=hashlib.sha256((notification_key+"|"+recipient_scope).encode()).hexdigest()
    now=datetime.now(timezone.utc).timestamp()
    token=uuid.uuid4().hex
    with open_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT state,updated FROM deliveries WHERE delivery_key=?",(key,)).fetchone()
        if row and (row[0]=="sent" or (row[0]=="pending" and now-row[1]<LEASE_SECONDS)):
            return {"should_send":False,"delivery_key":key,"delivery_reason":"already sent" if row[0]=="sent" else "delivery pending"}
        db.execute("INSERT OR REPLACE INTO deliveries VALUES (?,?,?,?)",(key,token,"pending",now))
    return {"should_send":True,"delivery_key":key,"claim_token":token,"delivery_reason":"reserved"}

def complete(key,token):
    with open_db() as db:
        cursor=db.execute("UPDATE deliveries SET state='sent',updated=? WHERE delivery_key=? AND token=? AND state='pending'",
                          (datetime.now(timezone.utc).timestamp(),key,token))
        if cursor.rowcount==1:
            return True
        row=db.execute("SELECT state,token FROM deliveries WHERE delivery_key=?",(key,)).fetchone()
        return bool(row and row[0]=="sent" and row[1]==token)
