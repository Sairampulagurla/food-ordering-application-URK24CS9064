from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from pathlib import Path
import sys, re

sys.path.append(str(Path(__file__).resolve().parents[2]))
from common import connect, row, rows, error, ok

app = Flask(__name__)
DB = Path(__file__).with_name("users.db")

def init_db():
    with connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, phone TEXT DEFAULT '')""")

@app.get("/health")
def health():
    return ok({"service": "User Service"})

@app.post("/users/register")
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (data.get("name") or "").strip(), (data.get("email") or "").strip().lower(), data.get("password") or ""
    phone = (data.get("phone") or "").strip()
    if not name or not email or not password:
        return error("Name, email and password are required.")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return error("Enter a valid email address.")
    if len(password) < 6:
        return error("Password must contain at least 6 characters.")
    try:
        with connect(DB) as con:
            cur = con.execute("INSERT INTO users(name,email,password_hash,phone) VALUES(?,?,?,?)",
                              (name, email, generate_password_hash(password), phone))
            user_id = cur.lastrowid
        return ok({"id": user_id, "name": name, "email": email, "phone": phone}, "Account created", 201)
    except Exception:
        return error("This email is already registered.", 409)

@app.post("/users/login")
def login():
    data = request.get_json(silent=True) or {}
    email, password = (data.get("email") or "").strip().lower(), data.get("password") or ""
    with connect(DB) as con:
        user = row(con.execute("SELECT * FROM users WHERE email=?", (email,)))
    if not user or not check_password_hash(user["password_hash"], password):
        return error("Invalid email or password.", 401)
    return ok({"id": user["id"], "name": user["name"], "email": user["email"], "phone": user["phone"]}, "Login successful")

@app.get("/users/<int:user_id>")
def get_user(user_id):
    with connect(DB) as con:
        user = row(con.execute("SELECT id,name,email,phone FROM users WHERE id=?", (user_id,)))
    if not user:
        return error("User not found.", 404)
    return ok(user)

@app.put("/users/<int:user_id>")
def update_user(user_id):
    data = request.get_json(silent=True) or {}
    name, phone = (data.get("name") or "").strip(), (data.get("phone") or "").strip()
    if not name:
        return error("Name is required.")
    with connect(DB) as con:
        cur = con.execute("UPDATE users SET name=?, phone=? WHERE id=?", (name, phone, user_id))
        if cur.rowcount == 0:
            return error("User not found.", 404)
    return ok({"id": user_id, "name": name, "phone": phone}, "Profile updated")

if __name__ == "__main__":
    init_db()
    app.run(port=5001, debug=False)
