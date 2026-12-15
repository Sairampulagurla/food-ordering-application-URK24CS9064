from flask import Flask, request
from pathlib import Path
import sys, requests, uuid
from datetime import datetime

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("payments.db")
ORDERS = "http://127.0.0.1:5004"

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, transaction_id TEXT UNIQUE,
            order_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            amount REAL NOT NULL, method TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL)""")

@app.get("/health")
def health(): return ok({"service":"Payment Service"})

@app.post("/payments")
def make_payment():
    d = request.get_json(silent=True) or {}
    try: order_id, user_id = int(d.get("order_id")), int(d.get("user_id"))
    except (TypeError,ValueError): return error("order_id and user_id are required.")
    method = (d.get("method") or "Demo UPI").strip()
    try:
        r = requests.get(f"{ORDERS}/orders/{order_id}", timeout=4)
        r.raise_for_status()
        order = r.json()["data"]
    except Exception: return error("Order not found or order service unavailable.",404)
    if order["user_id"] != user_id: return error("This order does not belong to this user.",403)
    with connect(DB) as con:
        existing = row(con.execute("SELECT * FROM payments WHERE order_id=?",(order_id,)))
        if existing: return ok(existing, "Payment already recorded")
        transaction = "TXN-" + uuid.uuid4().hex[:10].upper()
        created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = con.execute("""INSERT INTO payments(transaction_id,order_id,user_id,amount,method,status,created_at)
                             VALUES(?,?,?,?,?,?,?)""",
                          (transaction,order_id,user_id,order["total"],method,"SUCCESS",created))
        payment_id = cur.lastrowid
    return ok({"id":payment_id,"transaction_id":transaction,"order_id":order_id,
               "user_id":user_id,"amount":order["total"],"method":method,
               "status":"SUCCESS","created_at":created},
              "Demo payment successful",201)

@app.get("/payments/order/<int:order_id>")
def payment_for_order(order_id):
    with connect(DB) as con: payment = row(con.execute("SELECT * FROM payments WHERE order_id=?",(order_id,)))
    if not payment: return error("Payment not found.",404)
    return ok(payment)

@app.get("/payments/user/<int:user_id>")
def user_payments(user_id):
    with connect(DB) as con: data = rows(con.execute("SELECT * FROM payments WHERE user_id=? ORDER BY id DESC",(user_id,)))
    return ok(data)

if __name__ == "__main__":
    init_db()
    app.run(port=5005, debug=False)
