"""DERMAL günlük rutin uyumu, cilt hissiyatı takibi ve değer analizi motoru."""

from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from core.database import get_conn
from core.ingredients import get_default_index
from core.security import clean_text

VALID_PERIODS: dict[str, str] = {
    "morning": "morning",
    "sabah": "morning",
    "evening": "evening",
    "akşam": "evening",
    "aksam": "evening",
}

MAX_NOTE_LENGTH = 200


def _validate_user_id(user_id: int) -> int:
    """Kullanıcı kimliğinin pozitif tam sayı olduğunu doğrular."""
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Geçersiz kullanıcı kimliği.")
    return user_id


def _normalize_period(period: str) -> str:
    """Rutin zaman dilimini ('morning' veya 'evening') doğrular ve normalize eder."""
    if not isinstance(period, str):
        raise ValueError("Rutin dönemi metin olmalıdır.")
    normalized = VALID_PERIODS.get(period.strip().lower())
    if normalized is None:
        raise ValueError("Rutin dönemi yalnızca 'morning' veya 'evening' olabilir.")
    return normalized


def _normalize_log_date(log_date: date | str) -> str:
    """Tarihi YYYY-MM-DD biçiminde doğrular."""
    if isinstance(log_date, datetime):
        return log_date.date().isoformat()
    if isinstance(log_date, date):
        return log_date.isoformat()
    if isinstance(log_date, str):
        cleaned = log_date.strip()
        try:
            parsed = date.fromisoformat(cleaned)
        except ValueError as exc:
            raise ValueError("Tarih YYYY-AA-GG formatında olmalıdır.") from exc
        return parsed.isoformat()
    raise ValueError("Geçerli bir tarih verilmelidir.")


def _validate_feel_score(value: int, field_name: str) -> int:
    """Öznel değerlendirme puanını 1–5 aralığında doğrular."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} 1 ile 5 arasında tam sayı olmalıdır.")
    if value < 1 or value > 5:
        raise ValueError(f"{field_name} 1 ile 5 arasında olmalıdır.")
    return value


def log_routine_completion(
    user_id: int,
    log_date: date | str,
    period: str,
    completed: bool | int,
    note: str = "",
    db_path: Path | str | None = None,
) -> int:
    """Günlük sabah/akşam rutin tamamlama kaydını ekler veya günceller."""
    uid = _validate_user_id(user_id)
    iso_date = _normalize_log_date(log_date)
    norm_period = _normalize_period(period)
    completed_flag = 1 if bool(completed) else 0
    safe_note = clean_text(note or "", max_len=MAX_NOTE_LENGTH)

    conn = get_conn(db_path)
    try:
        with conn:
            existing = conn.execute(
                """
                SELECT id
                FROM routine_logs
                WHERE user_id = ? AND log_date = ? AND period = ?
                LIMIT 1;
                """,
                (uid, iso_date, norm_period),
            ).fetchone()

            if existing is not None:
                log_id = int(existing["id"])
                conn.execute(
                    """
                    UPDATE routine_logs
                    SET completed = ?, note = ?
                    WHERE id = ? AND user_id = ?;
                    """,
                    (completed_flag, safe_note, log_id, uid),
                )
                return log_id

            cursor = conn.execute(
                """
                INSERT INTO routine_logs (user_id, log_date, period, completed, note)
                VALUES (?, ?, ?, ?, ?);
                """,
                (uid, iso_date, norm_period, completed_flag, safe_note),
            )
            return int(cursor.lastrowid)
    finally:
        conn.close()


def log_skin_checkin(
    user_id: int,
    skin_score: int,
    hydration_feel: int,
    sensitivity_feel: int,
    note: str = "",
    db_path: Path | str | None = None,
) -> int:
    """Kullanıcının 1–5 arası cilt hissiyatı kontrol kaydını veritabanına ekler."""
    uid = _validate_user_id(user_id)
    valid_skin = _validate_feel_score(skin_score, "Cilt skoru")
    valid_hydration = _validate_feel_score(hydration_feel, "Nem hissi")
    valid_sensitivity = _validate_feel_score(sensitivity_feel, "Hassasiyet hissi")
    safe_note = clean_text(note or "", max_len=MAX_NOTE_LENGTH)

    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO progress_notes (
                    user_id, skin_score, hydration_feel, sensitivity_feel, note
                )
                VALUES (?, ?, ?, ?, ?);
                """,
                (uid, valid_skin, valid_hydration, valid_sensitivity, safe_note),
            )
            return int(cursor.lastrowid)
    finally:
        conn.close()


