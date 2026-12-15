
from flask import Flask, render_template, request, redirect, url_for, session, flash
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client["food_ordering_db"]

users = db["users"]
restaurants = db["restaurants"]
menu_items = db["menu_items"]
orders = db["orders"]


def init_db():
    users.create_index("email", unique=True)

    if restaurants.count_documents({}) == 0:
        sample_restaurants = [
            {"name": "Spice Garden", "cuisine": "Indian", "address": "RS Puram, Coimbatore"},
            {"name": "Pizza Corner", "cuisine": "Italian", "address": "Peelamedu, Coimbatore"},
            {"name": "Green Bowl", "cuisine": "Healthy Food", "address": "Gandhipuram, Coimbatore"}
        ]

        result = restaurants.insert_many(sample_restaurants)
        restaurant_ids = result.inserted_ids

        sample_menu = [
            {"restaurant_id": restaurant_ids[0], "name": "Paneer Butter Masala", "description": "Paneer in creamy tomato gravy", "price": 180.0},
            {"restaurant_id": restaurant_ids[0], "name": "Veg Biryani", "description": "Aromatic vegetable biryani", "price": 140.0},
            {"restaurant_id": restaurant_ids[0], "name": "Masala Dosa", "description": "Crispy dosa with potato masala", "price": 90.0},
            {"restaurant_id": restaurant_ids[1], "name": "Margherita Pizza", "description": "Classic cheese pizza", "price": 220.0},
            {"restaurant_id": restaurant_ids[1], "name": "Farmhouse Pizza", "description": "Pizza with fresh vegetables", "price": 280.0},
            {"restaurant_id": restaurant_ids[1], "name": "Garlic Bread", "description": "Toasted garlic bread", "price": 110.0},
            {"restaurant_id": restaurant_ids[2], "name": "Veg Salad Bowl", "description": "Fresh seasonal vegetables", "price": 130.0},
            {"restaurant_id": restaurant_ids[2], "name": "Grilled Sandwich", "description": "Whole wheat vegetable sandwich", "price": 120.0},
            {"restaurant_id": restaurant_ids[2], "name": "Fruit Smoothie", "description": "Fresh fruit smoothie", "price": 100.0}
        ]

        menu_items.insert_many(sample_menu)

    if users.find_one({"email": "admin@food.com"}) is None:
        users.insert_one({
            "name": "Administrator",
            "email": "admin@food.com",
            "password": generate_password_hash("admin123"),
            "role": "admin"
        })


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))

            if session.get("role") != role:
                flash("You are not allowed to access that page.")
                return redirect(url_for("restaurant_list"))

            return fn(*args, **kwargs)
        return wrapper
    return decorator


@app.route("/")
def home():
    return redirect(url_for("restaurant_list"))


