"""DERMAL parola hashleme, kayıt, giriş ve hesap kilitleme işlemleri."""

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt

from core.database import get_conn
from core.security import (
    MAX_NAME_LEN,
    MAX_PASSWORD_BYTES,
    clean_text,
    valid_email,
    valid_password,
)

BCRYPT_ROUNDS = 12
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 5
GENERIC_LOGIN_ERROR = "E-posta veya parola hatalı."
LOCKED_ACCOUNT_ERROR = (
    "Çok fazla başarısız giriş denemesi yapıldı. "
    "Lütfen 5 dakika sonra tekrar deneyin."
)

# Kullanıcı bulunamadığında zamanlama saldırısını önlemek için kullanılan sahte hash
_DUMMY: bytes = bcrypt.hashpw(
    b"dermal_dummy_timing_guard_value",
    bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
)


@dataclass(frozen=True)
class AuthResult:
    """Kayıt ve giriş işlemlerinin standart dönüş yapısı."""

    ok: bool
    message: str
    user: dict[str, Any] | None = None


def _utc_now() -> datetime:
    """Testlerde zaman simülasyonunu kolaylaştıran UTC zaman yardımcısı."""
    return datetime.now(UTC)


def hash_password(password: str) -> bytes:
    """Geçerli parolayı bcrypt (rounds=12) ile güvenli biçimde hashler."""
    if not valid_password(password):
        msg = "Parola en az 8 karakter ve en fazla 72 bayt (UTF-8) olmalıdır."
        raise ValueError(msg)
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    )


def verify_password(password: str, password_hash: bytes | memoryview) -> bool:
    """Parolayı bcrypt hash ile doğrular; 72 bayt üstünde çökmez, False döner."""
    if not isinstance(password, str) or not password:
        return False
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded, bytes(password_hash))
    except ValueError:
        return False


def register(
    email: str,
    password: str,
    name: str,
    consent: bool,
) -> AuthResult:
    """Açık rıza ve girdi kurallarını doğrulayarak yeni kullanıcı kaydı oluşturur."""
    if consent is not True:
        return AuthResult(
            ok=False,
            message="Kayıt olabilmek için açık rıza ve bilgilendirme onayı zorunludur.",
        )

    normalized_email = email.strip().lower() if isinstance(email, str) else ""
    if not valid_email(normalized_email):
        return AuthResult(
            ok=False,
            message="Lütfen geçerli bir e-posta adresi girin (en fazla 254 karakter).",
        )

    if not isinstance(name, str) or len(name.strip()) > MAX_NAME_LEN:
        return AuthResult(
            ok=False,
            message="Lütfen geçerli bir ad girin (1–60 karakter).",
        )
    cleaned_name = clean_text(name, MAX_NAME_LEN)
    if not cleaned_name:
        return AuthResult(
            ok=False,
            message="Lütfen geçerli bir ad girin (1–60 karakter).",
        )

    if not valid_password(password):
        return AuthResult(
            ok=False,
            message="Parola en az 8 karakter ve en fazla 72 bayt (UTF-8) olmalıdır.",
        )

    pw_hash = hash_password(password)
    consent_iso = _utc_now().isoformat()

    conn = get_conn()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash, display_name, plan, consent_at) "
                "VALUES (?, ?, ?, 'free', ?);",
                (normalized_email, pw_hash, cleaned_name, consent_iso),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return AuthResult(
            ok=False,
            message="Bu e-posta adresiyle kayıtlı bir hesap zaten bulunuyor.",
        )
    except sqlite3.Error:
        return AuthResult(
            ok=False,
            message="Kayıt işlemi sırasında bir sorun oluştu. Lütfen tekrar deneyin.",
        )
    finally:
        conn.close()

    return AuthResult(
        ok=True,
        message="Kayıt başarıyla tamamlandı. Şimdi giriş yapabilirsiniz.",
        user={
            "id": user_id,
            "email": normalized_email,
            "display_name": cleaned_name,
            "plan": "free",
        },
    )


def login(email: str, password: str) -> AuthResult:
    """Kullanıcı girişini tek tip hata mesajı ve 5 deneme kilidi ile doğrular."""
    normalized_email = email.strip().lower() if isinstance(email, str) else ""
    safe_password = password if isinstance(password, str) else ""

    if not normalized_email or not safe_password:
        verify_password(safe_password, _DUMMY)
        return AuthResult(ok=False, message=GENERIC_LOGIN_ERROR)

    now = _utc_now()
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT id, email, password_hash, display_name, plan, "
            "failed_logins, locked_until FROM users WHERE email = ? LIMIT 1;",
            (normalized_email,),
        ).fetchone()

        if row is None:
            # Zamanlama saldırısına karşı sahte hash kontrolü
            verify_password(safe_password, _DUMMY)
            return AuthResult(ok=False, message=GENERIC_LOGIN_ERROR)

        locked_until_raw = row["locked_until"]
        if locked_until_raw:
            locked_until_dt = datetime.fromisoformat(locked_until_raw)
            if locked_until_dt > now:
                return AuthResult(ok=False, message=LOCKED_ACCOUNT_ERROR)

        if not verify_password(safe_password, row["password_hash"]):
            previous_failures = (
                0
                if row["failed_logins"] >= MAX_FAILED_LOGINS
                else int(row["failed_logins"])
            )
            new_failures = previous_failures + 1
            new_lock = (
                (now + timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
                if new_failures >= MAX_FAILED_LOGINS
                else None
            )
            with conn:
                conn.execute(
                    "UPDATE users SET failed_logins = ?, locked_until = ? "
                    "WHERE id = ?;",
                    (new_failures, new_lock, row["id"]),
                )
            if new_lock is not None:
                return AuthResult(ok=False, message=LOCKED_ACCOUNT_ERROR)
            return AuthResult(ok=False, message=GENERIC_LOGIN_ERROR)

        if row["failed_logins"] > 0 or locked_until_raw is not None:
            with conn:
                conn.execute(
                    "UPDATE users SET failed_logins = 0, locked_until = NULL "
                    "WHERE id = ?;",
                    (row["id"],),
                )

        return AuthResult(
            ok=True,
            message="Giriş başarılı.",
            user={
                "id": row["id"],
                "email": row["email"],
                "display_name": row["display_name"],
                "plan": row["plan"],
            },
        )
    except sqlite3.Error:
        return AuthResult(
            ok=False,
            message="Giriş işlemi sırasında bir sorun oluştu. Lütfen tekrar deneyin.",
        )
    finally:
        conn.close()