def _calculate_streak(completed_dates: set[date], reference_date: date | None = None) -> int:
    """Tamamlanmış gün kümesinden kesintisiz seri (streak) gün sayısını hesaplar."""
    if not completed_dates:
        return 0

    today = reference_date or date.today()
    # Bugün tamamlandıysa bugünden, henüz tamamlanmadıysa dünden geriye say
    if today in completed_dates:
        cursor_day = today
    elif (today - timedelta(days=1)) in completed_dates:
        cursor_day = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while cursor_day in completed_dates:
        streak += 1
        cursor_day -= timedelta(days=1)
    return streak


def _summarize_analyzed_ingredients(
    summaries: list[str],
) -> dict[str, Any]:
    """Analiz özetlerindeki bileşenleri indeksle eşleştirip kategori ve sıklık çıkarır."""
    if not summaries:
        return {
            "top_beneficial": [],
            "top_risky": [],
            "category_counts": {},
        }

    index = get_default_index()
    beneficial_counter: Counter[str] = Counter()
    risky_counter: Counter[str] = Counter()
    category_counter: Counter[str] = Counter()

    for summary in summaries:
        if not summary:
            continue
        # "INCI (5 bileşen): Water, Glycerin, ..." biçimindeki özeti ayıkla
        raw_part = summary.split(":", 1)[1] if ":" in summary else summary
        terms = [t.strip() for t in raw_part.split(",") if t.strip()]
        for term in terms:
            cleaned_term = term.rstrip(".")
            matched = index.get(cleaned_term.lower())
            if matched is None:
                continue
            name = str(matched.get("name", cleaned_term))
            risk = str(matched.get("risk_level", "")).lower()
            category = str(matched.get("category", "Diğer"))
            category_counter[category] += 1

            if risk in ("low", "düşük", "safe", "güvenli") or risk == "":
                beneficial_counter[name] += 1
            elif risk in ("high", "yüksek", "moderate", "orta", "dikkat"):
                risky_counter[name] += 1

    return {
        "top_beneficial": [
            {"name": name, "count": count}
            for name, count in beneficial_counter.most_common(5)
        ],
        "top_risky": [
            {"name": name, "count": count}
            for name, count in risky_counter.most_common(5)
        ],
        "category_counts": dict(category_counter.most_common(8)),
    }


def _compute_feel_trend(checkins: list[dict[str, Any]]) -> str:
    """Zaman içindeki nem ve hassasiyet değişimine göre kısa bilgilendirici özet üretir."""
    if not checkins:
        return "Henüz cilt hissiyatı kaydı bulunmuyor."
    if len(checkins) == 1:
        return "İlk kayıt alındı; eğilim için birkaç gün daha kayıt ekle."

    first = checkins[0]
    last = checkins[-1]
    hyd_diff = int(last["hydration_feel"]) - int(first["hydration_feel"])
    sens_diff = int(last["sensitivity_feel"]) - int(first["sensitivity_feel"])

    parts: list[str] = []
    if hyd_diff > 0:
        parts.append("nem hissinde artış")
    elif hyd_diff < 0:
        parts.append("nem hissinde azalış")
    else:
        parts.append("nem hissi dengeli")

    if sens_diff < 0:
        parts.append("hassasiyette azalma eğilimi")
    elif sens_diff > 0:
        parts.append("hassasiyette artış eğilimi")
    else:
        parts.append("hassasiyet seviyesi sabit")

    return "Son kayıtlarda " + " ve ".join(parts) + " gözleniyor."


