from flask import Flask, request
from pathlib import Path
import sys, requests, uuid
from datetime import datetime

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("orders.db")
CART = "http://127.0.0.1:5003"
PAYMENTS = "http://127.0.0.1:5005"
DELIVERY = "http://127.0.0.1:5006"

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_code TEXT UNIQUE,
            user_id INTEGER NOT NULL, items_json TEXT NOT NULL, total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Order Placed', created_at TEXT NOT NULL)""")

@app.get("/health")
def health(): return ok({"service":"Order Service"})

@app.post("/orders")
def place_order():
    d = request.get_json(silent=True) or {}
    try: user_id = int(d.get("user_id"))
    except (TypeError,ValueError): return error("user_id is required.")
    try:
        response = requests.get(f"{CART}/cart/{user_id}", timeout=4)
        response.raise_for_status()
        cart = response.json()["data"]
    except Exception: return error("Cart service is unavailable.",503)
    if not cart["items"]: return error("Your cart is empty.")
    # A single restaurant per order keeps the class project flow straightforward.
    restaurant_ids = {item["restaurant_id"] for item in cart["items"]}
    if len(restaurant_ids) > 1: return error("Please order from one restaurant at a time.")
    import json
    code = "ORD-" + uuid.uuid4().hex[:8].upper()
    created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with connect(DB) as con:
        cur = con.execute("""INSERT INTO orders(order_code,user_id,items_json,total,status,created_at)
                             VALUES(?,?,?,?,?,?)""",
                          (code,user_id,json.dumps(cart["items"]),cart["total"],"Order Placed",created))
        order_id = cur.lastrowid
    # Clear cart only after the order has been saved.
    requests.delete(f"{CART}/cart/{user_id}", timeout=4)
    # Create a tracking/delivery record; order remains saved if delivery service is down.
    try: requests.post(f"{DELIVERY}/deliveries", json={"order_id":order_id}, timeout=4)
    except requests.RequestException: pass
    return ok({"id":order_id,"order_code":code,"user_id":user_id,"items":cart["items"],
               "total":cart["total"],"status":"Order Placed","created_at":created},
              "Order placed successfully",201)

@app.get("/orders/user/<int:user_id>")
def user_orders(user_id):
    import json
    with connect(DB) as con: data = rows(con.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(user_id,)))
    for item in data: item["items"] = json.loads(item.pop("items_json"))
    return ok(data)

@app.get("/orders/<int:order_id>")
def get_order(order_id):
    import json
    with connect(DB) as con: item = row(con.execute("SELECT * FROM orders WHERE id=?",(order_id,)))
    if not item: return error("Order not found.",404)
    item["items"] = json.loads(item.pop("items_json"))
    return ok(item)

@app.put("/orders/<int:order_id>/status")
def update_order_status(order_id):
    d = request.get_json(silent=True) or {}
    status = (d.get("status") or "").strip()
    allowed = ["Order Placed","Preparing","Ready for Pickup","Out for Delivery","Delivered","Cancelled"]
    if status not in allowed: return error("Invalid order status.")
    with connect(DB) as con:
        cur = con.execute("UPDATE orders SET status=? WHERE id=?", (status,order_id))
        if cur.rowcount == 0: return error("Order not found.",404)
    return ok({"order_id":order_id,"status":status}, "Order status updated")

if __name__ == "__main__":
    init_db()
    app.run(port=5004, debug=False)
