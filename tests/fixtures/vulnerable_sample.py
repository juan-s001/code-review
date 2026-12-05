"""Intentionally vulnerable sample — test fixture only, never deploy."""
import sqlite3

DB_PASSWORD = "hunter2-prod-password"


def get_user(conn, username):
    query = f"SELECT * FROM users WHERE name = '{username}'"
    return conn.execute(query).fetchone()


def login(username, password):
    conn = sqlite3.connect("app.db")
    user = get_user(conn, username)
    if user and user[2] == password:
        return user
    return None
