from flask import Flask, request
from pathlib import Path
import sys
from datetime import datetime

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("delivery.db")

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS deliveries(
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER UNIQUE NOT NULL,
            delivery_person TEXT DEFAULT 'Not assigned', phone TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Waiting for assignment',
            updated_at TEXT NOT NULL)""")

@app.get("/health")
def health(): return ok({"service":"Delivery and Tracking Service"})

@app.post("/deliveries")
def create_delivery():
    d = request.get_json(silent=True) or {}
    try: order_id = int(d.get("order_id"))
    except (TypeError,ValueError): return error("order_id is required.")
    with connect(DB) as con:
        existing = row(con.execute("SELECT * FROM deliveries WHERE order_id=?",(order_id,)))
        if existing: return ok(existing,"Delivery record already exists")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = con.execute("INSERT INTO deliveries(order_id,updated_at) VALUES(?,?)",(order_id,now))
        item = row(con.execute("SELECT * FROM deliveries WHERE id=?",(cur.lastrowid,)))
    return ok(item,"Delivery record created",201)

@app.post("/deliveries/assign")
def assign_delivery():
    d = request.get_json(silent=True) or {}
    try: order_id = int(d.get("order_id"))
    except (TypeError,ValueError): return error("order_id is required.")
    person, phone = (d.get("delivery_person") or "").strip(), (d.get("phone") or "").strip()
    if not person: return error("Delivery person name is required.")
    with connect(DB) as con:
        item = row(con.execute("SELECT * FROM deliveries WHERE order_id=?",(order_id,)))
        if not item: return error("Delivery record not found.",404)
        con.execute("""UPDATE deliveries SET delivery_person=?,phone=?,status=?,updated_at=? WHERE order_id=?""",
                    (person,phone,"Assigned",datetime.now().strftime("%Y-%m-%d %H:%M:%S"),order_id))
    return ok({"order_id":order_id,"delivery_person":person,"phone":phone,"status":"Assigned"},"Delivery person assigned")

@app.put("/deliveries/<int:order_id>")
def update_delivery(order_id):
    d = request.get_json(silent=True) or {}
    status = (d.get("status") or "").strip()
    allowed = ["Waiting for assignment","Assigned","Picked Up","On the Way","Delivered"]
    if status not in allowed: return error("Invalid delivery status.")
    with connect(DB) as con:
        item = row(con.execute("SELECT * FROM deliveries WHERE order_id=?",(order_id,)))
        if not item: return error("Delivery record not found.",404)
        con.execute("UPDATE deliveries SET status=?,updated_at=? WHERE order_id=?",
                    (status,datetime.now().strftime("%Y-%m-%d %H:%M:%S"),order_id))
    return ok({"order_id":order_id,"status":status},"Delivery status updated")

@app.get("/tracking/order/<int:order_id>")
def track_order(order_id):
    with connect(DB) as con: item = row(con.execute("SELECT * FROM deliveries WHERE order_id=?",(order_id,)))
    if not item: return error("Tracking information not found.",404)
    return ok(item)

@app.get("/deliveries")
def list_deliveries():
    with connect(DB) as con: data = rows(con.execute("SELECT * FROM deliveries ORDER BY id DESC"))
    return ok(data)

if __name__ == "__main__":
    init_db()
    app.run(port=5006, debug=False)
