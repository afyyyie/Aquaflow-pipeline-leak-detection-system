import os
import sqlite3
from datetime import datetime

DB_PATH = os.environ.get("SQLITE_DB_PATH", "aquaflow_records.db")


def get_db_connection():
    """Return a SQLite connection (compatible with PostgreSQL schema patterns)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initialize normalized relational tables for mechanics and leak audit logs."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mechanics (
            mechanic_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            specialization TEXT NOT NULL,
            phone TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leak_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            leak_id TEXT NOT NULL,
            pipe_id TEXT NOT NULL,
            pipe_name TEXT NOT NULL,
            assigned_mechanic_id TEXT,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            created_at TEXT NOT NULL,
            resolved_at TEXT,
            FOREIGN KEY (assigned_mechanic_id) REFERENCES mechanics(mechanic_id)
        )
    """)

    # Seed default mechanics if table is empty
    default_mechanics = [
        ("M001", "John Smith", "Pipe Leaks", "+1-555-0101"),
        ("M002", "Jane Doe", "Valve Maintenance", "+1-555-0102"),
        ("M003", "Robert Johnson", "Sensor Calibration", "+1-555-0103"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO mechanics (mechanic_id, name, specialization, phone) VALUES (?, ?, ?, ?)",
        default_mechanics,
    )

    conn.commit()
    conn.close()


def log_leak_event(leak_id, pipe_id, pipe_name, mechanic_id=None):
    """Insert a new leak audit record into the relational database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO leak_logs (leak_id, pipe_id, pipe_name, assigned_mechanic_id, status, created_at)
        VALUES (?, ?, ?, ?, 'ACTIVE', ?)
        """,
        (leak_id, pipe_id, pipe_name, mechanic_id, datetime.utcnow().isoformat()),
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def resolve_leak_event(leak_id):
    """Mark an active leak record as RESOLVED in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE leak_logs
        SET status = 'RESOLVED', resolved_at = ?
        WHERE leak_id = ? AND status = 'ACTIVE'
        """,
        (datetime.utcnow().isoformat(), leak_id),
    )
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    return updated


def fetch_recent_leak_logs(limit=20):
    """Query recent leak records joined with mechanic details."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT l.id, l.leak_id, l.pipe_id, l.pipe_name, l.status,
               l.created_at, l.resolved_at, m.name AS mechanic_name
        FROM leak_logs l
        LEFT JOIN mechanics m ON l.assigned_mechanic_id = m.mechanic_id
        ORDER BY l.id DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows
