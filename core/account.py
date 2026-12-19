"""DERMAL hesap yönetimi, KVKK veri dışa aktarma, kalıcı silme ve üyelik planı kotaları."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from core.auth import hash_password, verify_password
from core.database import get_conn
from core.security import MAX_NAME_LEN, clean_text, valid_password

VALID_PLANS = ("free", "premium")

PLAN_LIMITS: dict[str, dict[str, Any]] = {
    "free": {
        "plan": "free",
        "label": "Ücretsiz Başlangıç",
        "daily_chat_limit": 3,
        "weekly_photo_limit": 1,
        "unlimited_quiz": True,
        "unlimited_inci": True,
        "advanced_export": False,
        "priority_response": False,
        "routine_tier": "Temel sabah/akşam rutini",
    },
    "premium": {
        "plan": "premium",
        "label": "DERMAL Premium",
        "daily_chat_limit": 50,
        "weekly_photo_limit": None,  # Sınırsız
        "unlimited_quiz": True,
        "unlimited_inci": True,
        "advanced_export": True,
        "priority_response": True,
        "routine_tier": "Gelişmiş haftalık rutin ve değer analizi dışa aktarımı",
    },
}


@dataclass(frozen=True)
class AccountResult:
    """Hesap yönetimi işlemlerinin standart dönüş yapısı."""

    ok: bool
    message: str
    data: dict[str, Any] | None = None


def _validate_user_id(user_id: int) -> int:
    """Kullanıcı kimliğinin pozitif tam sayı olduğunu doğrular."""
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Geçersiz kullanıcı kimliği.")
    return user_id


def _parse_json_safe(raw: str | None, fallback: Any) -> Any:
    """JSON metnini güvenli biçimde çözümler; bozuksa yedek değeri döner."""
    if not raw or not isinstance(raw, str):
        return fallback
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return fallback


def get_plan_limits(plan: str | None) -> dict[str, Any]:
    """Verilen üyelik planına ('free' veya 'premium') ait kota ve özellik sınırlarını döner."""
    normalized = str(plan or "free").strip().lower()
    if normalized not in PLAN_LIMITS:
        normalized = "free"
    return dict(PLAN_LIMITS[normalized])


def get_user_summary(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Kullanıcının güvenli hesap özetini (parola hash'i hariç) getirir."""
    uid = _validate_user_id(user_id)
    conn = get_conn(db_path)
    try:
        row = conn.execute(
            """
            SELECT id, email, display_name, plan, consent_at, created_at
            FROM users
            WHERE id = ?
            LIMIT 1;
            """,
            (uid,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    return {
        "id": row["id"],
        "email": row["email"],
        "display_name": row["display_name"],
        "plan": row["plan"],
        "consent_at": row["consent_at"],
        "created_at": row["created_at"],
    }


def update_display_name(
    user_id: int,
    new_name: str,
    db_path: Path | str | None = None,
) -> AccountResult:
    """Kullanıcının görünen adını temizleyerek (<= 60 karakter) günceller."""
    uid = _validate_user_id(user_id)
    if not isinstance(new_name, str) or not new_name.strip():
        return AccountResult(ok=False, message="Görünen ad boş bırakılamaz.")

    if len(new_name.strip()) > MAX_NAME_LEN:
        return AccountResult(
            ok=False,
            message=f"Görünen ad en fazla {MAX_NAME_LEN} karakter olabilir.",
        )

    cleaned = clean_text(new_name, MAX_NAME_LEN)
    if not cleaned:
        return AccountResult(ok=False, message="Lütfen geçerli bir görünen ad girin.")

    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                "UPDATE users SET display_name = ? WHERE id = ?;",
                (cleaned, uid),
            )
            if cursor.rowcount == 0:
                return AccountResult(ok=False, message="Kullanıcı hesabı bulunamadı.")
    except sqlite3.Error:
        return AccountResult(
            ok=False,
            message="Görünen ad güncellenirken bir sorun oluştu. Lütfen tekrar deneyin.",
        )
    finally:
        conn.close()

    return AccountResult(
        ok=True,
        message="Görünen adınız güncellendi.",
        data={"display_name": cleaned},
    )


def change_password(
    user_id: int,
    current_password: str,
    new_password: str,
    db_path: Path | str | None = None,
) -> AccountResult:
    """Mevcut parolayı doğruladıktan sonra yeni parolayı bcrypt ile günceller."""
    uid = _validate_user_id(user_id)
    if not isinstance(current_password, str) or not current_password:
        return AccountResult(ok=False, message="Mevcut parolanızı girmelisiniz.")

    if not valid_password(new_password):
        return AccountResult(
            ok=False,
            message="Yeni parola en az 8 karakter ve en fazla 72 bayt (UTF-8) olmalıdır.",
        )

    conn = get_conn(db_path)
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ? LIMIT 1;",
            (uid,),
        ).fetchone()
        if row is None:
            return AccountResult(ok=False, message="Kullanıcı hesabı bulunamadı.")

        if not verify_password(current_password, row["password_hash"]):
            return AccountResult(ok=False, message="Mevcut parola hatalı.")

        new_hash = hash_password(new_password)
        with conn:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?;",
                (new_hash, uid),
            )
    except sqlite3.Error:
        return AccountResult(
            ok=False,
            message="Parola güncellenirken bir sorun oluştu. Lütfen tekrar deneyin.",
        )
    finally:
        conn.close()

    return AccountResult(ok=True, message="Parolanız başarıyla güncellendi.")