def get_value_analytics(
    user_id: int,
    days: int = 30,
    reference_date: date | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Kullanıcının rutin istikrarı, içerik kalitesi ve cilt hissiyatı analizini döndürür."""
    uid = _validate_user_id(user_id)
    safe_days = max(1, min(int(days), 365))
    today = reference_date or date.today()
    start_date_iso = (today - timedelta(days=safe_days - 1)).isoformat()

    conn = get_conn(db_path)
    try:
        log_rows = conn.execute(
            """
            SELECT log_date, period, completed, note
            FROM routine_logs
            WHERE user_id = ? AND log_date >= ?
            ORDER BY log_date ASC, id ASC
            LIMIT 200;
            """,
            (uid, start_date_iso),
        ).fetchall()

        all_completed_rows = conn.execute(
            """
            SELECT DISTINCT log_date
            FROM routine_logs
            WHERE user_id = ? AND completed = 1
            ORDER BY log_date DESC
            LIMIT 365;
            """,
            (uid,),
        ).fetchall()

        analysis_rows = conn.execute(
            """
            SELECT id, kind, input_summary, score, created_at
            FROM analyses
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT 100;
            """,
            (uid,),
        ).fetchall()

        checkin_rows = conn.execute(
            """
            SELECT id, skin_score, hydration_feel, sensitivity_feel, note, created_at
            FROM progress_notes
            WHERE user_id = ?
            ORDER BY created_at ASC, id ASC
            LIMIT 100;
            """,
            (uid,),
        ).fetchall()
    finally:
        conn.close()

    # 1. Rutin istikrarı ve seri hesaplama
    total_logs = len(log_rows)
    completed_logs = sum(1 for row in log_rows if int(row["completed"]) == 1)
    adherence_rate = round((completed_logs / total_logs) * 100, 1) if total_logs > 0 else 0.0

    completed_dates: set[date] = set()
    for row in all_completed_rows:
        try:
            completed_dates.add(date.fromisoformat(str(row["log_date"])))
        except ValueError:
            continue
    streak_days = _calculate_streak(completed_dates, reference_date=today)

    routine_history = [
        {
            "log_date": str(row["log_date"]),
            "period": str(row["period"]),
            "completed": bool(row["completed"]),
            "note": str(row["note"] or ""),
        }
        for row in log_rows
    ]

    # 2. İçerik kalite ortalaması ve bileşen dağılımı
    total_analyses = len(analysis_rows)
    inci_scores = [
        int(row["score"])
        for row in analysis_rows
        if str(row["kind"]) == "inci" and row["score"] is not None
    ]
    average_score = round(sum(inci_scores) / len(inci_scores), 1) if inci_scores else None
    inci_summaries = [
        str(row["input_summary"])
        for row in analysis_rows
        if str(row["kind"]) == "inci"
    ]
    ingredient_summary = _summarize_analyzed_ingredients(inci_summaries)

    # 3. Cilt hissiyatı eğilimi
    checkins = [
        {
            "id": int(row["id"]),
            "skin_score": int(row["skin_score"] or 0),
            "hydration_feel": int(row["hydration_feel"] or 0),
            "sensitivity_feel": int(row["sensitivity_feel"] or 0),
            "note": str(row["note"] or ""),
            "created_at": str(row["created_at"]),
        }
        for row in checkin_rows
    ]

    if checkins:
        hydration_avg = round(sum(c["hydration_feel"] for c in checkins) / len(checkins), 1)
        sensitivity_avg = round(sum(c["sensitivity_feel"] for c in checkins) / len(checkins), 1)
        skin_score_avg = round(sum(c["skin_score"] for c in checkins) / len(checkins), 1)
    else:
        hydration_avg = None
        sensitivity_avg = None
        skin_score_avg = None

    return {
        "adherence_rate": adherence_rate,
        "completed_logs": completed_logs,
        "total_logs": total_logs,
        "streak_days": streak_days,
        "routine_history": routine_history,
        "total_analyses": total_analyses,
        "inci_count": len(inci_scores),
        "average_score": average_score,
        "inci_scores": list(reversed(inci_scores)),
        "top_beneficial": ingredient_summary["top_beneficial"],
        "top_risky": ingredient_summary["top_risky"],
        "category_counts": ingredient_summary["category_counts"],
        "checkins": checkins,
        "hydration_avg": hydration_avg,
        "sensitivity_avg": sensitivity_avg,
        "skin_score_avg": skin_score_avg,
        "feel_trend_summary": _compute_feel_trend(checkins),
    }
