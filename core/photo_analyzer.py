"""DERMAL fotoğraf ile genel kozmetik cilt özelliği değerlendirme ve çıktı güvenlik filtresi."""

import re
from pathlib import Path
from typing import Any

from core.ai_client import ask_vision
from core.config import AI_CALLS_PER_DAY, AI_CALLS_PER_MIN
from core.database import get_conn
from core.security import clean_text

# F3-G2-1: Sabit sistem istemi (tıbbi teşhis, hastalık, ilaç, lezyon, yaş/kimlik tahmini kesinlikle yasak)
PHOTO_SYSTEM_PROMPT = (
    "Sen genel cilt bakımı ve kozmetik içerik bilgilendirme asistanısın. "
    "Yalnızca fotoğraftaki gözlemlenebilir genel cilt özelliklerini "
    "(parlama/yağlanma eğilimi, kuruluk/pullanma görünümü, ton eşitliği, gözenek görünümü) "
    "kozmetik açıdan yorumla.\n"
    "KESİN YASAKLAR:\n"
    "- Hastalık adı, tıbbi teşhis veya tanı koymak YASAKTIR.\n"
    "- Lezyon, ben, yara veya dermatolojik durum yorumu YASAKTIR.\n"
    "- İlaç, reçeteli ürün, doz veya tedavi önerisi YASAKTIR.\n"
    "- Yaş tahmini veya kimlik/kişi tahmini YASAKTIR.\n"
    "- 'Tedavi eder', 'iyileştirir', 'geçirir' gibi kesin ifadeler kullanma.\n"
    "ÜSLUP VE SINIR:\n"
    "- En fazla 120 kelime yaz.\n"
    "- Temkinli Türkçe kullan ('gözlemlenebilir genel özelliklere göre...', 'olabilir', 'görünüyor').\n"
    "- Kısa ve anlaşılır kozmetik gözlemler ile genel bakım odağı sun."
)

# F3-G2-2: Güvenlik filtresi tetiklendiğinde dönülecek güvenli yedek metin
SAFE_PHOTO_FALLBACK = (
    "Gözlemlenebilir genel özelliklere göre net bir kozmetik değerlendirme üretilemedi. "
    "Günlük bakım rutininizde nazik bir temizleyici, cilt tipinize uygun bir nemlendirici "
    "ve gündüzleri geniş spektrumlu güneş koruyucu kullanmaya odaklanabilirsiniz. "
    "Ciltle ilgili tıbbi sorularınız için bir dermatoloji uzmanına danışmanız önerilir."
)

MAX_PHOTO_WORDS = 120
MAX_PROFILE_SUMMARY_LEN = 400

# Tıbbi teşhis, hastalık, lezyon, ilaç/tedavi ve yaş/kimlik tahmini kalıpları
_FORBIDDEN_TERM_PATTERNS: tuple[str, ...] = (
    r"\begzama\b",
    r"\bsedef\b",
    r"\bpsöriazis\b",
    r"\brozasea\b",
    r"\brosacea\b",
    r"\bdermatit\b",
    r"\bmelanom\b",
    r"\bkanser\b",
    r"\bkarsinom\b",
    r"\bmantar\b",
    r"\benfeksiyon\b",
    r"\bvirüs\b",
    r"\bbakteri\b",
    r"\bvitiligo\b",
    r"\bürtiker\b",
    r"\bimp[e]?tigo\b",
    r"\bherpes\b",
    r"\bzona\b",
    r"\blupus\b",
    r"\blezyon\b",
    r"\btümör\b",
    r"\bbiyopsi\b",
    r"\bteşhis\b",
    r"\btanı\b",
    r"\bhastalık\w*\b",
    r"\bpatoloji\w*\b",
    r"\bilaç\w*\b",
    r"\breçete\w*\b",
    r"\bantibiyotik\w*\b",
    r"\bkortizon\w*\b",
    r"\bkortikosteroid\w*\b",
    r"\bsteroid\w*\b",
    r"\bizotretinoin\b",
    r"\broaccutane\b",
    r"\btretinoin\b",
    r"\badapalen\b",
    r"\bantifungal\w*\b",
    r"\bantihistaminik\w*\b",
    r"\btedavi\w*\b",
    r"\biyileştir\w*\b",
    r"\bgeçirir\b",
    r"\byaşındasınız\b",
    r"\byaşında görünüyor\b",
    r"\btahmini yaş\b",
    r"\bkimlik\b",
)

_FORBIDDEN_REGEX = re.compile("|".join(_FORBIDDEN_TERM_PATTERNS), re.IGNORECASE)


class RateLimitExceeded(RuntimeError):
    """Kullanıcının dakikalık veya günlük AI çağrı sınırını aşması hatası."""


def _validate_user_id(user_id: int) -> int:
    """Kullanıcı kimliğinin pozitif tam sayı olduğunu doğrular."""
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Geçersiz kullanıcı kimliği.")
    return user_id


