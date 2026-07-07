import sqlite3
import threading
from datetime import datetime
import config

lock = threading.Lock()


def get_connection():
    return sqlite3.connect(config.DATABASE_PATH)


def init_db():
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                balance REAL DEFAULT 0,
                total_earned REAL DEFAULT 0,
                ads_watched INTEGER DEFAULT 0,
                joined_at TEXT DEFAULT (datetime('now')),
                cwallet_username TEXT
            );
            CREATE TABLE IF NOT EXISTS withdrawals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                currency TEXT,
                wallet TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
            CREATE TABLE IF NOT EXISTS ad_watch_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                ip TEXT,
                earned REAL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );
        """)
        conn.commit()
        conn.close()


def get_user(user_id):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            return {
                "user_id": row[0],
                "username": row[1],
                "first_name": row[2],
                "balance": row[3],
                "total_earned": row[4],
                "ads_watched": row[5],
                "joined_at": row[6],
                "cwallet_username": row[7],
            }
        return None


def create_user(user_id, username, first_name):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
            (user_id, username, first_name),
        )
        conn.commit()
        conn.close()


def add_earning(user_id, amount):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET balance = balance + ?, total_earned = total_earned + ?, ads_watched = ads_watched + 1 WHERE user_id = ?",
            (amount, amount, user_id),
        )
        conn.commit()
        conn.close()


def deduct_balance(user_id, amount):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
        conn.close()


def set_cwallet_username(user_id, wallet):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE users SET cwallet_username = ? WHERE user_id = ?", (wallet, user_id))
        conn.commit()
        conn.close()


def add_withdrawal(user_id, amount, currency, wallet):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO withdrawals (user_id, amount, currency, wallet) VALUES (?, ?, ?, ?)",
            (user_id, amount, currency, wallet),
        )
        conn.commit()
        conn.close()


def get_ads_watched_today(user_id):
    today = datetime.now().strftime("%Y-%m-%d")
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM ad_watch_log WHERE user_id = ? AND date(created_at) = ?",
            (user_id, today),
        )
        count = cur.fetchone()[0]
        conn.close()
        return count


def log_ad_watch(user_id, ip, earned):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO ad_watch_log (user_id, ip, earned) VALUES (?, ?, ?)",
            (user_id, ip, earned),
        )
        conn.commit()
        conn.close()


def get_stats():
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_earned = cur.execute("SELECT COALESCE(SUM(total_earned), 0) FROM users").fetchone()[0]
        total_ads = cur.execute("SELECT COALESCE(SUM(ads_watched), 0) FROM users").fetchone()[0]
        pending_withdrawals = cur.execute(
            "SELECT COUNT(*) FROM withdrawals WHERE status = 'pending'"
        ).fetchone()[0]
        conn.close()
        return {
            "users": users,
            "total_earned": total_earned,
            "total_ads": total_ads,
            "pending_withdrawals": pending_withdrawals,
        }


def get_pending_withdrawals():
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM withdrawals WHERE status = 'pending' ORDER BY created_at ASC"
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "id": r[0],
                "user_id": r[1],
                "amount": r[2],
                "currency": r[3],
                "wallet": r[4],
                "status": r[5],
                "created_at": r[6],
            }
            for r in rows
        ]


def confirm_withdrawal(user_id):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE withdrawals SET status = 'paid' WHERE user_id = ? AND status = 'pending'",
            (user_id,),
        )
        conn.commit()
        conn.close()


def get_latest_withdrawal_id(user_id):
    with lock:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM withdrawals WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (user_id,),
        )
        row = cur.fetchone()
        conn.close()
        return f"#{row[0]}" if row else "#0"
_NCA_HZK_X2828721_0
_AYLWSIUUEIT_9738878_
