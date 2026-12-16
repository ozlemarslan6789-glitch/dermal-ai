"""DERMAL SQLite veritabanı bağlantısı ve 9 tabloluk şema kurulumu."""

import sqlite3
from pathlib import Path

from core.config import get_db_path

# 9 tabloluk veritabanı şeması ve kullanıcı indeksleri (parametresiz sabit DDL)
SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        password_hash BLOB NOT NULL,
        display_name TEXT NOT NULL,
        plan TEXT NOT NULL DEFAULT 'free',
        consent_at TEXT NOT NULL,
        failed_logins INTEGER NOT NULL DEFAULT 0,
        locked_until TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER PRIMARY KEY,
        age_range TEXT,
        sensitivity TEXT,
        allergies TEXT NOT NULL DEFAULT '[]',
        concerns TEXT NOT NULL DEFAULT '[]',
        budget TEXT,
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        answers TEXT NOT NULL,
        skin_type TEXT NOT NULL,
        scores TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        kind TEXT NOT NULL,
        input_summary TEXT NOT NULL,
        score INTEGER,
        result TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS routines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        period TEXT NOT NULL,
        steps TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS routine_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        log_date TEXT NOT NULL,
        period TEXT NOT NULL,
        completed INTEGER NOT NULL DEFAULT 0,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS progress_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        skin_score INTEGER,
        hydration_feel INTEGER,
        sensitivity_feel INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ai_usage (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        endpoint TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """,
    "CREATE INDEX IF NOT EXISTS ix_quiz_user ON quiz_results(user_id, created_at);",
    "CREATE INDEX IF NOT EXISTS ix_analyses_user ON analyses(user_id, created_at);",
    "CREATE INDEX IF NOT EXISTS ix_routines_user ON routines(user_id, created_at);",
    "CREATE INDEX IF NOT EXISTS ix_logs_user ON routine_logs(user_id, log_date);",
    "CREATE INDEX IF NOT EXISTS ix_progress_user ON progress_notes(user_id, created_at);",
    "CREATE INDEX IF NOT EXISTS ix_chat_user ON chat_messages(user_id, created_at);",
    "CREATE INDEX IF NOT EXISTS ix_usage_user ON ai_usage(user_id, created_at);",
)


def get_conn(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Güvenlik ve performans PRAGMA ayarları aktif kısa ömürlü SQLite bağlantısı açar."""
    target_path = Path(db_path) if db_path is not None else get_db_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_path, timeout=3.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 3000;")
    return conn


def init_db(db_path: Path | str | None = None) -> None:
    """Veritabanı tablolarını ve indekslerini oluşturur."""
    conn = get_conn(db_path)
    try:
        with conn:
            for statement in SCHEMA_STATEMENTS:
                conn.execute(statement)
    finally:
        conn.close()