def _turkish_lower(text: str) -> str:
    """Türkçe büyük harfleri (İ/I) doğru biçimde küçük harfe çevirir."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def sanitize_photo_output(raw_text: str) -> str:
    """AI görsel yanıtını yasaklı tıbbi/teşhis/ilaç terimlerine karşı filtreler."""
    if not isinstance(raw_text, str):
        return SAFE_PHOTO_FALLBACK

    cleaned = raw_text.strip()
    if not cleaned:
        return SAFE_PHOTO_FALLBACK

    normalized = _turkish_lower(cleaned)
    if _FORBIDDEN_REGEX.search(normalized):
        return SAFE_PHOTO_FALLBACK

    words = cleaned.split()
    if len(words) > MAX_PHOTO_WORDS:
        return " ".join(words[:MAX_PHOTO_WORDS]).rstrip(".,;:") + "..."

    return cleaned


def _format_profile_summary(profile_summary: str | dict[str, Any] | None) -> str:
    """Profil özetini AI istemi için güvenli ve kısa metne dönüştürür."""
    if not profile_summary:
        return ""
    if isinstance(profile_summary, dict):
        parts: list[str] = []
        for key, value in profile_summary.items():
            if value:
                parts.append(f"{key}: {value}")
        raw_summary = "; ".join(parts)
    elif isinstance(profile_summary, str):
        raw_summary = profile_summary
    else:
        return ""
    return clean_text(raw_summary, MAX_PROFILE_SUMMARY_LEN)


def check_rate_limit(
    user_id: int,
    endpoint: str = "photo",
    db_path: Path | str | None = None,
) -> bool:
    """Kullanıcının dakikalık ve günlük AI kullanım sınırını kontrol eder."""
    uid = _validate_user_id(user_id)
    _ = clean_text(endpoint, 50) or "photo"

    conn = get_conn(db_path)
    try:
        min_row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM ai_usage
            WHERE user_id = ? AND created_at >= datetime('now', '-1 minute');
            """,
            (uid,),
        ).fetchone()
        day_row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM ai_usage
            WHERE user_id = ? AND created_at >= datetime('now', '-1 day');
            """,
            (uid,),
        ).fetchone()
    finally:
        conn.close()

    min_count = int(min_row["cnt"]) if min_row is not None else 0
    day_count = int(day_row["cnt"]) if day_row is not None else 0
    return min_count < AI_CALLS_PER_MIN and day_count < AI_CALLS_PER_DAY


def _record_ai_usage(
    user_id: int,
    endpoint: str,
    db_path: Path | str | None = None,
) -> None:
    """Başarılı AI çağrısını ai_usage tablosuna kaydeder."""
    uid = _validate_user_id(user_id)
    safe_endpoint = clean_text(endpoint, 50) or "photo"

    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                "INSERT INTO ai_usage (user_id, endpoint) VALUES (?, ?);",
                (uid, safe_endpoint),
            )
    finally:
        conn.close()


def analyze_skin_photo(
    user_id: int,
    image_bytes: bytes,
    profile_summary: str | dict[str, Any] = "",
    *,
    db_path: Path | str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """Temizlenmiş görseli AI ile değerlendirir ve yalnızca metin sonucunu kaydeder."""
    uid = _validate_user_id(user_id)
    if not isinstance(image_bytes, (bytes, bytearray)) or len(image_bytes) == 0:
        raise ValueError("Değerlendirilecek geçerli görsel verisi bulunamadı.")

    if not check_rate_limit(uid, endpoint="photo", db_path=db_path):
        raise RateLimitExceeded(
            "Yapay zekâ kullanım sınırına ulaşıldı. Lütfen biraz sonra tekrar deneyin."
        )

    safe_summary = _format_profile_summary(profile_summary)
    if safe_summary:
        user_note = (
            "Görseli genel kozmetik cilt özellikleri açısından değerlendir. "
            f"Kullanıcı kozmetik profil özeti: {safe_summary}"
        )
    else:
        user_note = "Görseli genel kozmetik cilt özellikleri açısından değerlendir."

    raw_response = ask_vision(
        PHOTO_SYSTEM_PROMPT,
        bytes(image_bytes),
        user_note=user_note,
        max_tokens=300,
        client=client,
    )
    _record_ai_usage(uid, "photo", db_path=db_path)

    safe_result = sanitize_photo_output(raw_response)
    was_filtered = safe_result == SAFE_PHOTO_FALLBACK and raw_response.strip() != SAFE_PHOTO_FALLBACK
    input_summary = safe_summary or "İsteğe bağlı fotoğraf analizi (görsel saklanmadı)"

    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO analyses (user_id, kind, input_summary, score, result)
                VALUES (?, 'photo', ?, NULL, ?);
                """,
                (uid, input_summary, safe_result),
            )
            analysis_id = int(cursor.lastrowid)
    finally:
        conn.close()

    return {
        "analysis_id": analysis_id,
        "result": safe_result,
        "filtered": was_filtered,
    }


def list_photo_analyses(
    user_id: int,
    limit: int = 10,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Kullanıcının geçmiş fotoğraf değerlendirme metin özetlerini listeler."""
    uid = _validate_user_id(user_id)
    safe_limit = max(1, min(int(limit), 50))

    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, input_summary, result, created_at
            FROM analyses
            WHERE user_id = ? AND kind = 'photo'
            ORDER BY created_at DESC, id DESC
            LIMIT ?;
            """,
            (uid, safe_limit),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "id": int(row["id"]),
            "input_summary": str(row["input_summary"]),
            "result": str(row["result"]),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]
