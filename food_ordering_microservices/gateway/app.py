from flask import Flask, request, jsonify, send_from_directory
from pathlib import Path
import sys, requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from config import SERVICES

app = Flask(__name__, static_folder=str(ROOT / "frontend" / "static"),
            template_folder=str(ROOT / "frontend" / "templates"))

@app.get("/")
def home():
    return send_from_directory(ROOT / "frontend" / "templates", "index.html")

def forward(service, path):
    url = SERVICES[service] + path
    try:
        response = requests.request(request.method, url, params=request.args,
                                    json=request.get_json(silent=True),
                                    timeout=8)
        return (response.content, response.status_code,
                {"Content-Type": response.headers.get("Content-Type","application/json")})
    except requests.RequestException:
        return jsonify({"success":False,"message":f"{service.title()} service is unavailable. Check that all services are running."}),503

@app.route("/api/users/register", methods=["POST"])
def register(): return forward("users","/users/register")
@app.route("/api/users/login", methods=["POST"])
def login(): return forward("users","/users/login")
@app.route("/api/users/<int:user_id>", methods=["GET","PUT"])
def user_profile(user_id): return forward("users",f"/users/{user_id}")

@app.route("/api/restaurants", methods=["GET","POST"])
def restaurants(): return forward("catalog","/restaurants")
@app.route("/api/restaurants/<int:rid>", methods=["PUT","DELETE"])
def restaurant(rid): return forward("catalog",f"/restaurants/{rid}")
@app.route("/api/restaurants/<int:rid>/menu", methods=["GET","POST"])
def menu(rid): return forward("catalog",f"/restaurants/{rid}/menu")
@app.route("/api/menu/<int:item_id>", methods=["PUT","DELETE"])
def menu_item(item_id): return forward("catalog",f"/menu/{item_id}")

@app.route("/api/cart/<int:user_id>", methods=["GET","DELETE"])
def cart(user_id): return forward("cart",f"/cart/{user_id}")
@app.route("/api/cart/<int:user_id>/items", methods=["POST"])
def cart_add(user_id): return forward("cart",f"/cart/{user_id}/items")
@app.route("/api/cart/<int:user_id>/items/<int:item_id>", methods=["PUT","DELETE"])
def cart_item(user_id,item_id): return forward("cart",f"/cart/{user_id}/items/{item_id}")

@app.route("/api/orders", methods=["POST"])
def orders(): return forward("orders","/orders")
@app.route("/api/orders/user/<int:user_id>", methods=["GET"])
def user_orders(user_id): return forward("orders",f"/orders/user/{user_id}")
@app.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order(order_id): return forward("orders",f"/orders/{order_id}")
@app.route("/api/orders/<int:order_id>/status", methods=["PUT"])
def order_status(order_id): return forward("orders",f"/orders/{order_id}/status")

@app.route("/api/payments", methods=["POST"])
def payments(): return forward("payments","/payments")
@app.route("/api/payments/order/<int:order_id>", methods=["GET"])
def payment_order(order_id): return forward("payments",f"/payments/order/{order_id}")
@app.route("/api/payments/user/<int:user_id>", methods=["GET"])
def user_payments(user_id): return forward("payments",f"/payments/user/{user_id}")

@app.route("/api/deliveries", methods=["GET"])
def deliveries(): return forward("delivery","/deliveries")
@app.route("/api/deliveries/assign", methods=["POST"])
def assign_delivery(): return forward("delivery","/deliveries/assign")
@app.route("/api/deliveries/<int:order_id>", methods=["PUT"])
def update_delivery(order_id): return forward("delivery",f"/deliveries/{order_id}")
@app.route("/api/tracking/order/<int:order_id>", methods=["GET"])
def tracking(order_id): return forward("delivery",f"/tracking/order/{order_id}")

@app.get("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(ROOT / "frontend" / "static", filename)

if __name__ == "__main__":
    app.run(port=5000, debug=False)
