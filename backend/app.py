
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import sqlite3, csv, io, datetime, re

DB_PATH = "data.db"

app = FastAPI(title="Receipt Finance MVP", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT,
            name TEXT,
            type TEXT CHECK(type IN ('revenue','cogs','expense','other'))
        );
        CREATE TABLE IF NOT EXISTS receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id INTEGER,
            date TEXT NOT NULL,
            total_amount REAL NOT NULL,
            payment_method TEXT,
            note TEXT,
            FOREIGN KEY(vendor_id) REFERENCES vendors(id)
        );
        CREATE TABLE IF NOT EXISTS receipt_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_id INTEGER NOT NULL,
            description TEXT,
            qty REAL,
            unit_price REAL,
            amount REAL NOT NULL,
            account_id INTEGER,
            FOREIGN KEY(receipt_id) REFERENCES receipts(id) ON DELETE CASCADE,
            FOREIGN KEY(account_id) REFERENCES accounts(id)
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            direction TEXT CHECK(direction IN ('in','out')) NOT NULL,
            account_id INTEGER,
            vendor_id INTEGER,
            receipt_id INTEGER,
            note TEXT,
            FOREIGN KEY(account_id) REFERENCES accounts(id),
            FOREIGN KEY(vendor_id) REFERENCES vendors(id),
            FOREIGN KEY(receipt_id) REFERENCES receipts(id)
        );
        """
    )
    # Seed accounts if empty
    cur.execute("SELECT COUNT(*) AS c FROM accounts")
    if cur.fetchone()["c"] == 0:
        accounts = [
            ("4001", "銷貨收入", "revenue"),
            ("5101", "商品進貨", "cogs"),
            ("6101", "水電", "expense"),
            ("6102", "房租", "expense"),
            ("6103", "廣告行銷", "expense"),
            ("6199", "雜費", "expense"),
            ("9999", "其他", "other"),
        ]
        cur.executemany("INSERT INTO accounts(code,name,type) VALUES (?,?,?)", accounts)
    conn.commit()
    conn.close()

init_db()

@app.get("/health")
def health():
    return {"ok": True}

def get_or_create_vendor(conn, name: str):
    if not name:
        return None
    cur = conn.cursor()
    cur.execute("SELECT id FROM vendors WHERE name=?", (name,))
    row = cur.fetchone()
    if row:
        return row["id"]
    cur.execute("INSERT INTO vendors(name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid

def resolve_account_id(conn, description: str, fallback_name: str = "雜費"):
    cur = conn.cursor()
    mapping = [
        (r"電|台電|水電|電費|瓦時", "水電"),
        (r"租|房租|租金", "房租"),
        (r"廣告|facebook|google ads|行銷|貼文推廣", "廣告行銷"),
        (r"進貨|採購|Cost of goods|貨款", "商品進貨"),
        (r"營收|銷售|賣出", "銷貨收入"),
    ]
    name = None
    for pat, nm in mapping:
        if description and re.search(pat, description, re.I):
            name = nm
            break
    if name is None:
        name = fallback_name
    cur.execute("SELECT id FROM accounts WHERE name=?", (name,))
    row = cur.fetchone()
    return row["id"] if row else None

@app.post("/receipts/upload")
async def upload_receipt(file: UploadFile = File(...), vendor: str = Form(None), date: str = Form(None), note: str = Form(None)):
    """
    MVP: 不做真正 OCR。僅示範流程：
    - 解析檔名中的關鍵詞決定科目
    - 建立一張 receipt 與一條 item + transactions
    """
    content = await file.read()
    # Fake parse: try to find number in filename as amount
    filename = file.filename or "receipt.jpg"
    m = re.search(r"(\d+[.,]?\d*)", filename)
    amount = float(m.group(1).replace(",", "")) if m else 100.0
    if not date:
        date = datetime.date.today().isoformat()
    if not vendor:
        vendor = "未知供應商"
    conn = get_db()
    v_id = get_or_create_vendor(conn, vendor)
    cur = conn.cursor()
    cur.execute("INSERT INTO receipts(vendor_id,date,total_amount,payment_method,note) VALUES (?,?,?,?,?)",
                (v_id, date, amount, "cash", note))
    r_id = cur.lastrowid
    acc_id = resolve_account_id(conn, filename + (note or ""))
    cur.execute("INSERT INTO receipt_items(receipt_id,description,qty,unit_price,amount,account_id) VALUES (?,?,?,?,?,?)",
                (r_id, "自動解析項目", 1, amount, amount, acc_id))
    # Direction: assume expense unless file looks like revenue
    direction = "out"
    if re.search(r"sale|revenue|銷|營收", filename+ (note or ""), re.I):
        direction = "in"
        # map to revenue
        cur.execute("SELECT id FROM accounts WHERE name='銷貨收入'")
        acc_row = cur.fetchone()
        if acc_row: acc_id = acc_row["id"]
    cur.execute("INSERT INTO transactions(date,amount,direction,account_id,vendor_id,receipt_id,note) VALUES (?,?,?,?,?,?,?)",
                (date, amount, direction, acc_id, v_id, r_id, f"via {filename}"))
    conn.commit()
    conn.close()
    return {"ok": True, "receipt_id": r_id, "guess_amount": amount}

@app.post("/import/csv")
async def import_csv(file: UploadFile = File(...)):
    """
    CSV columns: date,vendor,description,amount,direction,account(optional),note(optional)
    """
    text = (await file.read()).decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(text))
    conn = get_db()
    cur = conn.cursor()
    n = 0
    for row in reader:
        date = (row.get("date") or "").strip() or datetime.date.today().isoformat()
        vendor = (row.get("vendor") or "未知供應商").strip()
        desc = (row.get("description") or "").strip()
        amount = float(row.get("amount") or 0)
        direction = (row.get("direction") or "out").strip()
        acc_name = (row.get("account") or "").strip()
        note = (row.get("note") or "").strip()
        v_id = get_or_create_vendor(conn, vendor)
        acc_id = None
        if acc_name:
            cur.execute("SELECT id FROM accounts WHERE name=?", (acc_name,))
            r = cur.fetchone()
            if r: acc_id = r["id"]
        if not acc_id:
            acc_id = resolve_account_id(conn, desc, "雜費" if direction=="out" else "銷貨收入")
        # Insert synthetic receipt per row for traceability
        cur.execute("INSERT INTO receipts(vendor_id,date,total_amount,payment_method,note) VALUES (?,?,?,?,?)",
                    (v_id, date, amount if direction=="out" else -amount, "csv", note))
        r_id = cur.lastrowid
        cur.execute("INSERT INTO receipt_items(receipt_id,description,qty,unit_price,amount,account_id) VALUES (?,?,?,?,?,?)",
                    (r_id, desc or "CSV 項目", 1, amount, amount, acc_id))
        cur.execute("INSERT INTO transactions(date,amount,direction,account_id,vendor_id,receipt_id,note) VALUES (?,?,?,?,?,?,?)",
                    (date, amount, direction, acc_id, v_id, r_id, note))
        n += 1
    conn.commit()
    conn.close()
    return {"ok": True, "imported": n}

@app.get("/reports/overview")
def reports_overview(months: int = 12):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        WITH m AS (
            SELECT strftime('%Y-%m', date) AS ym,
                   SUM(CASE WHEN direction='in' THEN amount ELSE 0 END) AS revenue,
                   SUM(CASE WHEN direction='out' THEN amount ELSE 0 END) AS expense
            FROM transactions
            GROUP BY 1
            ORDER BY 1 DESC
            LIMIT ?
        )
        SELECT ym, COALESCE(revenue,0) revenue, COALESCE(expense,0) expense,
               (COALESCE(revenue,0)-COALESCE(expense,0)) AS profit
        FROM m ORDER BY ym ASC
    """, (months,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"trend": rows}

