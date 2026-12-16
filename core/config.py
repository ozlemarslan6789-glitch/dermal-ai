"""DERMAL ortam değişkenleri ve uygulama yapılandırması."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Proje kök dizini ve .env yüklemesi
BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


def _env_int(name: str, default: int) -> int:
    """Ortam değişkenini güvenli biçimde tam sayıya çevirir."""
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


# Varsayılan SQLite veritabanı yolu (testlerde DERMAL_DB_PATH ile ezilebilir)
DEFAULT_DB_PATH = BASE_DIR / "data" / "dermal.db"
DB_PATH = Path(os.getenv("DERMAL_DB_PATH", str(DEFAULT_DB_PATH)))

# AI model ve güvenlik/kota limitleri (anahtar asla loglanmaz veya yazdırılmaz)
AI_MODEL = os.getenv("AI_MODEL", "claude-haiku-5-5")
AI_TIMEOUT = _env_int("AI_TIMEOUT", 20)
AI_MAX_TOKENS = _env_int("AI_MAX_TOKENS", 400)
AI_CALLS_PER_MIN = _env_int("AI_CALLS_PER_MIN", 5)
AI_CALLS_PER_DAY = _env_int("AI_CALLS_PER_DAY", 50)


def get_db_path() -> Path:
    """Aktif veritabanı yolunu döndürür; testlerde ortam değişkenine öncelik verir."""
    override_path = os.getenv("DERMAL_DB_PATH")
    if override_path:
        return Path(override_path)
    return DB_PATH


def get_ai_api_key() -> str:
    """AI API anahtarını ihtiyaç anında ortamdan okur; bellekte açık sabit tutmaz."""
    return os.getenv("AI_API_KEY", "").strip()
