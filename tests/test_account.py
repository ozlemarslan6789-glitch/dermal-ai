"""DERMAL Faz 9 Gün 1: Hesap yönetimi, KVKK dışa aktarma, kalıcı silme ve plan limit testleri."""

from pathlib import Path

from core.account import (
    change_password,
    delete_user_account,
    export_user_data,
    get_ai_usage_summary,
    get_plan_limits,
    get_user_summary,
    update_display_name,
    update_user_plan,
)
from core.auth import hash_password, verify_password
from core.database import get_conn, init_db


def _create_user(
    db_path: Path,
    email: str = "ayse@example.com",
    password: str = "GucluParola123",
    display_name: str = "Ayşe Yılmaz",
    plan: str = "free",
) -> int:
    """Testler için izole veritabanında örnek kullanıcı oluşturur."""
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO users (email, password_hash, display_name, plan, consent_at)
                VALUES (?, ?, ?, ?, '2026-12-01T10:00:00+00:00');
                """,
                (email, hash_password(password), display_name, plan),
            )
            return int(cursor.lastrowid)
    finally:
        conn.close()


def _seed_all_child_tables(db_path: Path, user_id: int) -> None:
    """Kullanıcıya ait tüm alt tablolara 1'er test kaydı ekler."""
    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                "INSERT INTO profiles (user_id, age_range, sensitivity) VALUES (?, '25-34', 'orta');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO quiz_results (user_id, answers, skin_type, scores) VALUES (?, '{}', 'karma', '{}');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO analyses (user_id, kind, input_summary, score, result) VALUES (?, 'inci', 'aqua', 80, '{}');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO routines (user_id, period, steps) VALUES (?, 'sabah', '[]');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO routine_logs (user_id, log_date, period, completed) VALUES (?, '2026-12-19', 'sabah', 1);",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO progress_notes (user_id, skin_score, note) VALUES (?, 8, 'İyi gidiyor');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO chat_messages (user_id, role, content) VALUES (?, 'user', 'Merhaba');",
                (user_id,),
            )
            conn.execute(
                "INSERT INTO ai_usage (user_id, endpoint) VALUES (?, 'chat');",
                (user_id,),
            )
    finally:
        conn.close()


def test_update_display_name_valid_and_invalid(tmp_path: Path) -> None:
    """Görünen ad güncellenebilmeli, boş veya 60 karakterden uzun ad reddedilmelidir."""
    db_path = tmp_path / "account.db"
    user_id = _create_user(db_path)

    res_ok = update_display_name(user_id, "  Zeynep Kaya  ", db_path=db_path)
    assert res_ok.ok is True
    summary = get_user_summary(user_id, db_path=db_path)
    assert summary is not None
    assert summary["display_name"] == "Zeynep Kaya"

    res_empty = update_display_name(user_id, "   ", db_path=db_path)
    assert res_empty.ok is False

    res_long = update_display_name(user_id, "A" * 61, db_path=db_path)
    assert res_long.ok is False


def test_change_password_success_and_validation(tmp_path: Path) -> None:
    """Mevcut parola doğruysa yeni parola hashlenerek kaydedilmeli, aksi halde reddedilmelidir."""
    db_path = tmp_path / "account.db"
    user_id = _create_user(db_path, password="EskiParola123")

    res_wrong = change_password(user_id, "YanlisParola", "YeniParola456", db_path=db_path)
    assert res_wrong.ok is False

    res_short = change_password(user_id, "EskiParola123", "kisa", db_path=db_path)
    assert res_short.ok is False

    res_ok = change_password(user_id, "EskiParola123", "YeniParola456", db_path=db_path)
    assert res_ok.ok is True

    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?;", (user_id,)).fetchone()
        assert row is not None
        assert verify_password("YeniParola456", row["password_hash"]) is True
        assert verify_password("EskiParola123", row["password_hash"]) is False
    finally:
        conn.close()