def parse_period(question: str):
    # very naive Chinese month matcher e.g., 2025年9月 -> 2025-09
    m = re.search(r"(20\d{2})[年/-]?(\d{1,2})[月]?", question)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    # keywords: 本月/上月
    today = datetime.date.today().replace(day=1)
    if "本月" in question or "這個月" in question:
        return today.strftime("%Y-%m")
    if "上月" in question or "上個月" in question:
        prev = (today - datetime.timedelta(days=1)).replace(day=1)
        return prev.strftime("%Y-%m")
    return None

@app.post("/nlq/query")
async def nlq_query(payload: dict):
    q = payload.get("question", "")
    period = parse_period(q)
    # map keywords to account names
    key_map = {
        r"水電|電費|水費": "水電",
        r"房租|租金": "房租",
        r"廣告|行銷": "廣告行銷",
        r"進貨|採購": "商品進貨",
        r"收入|營收|銷售": "銷貨收入",
    }
    acc_name = None
    for pat, nm in key_map.items():
        if re.search(pat, q):
            acc_name = nm
            break
    conn = get_db()
    cur = conn.cursor()
    sql = "SELECT strftime('%Y-%m', t.date) ym, SUM(t.amount) amt FROM transactions t"
    conds = []
    params = []
    if acc_name:
        sql += " JOIN accounts a ON a.id=t.account_id"
        conds.append("a.name=?")
        params.append(acc_name)
    if period:
        conds.append("strftime('%Y-%m', t.date)=?")
        params.append(period)
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " GROUP BY ym ORDER BY ym"
    cur.execute(sql, params)
    data = cur.fetchall()
    conn.close()
    rows = [{"month": r["ym"], "amount": r["amt"]} for r in data]
    answer = "查無資料"
    if rows:
        answer = f"{acc_name or '總額'}於 {rows[-1]['month']} 為 {rows[-1]['amount']:.0f}"
    return {"answer": answer, "rows": rows, "sql": sql, "params": params}
