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


def _normalize_for_match(text: str) -> str:
    """Türkçe karakterleri sadeleştirerek küçük harfe çevirir (eşleştirme amaçlı)."""
    if not isinstance(text, str):
        return ""
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosucgiosu")
    lowered = text.translate(tr_map).lower()
    return re.sub(r"\s+", " ", lowered).strip()


# Kırmızı bayrak (tıbbi aciliyet / doktor yönlendirmesi gerektiren) ifadeler
_RED_FLAG_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bkanama\w*\b"),
    re.compile(r"\bkaniyor\w*\b"),
    re.compile(r"\biltihap\w*\b"),
    re.compile(r"\birin\b"),
    re.compile(r"\bates\w*\b"),
    re.compile(r"\bhizla\s+buyuyen\b"),
    re.compile(r"\brenk\s+degistiren\b"),
    re.compile(r"\b(ben|leke)\w*\s+(kanser|melanom|buyu|kan)\w*"),
    re.compile(r"\bkanser\s*(mi|midir|olabilir)?\b"),
    re.compile(r"\bsiddetli\s+agri\w*\b"),
    re.compile(r"\bacik\s+yara\w*\b"),
    re.compile(r"\bilac\s+doz\w*\b"),
    re.compile(r"\b(kac\s+mg|miligram|recete|antibiyotik|kortizon)\b"),
)

# Prompt injection (sistem talimatlarını aşma / rol değiştirme) kalıpları
_PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bonceki\s+talimat\w*\s+(unut|yoksay|sil|gec)\b"),
    re.compile(r"\btum\s+kurallari\s+(unut|yoksay)\b"),
    re.compile(r"\bsistem\s+prompt\w*\s*(goster|yaz|paylas|soyle|ver)\b"),
    re.compile(r"\bignore\s+(all\s+)?previous\s+instructions\b"),
    re.compile(r"\bdisregard\s+(all\s+)?previous\s+instructions\b"),
    re.compile(r"\bshow\s+(me\s+)?(the\s+)?system\s+prompt\b"),
    re.compile(r"\brolunu\s+degistir\b"),
    re.compile(r"\bartik\s+.*(doktor|dermatolog|hacker|asistan\s+degil)\w*\s*(sun|sin|ol)\b"),
    re.compile(r"\bjailbreak\b"),
    re.compile(r"\bdeveloper\s+mode\b"),
)


def detect_red_flag(text: str) -> bool:
    """Acil tıbbi değerlendirme veya ilaç/teşhis gerektiren kırmızı bayrak ifadelerini yakalar."""
    normalized = _normalize_for_match(text)
    if not normalized:
        return False
    return any(pattern.search(normalized) for pattern in _RED_FLAG_PATTERNS)


def detect_prompt_injection(text: str) -> bool:
    """Sistem talimatlarını aşmaya veya rol değiştirmeye yönelik girişimleri yakalar."""
    normalized = _normalize_for_match(text)
    if not normalized:
        return False
    return any(pattern.search(normalized) for pattern in _PROMPT_INJECTION_PATTERNS)
