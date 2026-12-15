import sqlite3
from pathlib import Path
from flask import jsonify

ROOT = Path(__file__).resolve().parent

def connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    return con

def rows(cursor):
    return [dict(row) for row in cursor.fetchall()]

def row(cursor):
    item = cursor.fetchone()
    return dict(item) if item else None

def error(message, status=400):
    return jsonify({"success": False, "message": message}), status

def ok(data=None, message="Success", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status
