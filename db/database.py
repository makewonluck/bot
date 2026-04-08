# db/database.py — MySQL, вся работа с данными
import pymysql
import pymysql.cursors
from datetime import datetime, timedelta
from config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB


def get_conn():
    return pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def init_db():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id     BIGINT PRIMARY KEY,
                    username    VARCHAR(255),
                    first_name  VARCHAR(255),
                    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id          INT AUTO_INCREMENT PRIMARY KEY,
                    user_id     BIGINT NOT NULL,
                    plan_key    VARCHAR(10) NOT NULL,
                    vpn_uuid    VARCHAR(255),
                    vpn_key     TEXT,
                    starts_at   DATETIME NOT NULL,
                    expires_at  DATETIME NOT NULL,
                    active      TINYINT(1) DEFAULT 1,
                    INDEX idx_user_active (user_id, active)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS invoices (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    user_id         BIGINT NOT NULL,
                    plan_key        VARCHAR(10) NOT NULL,
                    cryptobot_id    VARCHAR(100) UNIQUE,
                    payment_method  VARCHAR(20) DEFAULT 'cryptobot',
                    amount_ton      DECIMAL(10,4),
                    amount_rub      DECIMAL(10,2),
                    status          ENUM('pending','paid','expired') DEFAULT 'pending',
                    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_user (user_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
    finally:
        conn.close()


def upsert_user(user_id: int, username: str, first_name: str = ""):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO users (user_id, username, first_name)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    username   = VALUES(username),
                    first_name = VALUES(first_name)
            """, (user_id, username, first_name))
    finally:
        conn.close()


def create_invoice(user_id: int, plan_key: str, cryptobot_id: str,
                   amount_ton: float, amount_rub: float = 0,
                   payment_method: str = "cryptobot"):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO invoices
                    (user_id, plan_key, cryptobot_id, payment_method, amount_ton, amount_rub)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, plan_key, cryptobot_id, payment_method, amount_ton, amount_rub))
    finally:
        conn.close()


def get_invoice(cryptobot_id: str):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM invoices WHERE cryptobot_id=%s", (cryptobot_id,))
            return cur.fetchone()
    finally:
        conn.close()


def mark_invoice_paid(cryptobot_id: str):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE invoices SET status='paid' WHERE cryptobot_id=%s",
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
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE subscriptions SET active=0 WHERE user_id=%s AND active=1",
                (user_id,)
            )
            cur.execute("""
                INSERT INTO subscriptions
                    (user_id, plan_key, vpn_uuid, vpn_key, starts_at, expires_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, plan_key, vpn_uuid, vpn_key,
                  starts.strftime("%Y-%m-%d %H:%M:%S"),
                  expires.strftime("%Y-%m-%d %H:%M:%S")))
    finally:
        conn.close()


def get_active_subscription(user_id: int):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM subscriptions
                WHERE user_id=%s AND active=1 AND expires_at > NOW()
                ORDER BY id DESC LIMIT 1
            """, (user_id,))
            return cur.fetchone()
    finally:
        conn.close()
