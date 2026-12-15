from flask import Flask, request
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("catalog.db")

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS restaurants(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            address TEXT NOT NULL, cuisine TEXT NOT NULL, rating REAL DEFAULT 4.0)""")
        con.execute("""CREATE TABLE IF NOT EXISTS menu_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, restaurant_id INTEGER NOT NULL,
            name TEXT NOT NULL, description TEXT DEFAULT '', price REAL NOT NULL,
            available INTEGER DEFAULT 1)""")
        count = con.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
        if count == 0:
            restaurants = [
                ("Spice Garden", "12 Main Road", "South Indian", 4.5),
                ("Pizza Corner", "25 Lake View", "Italian", 4.2),
                ("Green Bowl", "8 Market Street", "Healthy Food", 4.4)
            ]
            con.executemany("INSERT INTO restaurants(name,address,cuisine,rating) VALUES(?,?,?,?)", restaurants)
            menu = [
                (1,"Masala Dosa","Crispy dosa with potato filling",80,1),
                (1,"Idli Sambar","Steamed idli with sambar",50,1),
                (1,"Veg Meals","South Indian meals",120,1),
                (2,"Margherita Pizza","Cheese pizza",199,1),
                (2,"Farmhouse Pizza","Vegetable topping pizza",249,1),
                (3,"Paneer Salad","Fresh salad with paneer",160,1),
                (3,"Veg Wrap","Whole wheat vegetable wrap",110,1)
            ]
            con.executemany("INSERT INTO menu_items(restaurant_id,name,description,price,available) VALUES(?,?,?,?,?)", menu)

@app.get("/health")
def health(): return ok({"service":"Restaurant and Menu Service"})

@app.get("/restaurants")
def list_restaurants():
    with connect(DB) as con:
        data = rows(con.execute("SELECT * FROM restaurants ORDER BY id"))
    return ok(data)

@app.post("/restaurants")
def add_restaurant():
    d = request.get_json(silent=True) or {}
    name, address, cuisine = (d.get("name") or "").strip(), (d.get("address") or "").strip(), (d.get("cuisine") or "").strip()
    if not all([name,address,cuisine]): return error("Name, address and cuisine are required.")
    with connect(DB) as con:
        cur = con.execute("INSERT INTO restaurants(name,address,cuisine,rating) VALUES(?,?,?,?)",
                          (name,address,cuisine,float(d.get("rating",4.0))))
        rid = cur.lastrowid
    return ok({"id":rid,"name":name,"address":address,"cuisine":cuisine}, "Restaurant added", 201)

@app.put("/restaurants/<int:rid>")
def update_restaurant(rid):
    d = request.get_json(silent=True) or {}
    with connect(DB) as con:
        existing = row(con.execute("SELECT * FROM restaurants WHERE id=?", (rid,)))
        if not existing: return error("Restaurant not found.",404)
        values = (d.get("name",existing["name"]), d.get("address",existing["address"]),
                  d.get("cuisine",existing["cuisine"]), d.get("rating",existing["rating"]), rid)
        con.execute("UPDATE restaurants SET name=?,address=?,cuisine=?,rating=? WHERE id=?", values)
    return ok({"id":rid}, "Restaurant updated")

@app.delete("/restaurants/<int:rid>")
def delete_restaurant(rid):
    with connect(DB) as con:
        cur = con.execute("DELETE FROM restaurants WHERE id=?", (rid,))
        if cur.rowcount == 0: return error("Restaurant not found.",404)
        con.execute("DELETE FROM menu_items WHERE restaurant_id=?", (rid,))
    return ok({"id":rid}, "Restaurant and its menu deleted")

@app.get("/restaurants/<int:rid>/menu")
def get_menu(rid):
    with connect(DB) as con:
        restaurant = row(con.execute("SELECT id FROM restaurants WHERE id=?", (rid,)))
        if not restaurant: return error("Restaurant not found.",404)
        data = rows(con.execute("SELECT * FROM menu_items WHERE restaurant_id=? ORDER BY id", (rid,)))
    return ok(data)

@app.post("/restaurants/<int:rid>/menu")
def add_menu_item(rid):
    d = request.get_json(silent=True) or {}
    name, price = (d.get("name") or "").strip(), d.get("price")
    if not name or price is None: return error("Food name and price are required.")
    try: price = float(price)
    except (TypeError,ValueError): return error("Price must be a number.")
    if price <= 0: return error("Price must be greater than zero.")
    with connect(DB) as con:
        if not row(con.execute("SELECT id FROM restaurants WHERE id=?", (rid,))): return error("Restaurant not found.",404)
        cur = con.execute("INSERT INTO menu_items(restaurant_id,name,description,price) VALUES(?,?,?,?)",
                          (rid,name,d.get("description",""),price))
    return ok({"id":cur.lastrowid,"restaurant_id":rid,"name":name,"price":price}, "Food item added", 201)

@app.put("/menu/<int:item_id>")
def update_menu_item(item_id):
    d = request.get_json(silent=True) or {}
    with connect(DB) as con:
        item = row(con.execute("SELECT * FROM menu_items WHERE id=?", (item_id,)))
        if not item: return error("Food item not found.",404)
        name = d.get("name",item["name"])
        description = d.get("description",item["description"])
        price = float(d.get("price",item["price"]))
        available = int(d.get("available",item["available"]))
        if price <= 0: return error("Price must be greater than zero.")
        con.execute("UPDATE menu_items SET name=?,description=?,price=?,available=? WHERE id=?",
                    (name,description,price,available,item_id))
    return ok({"id":item_id}, "Food item updated")

@app.delete("/menu/<int:item_id>")
def delete_menu_item(item_id):
    with connect(DB) as con:
        cur = con.execute("DELETE FROM menu_items WHERE id=?", (item_id,))
        if cur.rowcount == 0: return error("Food item not found.",404)
    return ok({"id":item_id}, "Food item deleted")

if __name__ == "__main__":
    init_db()
    app.run(port=5002, debug=False)
