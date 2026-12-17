"""DERMAL cilt profili doğrulama, kaydetme ve cilt tipi test sonucu saklama işlemleri."""

import json
from pathlib import Path
from typing import Any

from core.database import get_conn
from core.security import clean_text
from core.skin_quiz import SKIN_TYPE_INFO

# F2-G2-1: Sunucu tarafı beyaz listeler (değişmez modül sabitleri)
AGE_RANGES: tuple[str, ...] = ("18-24", "25-34", "35-44", "45-54", "55+")
SENSITIVITY_LEVELS: tuple[str, ...] = ("düşük", "orta", "yüksek")
COMMON_ALLERGIES: tuple[str, ...] = (
    "parfüm",
    "alkol denat.",
    "mentol",
    "esansiyel yağlar",
    "sülfat",
)
CONCERNS: tuple[str, ...] = (
    "nem desteği",
    "ton eşitsizliği",
    "akne eğilimi",
    "ince çizgi",
    "gözenek görünümü",
)
BUDGETS: tuple[str, ...] = ("düşük", "orta", "yüksek")
VALID_SKIN_TYPES: tuple[str, ...] = ("kuru", "yagli", "karma", "normal")

MAX_CUSTOM_ALLERGY_LEN = 60


def _validate_user_id(user_id: int) -> int:
    """Kullanıcı kimliğinin pozitif tam sayı olduğunu doğrular."""
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Geçersiz kullanıcı kimliği.")
    return user_id