# 1. USER ACCOUNTS
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or len(password) < 6:
            flash("Enter a name and a password with at least 6 characters.")
            return redirect(url_for("register"))

        try:
            users.insert_one({
                "name": name,
                "email": email,
                "password": generate_password_hash(password),
                "role": "customer"
            })

            flash("Account created. Please log in.")
            return redirect(url_for("login"))

        except Exception as error:
            if "duplicate key" in str(error).lower():
                flash("That email address is already registered.")
            else:
                app.logger.exception("Registration failed")
                flash("Could not create account. Check the MongoDB connection.")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = users.find_one({"email": email})

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = str(user["_id"])
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("restaurant_list"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


# 2. RESTAURANT LISTING
@app.route("/restaurants")
def restaurant_list():
    rows = list(restaurants.find().sort("name", 1))
    return render_template("restaurants.html", restaurants=rows)


# 3. FOOD MENU
@app.route("/restaurant/<restaurant_id>")
def menu(restaurant_id):
    try:
        restaurant = restaurants.find_one({"_id": ObjectId(restaurant_id)})
    except Exception:
        restaurant = None

    if not restaurant:
        flash("Restaurant not found.")
        return redirect(url_for("restaurant_list"))

    items = list(menu_items.find({"restaurant_id": restaurant["_id"]}).sort("name", 1))

    return render_template("menu.html", restaurant=restaurant, items=items)


# 4. SHOPPING CART
@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    cart_items = []
    total = 0

    for item_id, quantity in cart_data.items():
        try:
            item = menu_items.find_one({"_id": ObjectId(item_id)})
        except Exception:
            item = None

        if item:
            restaurant = restaurants.find_one({"_id": item["restaurant_id"]})
            subtotal = item["price"] * quantity
            total += subtotal

            cart_items.append({
                "id": str(item["_id"]),
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "subtotal": subtotal,
                "restaurant_id": str(item["restaurant_id"]),
                "restaurant_name": restaurant["name"] if restaurant else "Restaurant"
            })

    return render_template("cart.html", items=cart_items, total=total)


@app.route("/cart/add/<item_id>", methods=["POST"])
def add_to_cart(item_id):
    try:
        item = menu_items.find_one({"_id": ObjectId(item_id)})
    except Exception:
        item = None

    if not item:
        flash("Menu item not found.")
        return redirect(url_for("restaurant_list"))

    try:
        quantity = max(1, min(int(request.form.get("quantity", 1)), 20))
    except ValueError:
        quantity = 1

    cart_data = session.get("cart", {})
    key = str(item["_id"])
    cart_data[key] = min(cart_data.get(key, 0) + quantity, 20)

    session["cart"] = cart_data
    flash("Item added to cart.")

    return redirect(url_for("cart"))


@app.route("/cart/update/<item_id>", methods=["POST"])
def update_cart(item_id):
    cart_data = session.get("cart", {})

    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1

    if quantity <= 0:
        cart_data.pop(item_id, None)
    else:
        cart_data[item_id] = min(quantity, 20)

    session["cart"] = cart_data
    return redirect(url_for("cart"))


@app.route("/cart/remove/<item_id>", methods=["POST"])
def remove_from_cart(item_id):
    cart_data = session.get("cart", {})
    cart_data.pop(item_id, None)
    session["cart"] = cart_data

    return redirect(url_for("cart"))


# 5. ORDER PLACEMENT + 6. DEMO ONLINE PAYMENT
@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_data = session.get("cart", {})

    if not cart_data:
        flash("Your cart is empty.")
        return redirect(url_for("restaurant_list"))

    cart_items = []
    restaurant_ids = set()
    total = 0

    for item_id, quantity in cart_data.items():
        try:
            item = menu_items.find_one({"_id": ObjectId(item_id)})
        except Exception:
            item = None

        if item:
            restaurant_ids.add(str(item["restaurant_id"]))
            total += item["price"] * quantity
            cart_items.append((item, quantity))

    if not cart_items:
        session.pop("cart", None)
        return redirect(url_for("restaurant_list"))

    if len(restaurant_ids) != 1:
        flash("Please order from one restaurant at a time.")
        return redirect(url_for("cart"))

    restaurant_id = ObjectId(next(iter(restaurant_ids)))

    if request.method == "POST":
        payment_method = request.form.get("payment_method", "Demo Online Payment")

        payment_status = (
            "Paid (Demo)"
            if payment_method == "Demo Online Payment"
            else "Cash on Delivery"
        )

        order_document = {
            "user_id": ObjectId(session["user_id"]),
            "restaurant_id": restaurant_id,
            "items": [
                {
                    "item_name": item["name"],
                    "quantity": quantity,
                    "price": item["price"]
                }
                for item, quantity in cart_items
            ],
            "total": round(total, 2),
            "payment_method": payment_method,
            "payment_status": payment_status,
            "order_status": "Placed",
            "delivery_person": "",
            "delivery_status": "Not assigned",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        result = orders.insert_one(order_document)
        session.pop("cart", None)

        flash(f"Order #{result.inserted_id} placed successfully.")

        return redirect(url_for("track_order", order_id=str(result.inserted_id)))

    return render_template("checkout.html", items=cart_items, total=total)


# 7. ORDER TRACKING
@app.route("/orders")
@login_required
def order_list():
    user_orders = list(
        orders.find({"user_id": ObjectId(session["user_id"])}).sort("_id", -1)
    )

    for order in user_orders:
        restaurant = restaurants.find_one({"_id": order["restaurant_id"]})
        order["restaurant_name"] = restaurant["name"] if restaurant else "Restaurant"

    return render_template("orders.html", orders=user_orders)


@app.route("/track/<order_id>")
@login_required
def track_order(order_id):
    try:
        order = orders.find_one({
            "_id": ObjectId(order_id),
            "user_id": ObjectId(session["user_id"])
        })
    except Exception:
        order = None

    if not order:
        flash("Order not found.")
        return redirect(url_for("order_list"))

    restaurant = restaurants.find_one({
        "_id": order["restaurant_id"]
    })

    order["restaurant_name"] = restaurant["name"] if restaurant else "Restaurant"

    return render_template(
        "track.html",
        order=order,
        items=order.get("items", [])
    )

# 8. DELIVERY MANAGEMENT (ADMIN ONLY)
@app.route("/delivery")
@role_required("admin")
def delivery():
    all_orders = list(orders.find().sort("_id", -1))

    for order in all_orders:
        user = users.find_one({"_id": order["user_id"]})
        restaurant = restaurants.find_one({"_id": order["restaurant_id"]})

        order["customer_name"] = user["name"] if user else "Customer"
        order["restaurant_name"] = restaurant["name"] if restaurant else "Restaurant"

    return render_template("delivery.html", orders=all_orders)


@app.route("/delivery/update/<order_id>", methods=["POST"])
@role_required("admin")
def update_delivery(order_id):
    delivery_person = request.form.get("delivery_person", "").strip()
    delivery_status = request.form.get("delivery_status", "Assigned")
    order_status = request.form.get("order_status", "Preparing")

    allowed_delivery = {"Assigned", "Picked up", "On the way", "Delivered"}
    allowed_order = {
        "Placed", "Preparing", "Ready for pickup",
        "Out for delivery", "Delivered", "Cancelled"
    }

    if delivery_status not in allowed_delivery:
        delivery_status = "Assigned"

    if order_status not in allowed_order:
        order_status = "Preparing"

    try:
        result = orders.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "delivery_person": delivery_person,
                "delivery_status": delivery_status,
                "order_status": order_status
            }}
        )

        if result.matched_count:
            flash(f"Delivery details updated for order #{order_id}.")
        else:
            flash("Order not found.")

    except Exception:
        flash("Invalid order ID.")

    return redirect(url_for("delivery"))


if __name__ == "__main__":
    try:
        client.admin.command("ping")
        init_db()

        print("MongoDB connected successfully.")
        print("Database: food_ordering_db")

    except Exception as error:
        print("MongoDB connection failed:", error)
        print("Start MongoDB or configure MONGO_URI, then run app.py again.")
        raise

    app.run(debug=True)
