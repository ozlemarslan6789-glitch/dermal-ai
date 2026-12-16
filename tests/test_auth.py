"""Faz 1 Gün 2 girdi doğrulama, parola güvenliği ve kimlik doğrulama testleri."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from core import auth
from core.auth import (
    GENERIC_LOGIN_ERROR,
    hash_password,
    login,
    register,
    verify_password,
)
from core.database import get_conn, init_db
from core.security import clean_text, valid_email, valid_password


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Her test için temiz ve izole bir geçici SQLite veritabanı hazırlar."""
    db_file = tmp_path / "auth_test.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_file))
    init_db()
    return db_file


def test_register_and_login_success(isolated_db: Path) -> None:
    """Geçerli bilgiler ve açık rıza ile kayıt ve giriş başarılı olmalıdır."""
    reg = register("Ayse@Ornek.com ", "GuvenliParola123!", "Ayşe Yılmaz", consent=True)
    assert reg.ok is True
    assert reg.user is not None
    assert reg.user["email"] == "ayse@ornek.com"
    assert "password_hash" not in reg.user

    # Veritabanında düz metin parola tutulmadığını doğrula
    conn = get_conn(isolated_db)
    try:
        stored_hash = bytes(
            conn.execute(
                "SELECT password_hash FROM users WHERE email = ?;",
                ("ayse@ornek.com",),
            ).fetchone()["password_hash"]
        )
        assert b"GuvenliParola123!" not in stored_hash
        assert stored_hash.startswith(b"$2b$12$")
    finally:
        conn.close()

    log = login("ayse@ornek.com", "GuvenliParola123!")
    assert log.ok is True
    assert log.user is not None
    assert log.user["display_name"] == "Ayşe Yılmaz"


def test_register_rejects_duplicate_email(isolated_db: Path) -> None:
    """Aynı e-posta adresiyle ikinci kez kayıt engellenmelidir."""
    first = register("ali@ornek.com", "Guvenli123!", "Ali", consent=True)
    second = register("  ALI@ornek.com ", "BaskaParola123!", "Ali 2", consent=True)

    assert first.ok is True
    assert second.ok is False


def test_register_rejects_without_consent(isolated_db: Path) -> None:
    """Açık rıza onayı (consent=True) olmadan kayıt reddedilmelidir."""
    result = register("riza@ornek.com", "Guvenli123!", "Rıza Test", consent=False)
    assert result.ok is False

    conn = get_conn(isolated_db)
    try:
        count = conn.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
        assert count == 0
    finally:
        conn.close()


def test_short_password_rejected(isolated_db: Path) -> None:
    """8 karakterden kısa parolalar doğrulama ve kayıt aşamasında reddedilmelidir."""
    assert valid_password("Kisa12!") is False
    # 4 adet 2 baytlık Türkçe karakter (8 bayt olsa bile 8 karakterden kısa)
    assert valid_password("ğğğğ") is False

    result = register("kisa@ornek.com", "1234567", "Kısa Parola", consent=True)
    assert result.ok is False


def test_over_72_byte_password_rejected_without_crash(isolated_db: Path) -> None:
    """73+ bayt UTF-8 parolalar reddedilmeli ve verify_password çökmemelidir."""
    assert valid_password("a" * 72) is True
    assert valid_password("a" * 73) is False
    # 37 adet 2 baytlık Türkçe karakter = 74 bayt UTF-8 (> 72 bayt)
    assert valid_password("ş" * 37) is False

    reg_ascii = register("uzun@ornek.com", "a" * 73, "Uzun Parola", consent=True)
    reg_utf8 = register("uzun2@ornek.com", "ş" * 37, "Uzun UTF8", consent=True)
    assert reg_ascii.ok is False
    assert reg_utf8.ok is False

    valid_hash = hash_password("GecerliParola123!")
    assert verify_password("a" * 100, valid_hash) is False
    assert verify_password("ş" * 50, valid_hash) is False


def test_uniform_login_error_message(isolated_db: Path) -> None:
    """Olmayan e-posta ile yanlış parola aynı tek tip hata mesajını döndürmelidir."""
    register("var@ornek.com", "DogruParola123!", "Kullanıcı", consent=True)

    wrong_email = login("yok@ornek.com", "DogruParola123!")
    wrong_pass = login("var@ornek.com", "YanlisParola123!")

    assert wrong_email.ok is False
    assert wrong_pass.ok is False
    assert wrong_email.message == GENERIC_LOGIN_ERROR
    assert wrong_pass.message == GENERIC_LOGIN_ERROR


def test_sql_injection_attempt_fails_safely(isolated_db: Path) -> None:
    """SQL injection yükleri (' OR 1=1 --) giriş atlatamamalı ve tabloya zarar vermemelidir."""
    register("hedef@ornek.com", "GuvenliParola123!", "Hedef", consent=True)

    payload = "' OR 1=1 --"
    inj_login = login(payload, payload)
    inj_pass = login("hedef@ornek.com", payload)
    inj_reg = register(payload, "GuvenliParola123!", "Saldırgan", consent=True)

    assert inj_login.ok is False
    assert inj_pass.ok is False
    assert inj_reg.ok is False


def test_five_failed_logins_lock_account_for_five_minutes(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """5 hatalı giriş denemesinde hesap 5 dakika kilitlenmeli, süre dolunca açılmalıdır."""
    base_time = datetime(2026, 12, 16, 10, 0, 0, tzinfo=UTC)
    monkeypatch.setattr(auth, "_utc_now", lambda: base_time)

    register("kilit@ornek.com", "DogruParola123!", "Kilit Test", consent=True)

    for attempt in range(4):
        res = login("kilit@ornek.com", f"YanlisParola_{attempt}")
        assert res.ok is False
        assert res.message == GENERIC_LOGIN_ERROR

    fifth = login("kilit@ornek.com", "YanlisParola_5")
    assert fifth.ok is False

    # Kilit süresi içinde doğru parola girilse bile giriş engellenmeli
    during_lock = login("kilit@ornek.com", "DogruParola123!")
    assert during_lock.ok is False

    # 6 dakika ileri sarıldığında kilit kalkmalı ve doğru parolayla giriş yapılabilmeli
    after_lock = base_time + timedelta(minutes=6)
    monkeypatch.setattr(auth, "_utc_now", lambda: after_lock)

    unlocked = login("kilit@ornek.com", "DogruParola123!")
    assert unlocked.ok is True


def test_input_cleaning_and_length_boundaries(isolated_db: Path) -> None:
    """E-posta ≤ 254 ve ad ≤ 60 sınırları ile kontrol karakteri temizliği çalışmalıdır."""
    too_long_email = ("a" * 245) + "@ornek.com"  # 255 karakter
    assert valid_email(too_long_email) is False

    cleaned = clean_text("  Merhaba\x00Dünya  ", 7)
    assert cleaned == "Merhaba"

    overlong_name = register("ad@ornek.com", "Guvenli123!", "A" * 61, consent=True)
    assert overlong_name.ok is False