def _validate_choice(
    value: Any,
    allowed: tuple[str, ...],
    field_name: str,
) -> str | None:
    """Tekli seçim alanını beyaz listeye göre doğrular; boşsa None döner."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Geçersiz {field_name} değeri.")
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned not in allowed:
        raise ValueError(f"İzin verilmeyen {field_name} seçimi: {cleaned}")
    return cleaned


def _validate_multi_choice(
    values: Any,
    allowed: tuple[str, ...],
    field_name: str,
) -> list[str]:
    """Çoklu seçim alanını beyaz listeye göre doğrular ve tekilleştirir."""
    if values is None:
        return []
    if not isinstance(values, (list, tuple, set)):
        raise ValueError(f"{field_name} liste formatında olmalıdır.")

    validated: list[str] = []
    for item in values:
        if not isinstance(item, str) or item not in allowed:
            raise ValueError(f"İzin verilmeyen {field_name} seçimi.")
        if item not in validated:
            validated.append(item)
    return validated


def _parse_json_list(raw_value: str | None) -> list[str]:
    """Veritabanındaki JSON liste metnini güvenli biçimde string listesine çevirir."""
    if not raw_value:
        return []
    try:
        parsed = json.loads(raw_value)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def save_profile(
    user_id: int,
    data: dict[str, Any],
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Kullanıcının cilt profilini beyaz liste doğrulamasıyla kaydeder veya günceller."""
    uid = _validate_user_id(user_id)
    if not isinstance(data, dict):
        raise ValueError("Profil verisi sözlük formatında olmalıdır.")

    age_range = _validate_choice(data.get("age_range"), AGE_RANGES, "yaş aralığı")
    sensitivity = _validate_choice(
        data.get("sensitivity"),
        SENSITIVITY_LEVELS,
        "hassasiyet",
    )
    budget = _validate_choice(data.get("budget"), BUDGETS, "bütçe")
    allergies = _validate_multi_choice(
        data.get("allergies"),
        COMMON_ALLERGIES,
        "alerji",
    )
    concerns = _validate_multi_choice(
        data.get("concerns"),
        CONCERNS,
        "cilt hedefi",
    )

    raw_custom = data.get("custom_allergy", "")
    custom_allergy = clean_text(raw_custom, MAX_CUSTOM_ALLERGY_LEN) if raw_custom else ""

    stored_allergies = list(allergies)
    if custom_allergy and custom_allergy not in stored_allergies:
        stored_allergies.append(custom_allergy)

    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO profiles (
                    user_id, age_range, sensitivity, allergies, concerns, budget, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    age_range = excluded.age_range,
                    sensitivity = excluded.sensitivity,
                    allergies = excluded.allergies,
                    concerns = excluded.concerns,
                    budget = excluded.budget,
                    updated_at = CURRENT_TIMESTAMP;
                """,
                (
                    uid,
                    age_range,
                    sensitivity,
                    json.dumps(stored_allergies, ensure_ascii=False),
                    json.dumps(concerns, ensure_ascii=False),
                    budget,
                ),
            )
    finally:
        conn.close()

    profile = get_profile(uid, db_path=db_path)
    if profile is None:
        raise RuntimeError("Profil kaydedildikten sonra okunamadı.")
    return profile


def get_profile(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Kullanıcının kayıtlı cilt profilini döndürür; yoksa None döner."""
    uid = _validate_user_id(user_id)

    conn = get_conn(db_path)
    try:
        row = conn.execute(
            """
            SELECT user_id, age_range, sensitivity, allergies, concerns, budget, updated_at
            FROM profiles
            WHERE user_id = ?;
            """,
            (uid,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    all_allergies = _parse_json_list(row["allergies"])
    common_allergies = [item for item in all_allergies if item in COMMON_ALLERGIES]
    custom_allergy = next(
        (item for item in all_allergies if item not in COMMON_ALLERGIES),
        "",
    )

    return {
        "user_id": row["user_id"],
        "age_range": row["age_range"],
        "sensitivity": row["sensitivity"],
        "allergies": common_allergies,
        "custom_allergy": custom_allergy,
        "all_allergies": all_allergies,
        "concerns": _parse_json_list(row["concerns"]),
        "budget": row["budget"],
        "updated_at": row["updated_at"],
    }


def save_quiz_result(
    user_id: int,
    answers: dict[str, int],
    result: dict[str, Any],
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Kullanıcının 10 soruluk cilt tipi test yanıtlarını ve sonucunu kaydeder."""
    uid = _validate_user_id(user_id)
    if not isinstance(answers, dict) or not isinstance(result, dict):
        raise ValueError("Yanıtlar ve sonuç sözlük formatında olmalıdır.")

    skin_type = result.get("skin_type")
    if not isinstance(skin_type, str) or skin_type not in VALID_SKIN_TYPES:
        raise ValueError("Geçersiz cilt tipi sonucu.")

    scores = result.get("scores")
    if not isinstance(scores, dict):
        raise ValueError("Puanlar sözlük formatında olmalıdır.")

    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO quiz_results (user_id, answers, skin_type, scores)
                VALUES (?, ?, ?, ?);
                """,
                (
                    uid,
                    json.dumps(answers, ensure_ascii=False),
                    skin_type,
                    json.dumps(scores, ensure_ascii=False),
                ),
            )
    finally:
        conn.close()

    saved = get_latest_quiz(uid, db_path=db_path)
    if saved is None:
        raise RuntimeError("Test sonucu kaydedildikten sonra okunamadı.")
    return saved


def get_latest_quiz(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Kullanıcının en son kaydettiği cilt tipi test sonucunu döndürür."""
    uid = _validate_user_id(user_id)

    conn = get_conn(db_path)
    try:
        row = conn.execute(
            """
            SELECT id, user_id, answers, skin_type, scores, created_at
            FROM quiz_results
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1;
            """,
            (uid,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    skin_type = row["skin_type"]
    answers = json.loads(row["answers"])
    scores = json.loads(row["scores"])
    sensitive = int(scores.get("hassas", 0)) >= 8

    info = SKIN_TYPE_INFO.get(skin_type, SKIN_TYPE_INFO["normal"])
    label = f"{info['label']} (Hassasiyet Eğilimli)" if sensitive else info["label"]

    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "answers": answers,
        "skin_type": skin_type,
        "sensitive": sensitive,
        "label": label,
        "scores": scores,
        "description": info["description"],
        "tips": list(info["tips"]),
        "sensitivity_info": SKIN_TYPE_INFO["hassas"] if sensitive else None,
        "created_at": row["created_at"],
    }
