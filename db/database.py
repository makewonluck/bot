# db/database.py — SQLite (no server needed)
import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "vpnbot.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    try:
        with conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id     INTEGER PRIMARY KEY,
                    username    TEXT,
                    first_name  TEXT,
                    created_at  TEXT DEFAULT (datetime('now')),
                    updated_at  TEXT DEFAULT (datetime('now'))
                );
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id     INTEGER NOT NULL,
                    plan_key    TEXT NOT NULL,
                    vpn_uuid    TEXT,
                    vpn_key     TEXT,
                    starts_at   TEXT NOT NULL,
                    expires_at  TEXT NOT NULL,
                    active      INTEGER DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS invoices (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id         INTEGER NOT NULL,
                    plan_key        TEXT NOT NULL,
                    cryptobot_id    TEXT UNIQUE,
                    payment_method  TEXT DEFAULT 'cryptobot',
                    amount_ton      REAL,
                    amount_rub      REAL,
                    status          TEXT DEFAULT 'pending',
                    created_at      TEXT DEFAULT (datetime('now'))
                );
            """)
    finally:
        conn.close()


def upsert_user(user_id: int, username: str, first_name: str = ""):
    conn = get_conn()
    try:
        with conn:
            conn.execute("""
                INSERT INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username   = excluded.username,
                    first_name = excluded.first_name,
                    updated_at = datetime('now')
            """, (user_id, username, first_name))
    finally:
        conn.close()


def create_invoice(user_id: int, plan_key: str, cryptobot_id: str,
                   amount_ton: float, amount_rub: float = 0,
                   payment_method: str = "cryptobot"):
    conn = get_conn()
    try:
        with conn:
            conn.execute("""
                INSERT INTO invoices
                    (user_id, plan_key, cryptobot_id, payment_method, amount_ton, amount_rub)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, plan_key, cryptobot_id, payment_method, amount_ton, amount_rub))
    finally:
        conn.close()


def get_invoice(cryptobot_id: str):
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM invoices WHERE cryptobot_id=?", (cryptobot_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def mark_invoice_paid(cryptobot_id: str):
    conn = get_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE invoices SET status='paid' WHERE cryptobot_id=?",
                (cryptobot_id,)
            )
    finally:
        conn.close()


def create_subscription(user_id: int, plan_key: str, days: int,
                        vpn_uuid: str, vpn_key: str):
    starts = datetime.now()
    expires = starts + timedelta(days=days)
    conn = get_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE subscriptions SET active=0 WHERE user_id=? AND active=1",
                (user_id,)
            )
            conn.execute("""
                INSERT INTO subscriptions
                    (user_id, plan_key, vpn_uuid, vpn_key, starts_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, plan_key, vpn_uuid, vpn_key,
                  starts.strftime("%Y-%m-%d %H:%M:%S"),
                  expires.strftime("%Y-%m-%d %H:%M:%S")))
    finally:
        conn.close()


def get_active_subscription(user_id: int):
    conn = get_conn()
    try:
        row = conn.execute("""
            SELECT * FROM subscriptions
            WHERE user_id=? AND active=1 AND expires_at > datetime('now')
            ORDER BY id DESC LIMIT 1
        """, (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
