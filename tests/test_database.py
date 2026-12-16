"""Faz 1 Gün 1 veritabanı şeması ve bağlantı ayarları testleri."""

from pathlib import Path

import pytest

from core.database import get_conn, init_db

EXPECTED_TABLES = {
    "users",
    "profiles",
    "quiz_results",
    "analyses",
    "routines",
    "routine_logs",
    "progress_notes",
    "chat_messages",
    "ai_usage",
}

EXPECTED_INDEXES = {
    "ix_quiz_user",
    "ix_analyses_user",
    "ix_routines_user",
    "ix_logs_user",
    "ix_progress_user",
    "ix_chat_user",
    "ix_usage_user",
}


def test_init_db_creates_nine_tables_and_seven_indexes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """init_db 9 tabloyu, 7 indeksi ve foreign_keys=1 ayarını kurmalıdır."""
    test_db = tmp_path / "test_dermal.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(test_db))

    init_db()

    conn = get_conn()
    try:
        fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk_status == 1

        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        assert journal_mode.lower() == "wal"

        table_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%';"
        ).fetchall()
        tables = {row["name"] for row in table_rows}
        assert tables == EXPECTED_TABLES

        index_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND name LIKE 'ix_%';"
        ).fetchall()
        indexes = {row["name"] for row in index_rows}
        assert indexes == EXPECTED_INDEXES
    finally:
        conn.close()


def test_foreign_key_cascade_deletes_user_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kullanıcı silindiğinde ilişkili profil kaydı da CASCADE ile silinmelidir."""
    test_db = tmp_path / "cascade_dermal.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(test_db))
    init_db()

    conn = get_conn()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash, display_name, consent_at) "
                "VALUES (?, ?, ?, ?);",
                (
                    "ornek@dermal.local",
                    b"fake_hash",
                    "Test Kullanici",
                    "2026-12-16T10:00:00Z",
                ),
            )
            user_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO profiles (user_id, sensitivity) VALUES (?, ?);",
                (user_id, "medium"),
            )

        with conn:
            conn.execute("DELETE FROM users WHERE id = ?;", (user_id,))

        remaining = conn.execute(
            "SELECT COUNT(*) FROM profiles WHERE user_id = ?;",
            (user_id,),
        ).fetchone()[0]
        assert remaining == 0
    finally:
        conn.close()