def export_user_data(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Kullanıcıya ait tüm profil, test, analiz, rutin ve sohbet verilerini dışa aktarır."""
    uid = _validate_user_id(user_id)
    conn = get_conn(db_path)
    try:
        user_row = conn.execute(
            """
            SELECT id, email, display_name, plan, consent_at, created_at
            FROM users
            WHERE id = ?
            LIMIT 1;
            """,
            (uid,),
        ).fetchone()
        if user_row is None:
            raise ValueError("Kullanıcı hesabı bulunamadı.")

        profile_row = conn.execute(
            """
            SELECT age_range, sensitivity, allergies, concerns, budget, updated_at
            FROM profiles
            WHERE user_id = ?
            LIMIT 1;
            """,
            (uid,),
        ).fetchone()

        quiz_rows = conn.execute(
            """
            SELECT id, answers, skin_type, scores, created_at
            FROM quiz_results
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()

        analysis_rows = conn.execute(
            """
            SELECT id, kind, input_summary, score, result, created_at
            FROM analyses
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()

        routine_rows = conn.execute(
            """
            SELECT id, period, steps, created_at
            FROM routines
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()

        log_rows = conn.execute(
            """
            SELECT id, log_date, period, completed, note, created_at
            FROM routine_logs
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()

        progress_rows = conn.execute(
            """
            SELECT id, skin_score, hydration_feel, sensitivity_feel, note, created_at
            FROM progress_notes
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()

        chat_rows = conn.execute(
            """
            SELECT id, role, content, created_at
            FROM chat_messages
            WHERE user_id = ?
            ORDER BY id ASC;
            """,
            (uid,),
        ).fetchall()
    finally:
        conn.close()

    profile_data: dict[str, Any] | None = None
    if profile_row is not None:
        profile_data = {
            "age_range": profile_row["age_range"],
            "sensitivity": profile_row["sensitivity"],
            "allergies": _parse_json_safe(profile_row["allergies"], []),
            "concerns": _parse_json_safe(profile_row["concerns"], []),
            "budget": profile_row["budget"],
            "updated_at": profile_row["updated_at"],
        }

    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "user": {
            "id": user_row["id"],
            "email": user_row["email"],
            "display_name": user_row["display_name"],
            "plan": user_row["plan"],
            "consent_at": user_row["consent_at"],
            "created_at": user_row["created_at"],
        },
        "profile": profile_data,
        "quiz_results": [
            {
                "id": r["id"],
                "skin_type": r["skin_type"],
                "answers": _parse_json_safe(r["answers"], {}),
                "scores": _parse_json_safe(r["scores"], {}),
                "created_at": r["created_at"],
            }
            for r in quiz_rows
        ],
        "analyses": [
            {
                "id": r["id"],
                "kind": r["kind"],
                "input_summary": r["input_summary"],
                "score": r["score"],
                "result": _parse_json_safe(r["result"], r["result"]),
                "created_at": r["created_at"],
            }
            for r in analysis_rows
        ],
        "routines": [
            {
                "id": r["id"],
                "period": r["period"],
                "steps": _parse_json_safe(r["steps"], []),
                "created_at": r["created_at"],
            }
            for r in routine_rows
        ],
        "routine_logs": [
            {
                "id": r["id"],
                "log_date": r["log_date"],
                "period": r["period"],
                "completed": bool(r["completed"]),
                "note": r["note"],
                "created_at": r["created_at"],
            }
            for r in log_rows
        ],
        "progress_notes": [
            {
                "id": r["id"],
                "skin_score": r["skin_score"],
                "hydration_feel": r["hydration_feel"],
                "sensitivity_feel": r["sensitivity_feel"],
                "note": r["note"],
                "created_at": r["created_at"],
            }
            for r in progress_rows
        ],
        "chat_messages": [
            {
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "created_at": r["created_at"],
            }
            for r in chat_rows
        ],
    }


def delete_user_account(
    user_id: int,
    password: str,
    db_path: Path | str | None = None,
) -> AccountResult:
    """Parolayı doğruladıktan sonra kullanıcıyı ve bağlı tüm kayıtları (CASCADE) kalıcı olarak siler."""
    uid = _validate_user_id(user_id)
    if not isinstance(password, str) or not password:
        return AccountResult(ok=False, message="Hesabı silmek için parolanızı girmelisiniz.")

    conn = get_conn(db_path)
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ? LIMIT 1;",
            (uid,),
        ).fetchone()
        if row is None:
            return AccountResult(ok=False, message="Kullanıcı hesabı bulunamadı.")

        if not verify_password(password, row["password_hash"]):
            return AccountResult(ok=False, message="Parola hatalı. Hesap silinmedi.")

        with conn:
            conn.execute("DELETE FROM users WHERE id = ?;", (uid,))
    except sqlite3.Error:
        return AccountResult(
            ok=False,
            message="Hesap silinirken bir sorun oluştu. Lütfen tekrar deneyin.",
        )
    finally:
        conn.close()

    return AccountResult(ok=True, message="Hesabınız ve tüm verileriniz kalıcı olarak silindi.")


def update_user_plan(
    user_id: int,
    new_plan: str,
    db_path: Path | str | None = None,
) -> AccountResult:
    """Demo/simülasyon amaçlı kullanıcının üyelik planını ('free' ↔ 'premium') değiştirir."""
    uid = _validate_user_id(user_id)
    normalized = str(new_plan or "").strip().lower()
    if normalized not in VALID_PLANS:
        return AccountResult(ok=False, message="Geçersiz üyelik planı.")

    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                "UPDATE users SET plan = ? WHERE id = ?;",
                (normalized, uid),
            )
            if cursor.rowcount == 0:
                return AccountResult(ok=False, message="Kullanıcı hesabı bulunamadı.")
    except sqlite3.Error:
        return AccountResult(
            ok=False,
            message="Üyelik planı güncellenirken bir sorun oluştu.",
        )
    finally:
        conn.close()

    limits = get_plan_limits(normalized)
    return AccountResult(
        ok=True,
        message=f"Üyelik planınız {limits['label']} olarak güncellendi.",
        data={"plan": normalized, "limits": limits},
    )


def get_ai_usage_summary(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """İndeksli ai_usage tablosundan kullanıcının güncel sohbet ve fotoğraf kullanımını döner."""
    uid = _validate_user_id(user_id)
    conn = get_conn(db_path)
    try:
        user_row = conn.execute(
            "SELECT plan FROM users WHERE id = ? LIMIT 1;",
            (uid,),
        ).fetchone()
        plan = user_row["plan"] if user_row is not None else "free"

        chat_row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM ai_usage
            WHERE user_id = ? AND endpoint = 'chat' AND created_at >= datetime('now', '-1 day');
            """,
            (uid,),
        ).fetchone()

        photo_row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM ai_usage
            WHERE user_id = ? AND endpoint = 'photo' AND created_at >= datetime('now', '-7 days');
            """,
            (uid,),
        ).fetchone()
    finally:
        conn.close()

    limits = get_plan_limits(plan)
    return {
        "plan": limits["plan"],
        "label": limits["label"],
        "chat_used_today": int(chat_row["cnt"]) if chat_row else 0,
        "chat_limit": limits["daily_chat_limit"],
        "photo_used_week": int(photo_row["cnt"]) if photo_row else 0,
        "photo_limit": limits["weekly_photo_limit"],
    }
