
import sqlite3, csv
from app import init_db, get_db, get_or_create_vendor, resolve_account_id

init_db()
conn = get_db()
cur = conn.cursor()

with open("seed.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        date = row["date"]
        vendor = row["vendor"]
        desc = row["description"]
        amount = float(row["amount"])
        direction = row["direction"]
        acc = row["account"]
        note = row.get("note") or ""
        v_id = get_or_create_vendor(conn, vendor)
        cur.execute("SELECT id FROM accounts WHERE name=?", (acc,))
        r = cur.fetchone()
        acc_id = r["id"] if r else resolve_account_id(conn, desc, "雜費" if direction=="out" else "銷貨收入")
        cur.execute("INSERT INTO receipts(vendor_id,date,total_amount,payment_method,note) VALUES (?,?,?,?,?)",
                    (v_id, date, amount if direction=='out' else -amount, "seed", note))
        r_id = cur.lastrowid
        cur.execute("INSERT INTO receipt_items(receipt_id,description,qty,unit_price,amount,account_id) VALUES (?,?,?,?,?,?)",
                    (r_id, desc, 1, amount, amount, acc_id))
        cur.execute("INSERT INTO transactions(date,amount,direction,account_id,vendor_id,receipt_id,note) VALUES (?,?,?,?,?,?,?)",
                    (date, amount, direction, acc_id, v_id, r_id, note))
conn.commit()
conn.close()
print("Seed loaded.")
