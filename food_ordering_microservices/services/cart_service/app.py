from flask import Flask, request
from pathlib import Path
import sys, requests

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("cart.db")
CATALOG = "http://127.0.0.1:5002"

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS cart_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL, restaurant_id INTEGER NOT NULL,
            food_name TEXT NOT NULL, price REAL NOT NULL, quantity INTEGER NOT NULL,
            UNIQUE(user_id,food_id))""")

@app.get("/health")
def health(): return ok({"service":"Cart Service"})

@app.get("/cart/<int:user_id>")
def view_cart(user_id):
    with connect(DB) as con:
        items = rows(con.execute("SELECT * FROM cart_items WHERE user_id=? ORDER BY id", (user_id,)))
    total = sum(i["price"] * i["quantity"] for i in items)
    return ok({"items":items,"total":round(total,2)})

@app.post("/cart/<int:user_id>/items")
def add_item(user_id):
    d = request.get_json(silent=True) or {}
    try:
        food_id, quantity = int(d.get("food_id")), int(d.get("quantity",1))
    except (TypeError,ValueError): return error("Valid food_id and quantity are required.")
    if quantity < 1: return error("Quantity must be at least 1.")
    try:
        r = requests.get(f"{CATALOG}/restaurants/{int(d.get('restaurant_id'))}/menu", timeout=4)
        r.raise_for_status()
        menu = r.json()["data"]
    except Exception: return error("Restaurant service is unavailable.",503)
    food = next((x for x in menu if x["id"] == food_id and x["available"] == 1), None)
    if not food: return error("Food item is unavailable or does not belong to this restaurant.",404)
    with connect(DB) as con:
        existing = row(con.execute("SELECT * FROM cart_items WHERE user_id=? AND food_id=?", (user_id,food_id)))
        if existing:
            con.execute("UPDATE cart_items SET quantity=quantity+? WHERE id=?", (quantity,existing["id"]))
        else:
            con.execute("""INSERT INTO cart_items(user_id,food_id,restaurant_id,food_name,price,quantity)
                           VALUES(?,?,?,?,?,?)""",
                        (user_id,food_id,int(d["restaurant_id"]),food["name"],food["price"],quantity))
    return view_cart(user_id)

@app.put("/cart/<int:user_id>/items/<int:item_id>")
def change_quantity(user_id,item_id):
    d = request.get_json(silent=True) or {}
    try: quantity = int(d.get("quantity"))
    except (TypeError,ValueError): return error("Quantity must be an integer.")
    if quantity < 1: return error("Quantity must be at least 1. Use DELETE to remove an item.")
    with connect(DB) as con:
        cur = con.execute("UPDATE cart_items SET quantity=? WHERE id=? AND user_id=?", (quantity,item_id,user_id))
        if cur.rowcount == 0: return error("Cart item not found.",404)
    return view_cart(user_id)

@app.delete("/cart/<int:user_id>/items/<int:item_id>")
def remove_item(user_id,item_id):
    with connect(DB) as con:
        cur = con.execute("DELETE FROM cart_items WHERE id=? AND user_id=?", (item_id,user_id))
        if cur.rowcount == 0: return error("Cart item not found.",404)
    return view_cart(user_id)

@app.delete("/cart/<int:user_id>")
def clear_cart(user_id):
    with connect(DB) as con: con.execute("DELETE FROM cart_items WHERE user_id=?", (user_id,))
    return ok({"user_id":user_id}, "Cart cleared")

if __name__ == "__main__":
    init_db()
    app.run(port=5003, debug=False)