def test_export_user_data_isolated_and_excludes_secrets(tmp_path: Path) -> None:
    """Veri dışa aktarmada yalnızca ilgili kullanıcının verisi dönmeli ve parola hash'i olmamalıdır."""
    db_path = tmp_path / "account.db"
    u1 = _create_user(db_path, email="u1@example.com", display_name="Kullanıcı 1")
    u2 = _create_user(db_path, email="u2@example.com", display_name="Kullanıcı 2")
    _seed_all_child_tables(db_path, u1)
    _seed_all_child_tables(db_path, u2)

    exported = export_user_data(u1, db_path=db_path)
    assert exported["user"]["id"] == u1
    assert exported["user"]["email"] == "u1@example.com"
    assert "password_hash" not in exported["user"]
    assert exported["profile"] is not None
    assert len(exported["quiz_results"]) == 1
    assert len(exported["analyses"]) == 1
    assert len(exported["routines"]) == 1
    assert len(exported["routine_logs"]) == 1
    assert len(exported["progress_notes"]) == 1
    assert len(exported["chat_messages"]) == 1


def test_delete_user_account_rejects_wrong_password(tmp_path: Path) -> None:
    """Yanlış parola girildiğinde hesap ve alt tablolar silinmemelidir."""
    db_path = tmp_path / "account.db"
    user_id = _create_user(db_path, password="DogruParola123")
    _seed_all_child_tables(db_path, user_id)

    res = delete_user_account(user_id, "YanlisParola123", db_path=db_path)
    assert res.ok is False
    assert get_user_summary(user_id, db_path=db_path) is not None


def test_delete_user_account_cascades_all_child_tables(tmp_path: Path) -> None:
    """Doğru parolayla hesap silindiğinde tüm alt tablolarda 0 kayıt kalmalıdır."""
    db_path = tmp_path / "account.db"
    user_id = _create_user(db_path, password="DogruParola123")
    other_id = _create_user(db_path, email="other@example.com", password="OtherPassword123")
    _seed_all_child_tables(db_path, user_id)
    _seed_all_child_tables(db_path, other_id)

    res = delete_user_account(user_id, "DogruParola123", db_path=db_path)
    assert res.ok is True
    assert get_user_summary(user_id, db_path=db_path) is None

    child_tables = (
        "profiles",
        "quiz_results",
        "analyses",
        "routines",
        "routine_logs",
        "progress_notes",
        "chat_messages",
        "ai_usage",
    )
    conn = get_conn(db_path)
    try:
        for table in child_tables:
            cnt_deleted = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM {table} WHERE user_id = ?;",
                (user_id,),
            ).fetchone()["cnt"]
            cnt_other = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM {table} WHERE user_id = ?;",
                (other_id,),
            ).fetchone()["cnt"]
            assert cnt_deleted == 0, f"{table} tablosunda silinen kullanıcıya ait kayıt kaldı"
            assert cnt_other == 1, f"{table} tablosunda diğer kullanıcının kaydı etkilenmemeli"
    finally:
        conn.close()


def test_plan_limits_and_usage_summary(tmp_path: Path) -> None:
    """Free ve Premium plan limitleri ile kullanım sayacı doğru çalışmalıdır."""
    free_limits = get_plan_limits("free")
    premium_limits = get_plan_limits("premium")

    assert free_limits["daily_chat_limit"] == 3
    assert free_limits["weekly_photo_limit"] == 1
    assert free_limits["unlimited_quiz"] is True
    assert free_limits["unlimited_inci"] is True

    assert premium_limits["daily_chat_limit"] == 50
    assert premium_limits["weekly_photo_limit"] is None
    assert premium_limits["priority_response"] is True

    db_path = tmp_path / "account.db"
    user_id = _create_user(db_path, plan="free")
    _seed_all_child_tables(db_path, user_id)

    usage_free = get_ai_usage_summary(user_id, db_path=db_path)
    assert usage_free["plan"] == "free"
    assert usage_free["chat_used_today"] == 1
    assert usage_free["chat_limit"] == 3
    assert usage_free["photo_used_week"] == 0
    assert usage_free["photo_limit"] == 1

    res_upgrade = update_user_plan(user_id, "premium", db_path=db_path)
    assert res_upgrade.ok is True
    usage_prem = get_ai_usage_summary(user_id, db_path=db_path)
    assert usage_prem["plan"] == "premium"
    assert usage_prem["chat_limit"] == 50
    assert usage_prem["photo_limit"] is None
