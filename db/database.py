"""
db/database.py — Advanced Technologies and Applications Clearance Registry database helpers
"""

import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "ata.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_conn()
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Personnel ──────────────────────────────────────────────────────────────

def get_personnel(discord_id: str) -> sqlite3.Row | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM personnel WHERE discord_id = ?", (str(discord_id),)
    ).fetchone()
    conn.close()
    return row


def enroll_personnel(discord_id: str, username: str, actor_id: str) -> sqlite3.Row:
    """Register a new user at echelon 1.0.0."""
    ts = now_iso()
    conn = get_conn()
    conn.execute(
        """INSERT INTO personnel (discord_id, username, echelon, granted_by, granted_at, updated_at, status)
           VALUES (?, ?, '1.0.0', ?, ?, ?, 'ACTIVE')""",
        (str(discord_id), username, str(actor_id), ts, ts),
    )
    conn.execute(
        """INSERT INTO audit_log (action, target_id, actor_id, old_echelon, new_echelon, timestamp)
           VALUES ('ENROLL', ?, ?, NULL, '1.0.0', ?)""",
        (str(discord_id), str(actor_id), ts),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM personnel WHERE discord_id = ?", (str(discord_id),)).fetchone()
    conn.close()
    return row


def set_echelon(discord_id: str, new_echelon: str, actor_id: str, reason: str = None) -> sqlite3.Row:
    """Update a user's echelon and log the action."""
    ts = now_iso()
    conn = get_conn()
    old = conn.execute("SELECT echelon FROM personnel WHERE discord_id = ?", (str(discord_id),)).fetchone()
    old_echelon = old["echelon"] if old else None
    conn.execute(
        "UPDATE personnel SET echelon = ?, granted_by = ?, updated_at = ?, status = 'ACTIVE' WHERE discord_id = ?",
        (new_echelon, str(actor_id), ts, str(discord_id)),
    )
    conn.execute(
        """INSERT INTO audit_log (action, target_id, actor_id, old_echelon, new_echelon, timestamp, reason)
           VALUES ('GRANT', ?, ?, ?, ?, ?, ?)""",
        (str(discord_id), str(actor_id), old_echelon, new_echelon, ts, reason),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM personnel WHERE discord_id = ?", (str(discord_id),)).fetchone()
    conn.close()
    return row


def set_status(discord_id: str, status: str, actor_id: str, reason: str = None):
    """SUSPEND or REINSTATE a user."""
    ts = now_iso()
    action = "SUSPEND" if status == "SUSPENDED" else "REINSTATE"
    conn = get_conn()
    conn.execute(
        "UPDATE personnel SET status = ?, updated_at = ? WHERE discord_id = ?",
        (status, ts, str(discord_id)),
    )
    conn.execute(
        "INSERT INTO audit_log (action, target_id, actor_id, timestamp, reason) VALUES (?, ?, ?, ?, ?)",
        (action, str(discord_id), str(actor_id), ts, reason),
    )
    conn.commit()
    conn.close()


def revoke_clearance(discord_id: str, actor_id: str, reason: str = None):
    """Revoke all clearances — set to REVOKED status."""
    ts = now_iso()
    conn = get_conn()
    old = conn.execute("SELECT echelon FROM personnel WHERE discord_id = ?", (str(discord_id),)).fetchone()
    old_echelon = old["echelon"] if old else None
    conn.execute(
        "UPDATE personnel SET status = 'REVOKED', updated_at = ? WHERE discord_id = ?",
        (ts, str(discord_id)),
    )
    conn.execute(
        """INSERT INTO audit_log (action, target_id, actor_id, old_echelon, new_echelon, timestamp, reason)
           VALUES ('REVOKE', ?, ?, ?, NULL, ?, ?)""",
        (str(discord_id), str(actor_id), old_echelon, ts, reason),
    )
    conn.commit()
    conn.close()


def list_personnel(limit: int = 20, offset: int = 0) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM personnel ORDER BY echelon DESC, username ASC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return rows


def get_alert_status(alert_type: str = None):
    conn = get_conn()
    if alert_type:
        row = conn.execute("SELECT * FROM alert_status WHERE type=?", (alert_type,)).fetchone()
        conn.close(); return row
    rows = conn.execute("SELECT * FROM alert_status ORDER BY type").fetchall()
    conn.close(); return rows

def set_alert(alert_type: str, level: int, message: str, issued_by: str):
    ts = now_iso(); conn = get_conn()
    conn.execute("""INSERT INTO alert_status (type, level, message, issued_by, issued_at)
        VALUES (?,?,?,?,?) ON CONFLICT(type) DO UPDATE SET
        level=excluded.level, message=excluded.message,
        issued_by=excluded.issued_by, issued_at=excluded.issued_at""",
        (alert_type, level, message, issued_by, ts))
    conn.execute("INSERT INTO alert_log (type,level,message,issued_by,timestamp) VALUES (?,?,?,?,?)",
        (alert_type, level, message, issued_by, ts))
    conn.commit(); conn.close()

def get_alert_channels():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM alert_channels").fetchall()
    conn.close(); return rows

def add_alert_channel(channel_id: str, guild_id: str, min_level: int = 1, alert_types: str = "OPCON,BIOSEC"):
    conn = get_conn()
    conn.execute("""INSERT INTO alert_channels (channel_id, guild_id, min_level, alert_types)
        VALUES (?,?,?,?) ON CONFLICT(channel_id) DO UPDATE SET
        min_level=excluded.min_level, alert_types=excluded.alert_types""",
        (str(channel_id), str(guild_id), min_level, alert_types))
    conn.commit(); conn.close()

def remove_alert_channel(channel_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM alert_channels WHERE channel_id=?", (str(channel_id),))
    conn.commit(); conn.close()

def get_alert_log(limit: int = 15):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM alert_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close(); return rows


def get_audit_log(target_id: str = None, limit: int = 10) -> list:
    conn = get_conn()
    if target_id:
        rows = conn.execute(
            "SELECT * FROM audit_log WHERE target_id = ? ORDER BY id DESC LIMIT ?",
            (str(target_id), limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    conn.close()
    return rows
