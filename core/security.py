"""DERMAL girdi doğrulama ve metin temizleme yardımcıları."""

import re

# Güvenlik kuralı (01-guvenlik.md) girdi sınırları
MAX_EMAIL_LEN = 254
MAX_NAME_LEN = 60
MIN_PASSWORD_CHARS = 8
MAX_PASSWORD_BYTES = 72
MAX_INCI_LEN = 3000
MAX_CHAT_LEN = 500

# Geri izleme (ReDoS) riski taşımayan sade e-posta deseni
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def valid_email(email: str) -> bool:
    """E-posta biçimini ve en fazla 254 karakter sınırını doğrular."""
    if not isinstance(email, str):
        return False
    cleaned = email.strip()
    if not cleaned or len(cleaned) > MAX_EMAIL_LEN or ".." in cleaned:
        return False
    return bool(EMAIL_PATTERN.fullmatch(cleaned))


def valid_password(password: str) -> bool:
    """Parolanın en az 8 karakter ve UTF-8 olarak en fazla 72 bayt olduğunu doğrular."""
    if not isinstance(password, str):
        return False
    if len(password) < MIN_PASSWORD_CHARS:
        return False
    byte_length = len(password.encode("utf-8"))
    return MIN_PASSWORD_CHARS <= byte_length <= MAX_PASSWORD_BYTES


def clean_text(s: str, max_len: int) -> str:
    """Kontrol karakterlerini temizler, kenar boşluklarını kırpar ve uzunluğu sınırlar."""
    if not isinstance(s, str) or max_len <= 0:
        return ""
    filtered = "".join(ch for ch in s if ch.isprintable() or ch in ("\n", "\t"))
    return filtered.strip()[:max_len]
