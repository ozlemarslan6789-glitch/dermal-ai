"""DERMAL Faz 7 Gün 1: İlerleme takibi ve değer analizi motoru testleri."""

from datetime import date, timedelta
from pathlib import Path

import pytest

from core.database import get_conn, init_db
from core.progress import (
    MAX_NOTE_LENGTH,
    get_value_analytics,
    log_routine_completion,
    log_skin_checkin,
)


def _setup_db(tmp_path: Path) -> Path:
    """Test için geçici SQLite veritabanı ve iki örnek kullanıcı oluşturur."""
    db_path = tmp_path / "test_progress.db"
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO users (id, email, password_hash, display_name, consent_at)
                VALUES (1, 'bir@ornek.com', X'00', 'Kullanici Bir', '2026-01-01'),
                       (2, 'iki@ornek.com', X'00', 'Kullanici Iki', '2026-01-01');
                """
            )
    finally:
        conn.close()
    return db_path


def test_empty_analytics_returns_safe_defaults(tmp_path: Path):
    """Hiç kayıt yoksa değer analizi çökmemeli ve sıfır/boş varsayılanlar döndürmelidir."""
    db_path = _setup_db(tmp_path)
    analytics = get_value_analytics(1, db_path=db_path)

    assert analytics["adherence_rate"] == 0.0
    assert analytics["completed_logs"] == 0
    assert analytics["total_logs"] == 0
    assert analytics["streak_days"] == 0
    assert analytics["total_analyses"] == 0
    assert analytics["average_score"] is None
    assert analytics["checkins"] == []
    assert analytics["hydration_avg"] is None
    assert analytics["sensitivity_avg"] is None


def test_log_routine_completion_upserts_same_day_period(tmp_path: Path):
    """Aynı gün ve dönem için yapılan ikinci kayıt yeni satır açmadan mevcut kaydı günceller."""
    db_path = _setup_db(tmp_path)
    today = date(2026, 12, 19)

    first_id = log_routine_completion(
        1, today, "sabah", False, note="Bugün yetişemedim", db_path=db_path
    )
    second_id = log_routine_completion(
        1, today, "morning", True, note="Sonradan tamamladım", db_path=db_path
    )

    assert first_id == second_id

    analytics = get_value_analytics(1, reference_date=today, db_path=db_path)
    assert analytics["total_logs"] == 1
    assert analytics["completed_logs"] == 1
    assert analytics["adherence_rate"] == 100.0
    assert analytics["routine_history"][0]["note"] == "Sonradan tamamladım"


def test_streak_calculation_counts_consecutive_days_and_stops_at_gap(tmp_path: Path):
    """Kesintisiz seri (streak) ardışık günleri saymalı, boşlukta durmalıdır."""
    db_path = _setup_db(tmp_path)
    today = date(2026, 12, 19)

    # Bugün, dün ve 2 gün önce tamamlandı -> seri = 3
    log_routine_completion(1, today, "morning", True, db_path=db_path)
    log_routine_completion(1, today - timedelta(days=1), "evening", True, db_path=db_path)
    log_routine_completion(1, today - timedelta(days=2), "morning", True, db_path=db_path)
    # 3 gün önce boşluk (tamamlanmadı), 4 gün önce tamamlandı -> seriye dahil edilmemeli
    log_routine_completion(1, today - timedelta(days=3), "morning", False, db_path=db_path)
    log_routine_completion(1, today - timedelta(days=4), "morning", True, db_path=db_path)

    analytics = get_value_analytics(1, reference_date=today, db_path=db_path)
    assert analytics["streak_days"] == 3
    assert analytics["completed_logs"] == 4
    assert analytics["total_logs"] == 5
    assert analytics["adherence_rate"] == 80.0


def test_skin_checkin_validation_and_note_limit(tmp_path: Path):
    """Cilt hissiyatı puanları 1-5 arasında olmalı ve not 200 karakterle sınırlandırılmalıdır."""
    db_path = _setup_db(tmp_path)

    with pytest.raises(ValueError):
        log_skin_checkin(1, skin_score=6, hydration_feel=3, sensitivity_feel=2, db_path=db_path)

    with pytest.raises(ValueError):
        log_skin_checkin(1, skin_score=3, hydration_feel=0, sensitivity_feel=2, db_path=db_path)

    long_note = "a" * (MAX_NOTE_LENGTH + 50)
    log_skin_checkin(1, skin_score=4, hydration_feel=4, sensitivity_feel=2, note=long_note, db_path=db_path)

    analytics = get_value_analytics(1, db_path=db_path)
    assert len(analytics["checkins"]) == 1
    assert len(analytics["checkins"][0]["note"]) == MAX_NOTE_LENGTH
    assert analytics["hydration_avg"] == 4.0
    assert analytics["sensitivity_avg"] == 2.0


def test_user_isolation_prevents_cross_user_data_leakage(tmp_path: Path):
    """Bir kullanıcının rutin, check-in ve analiz verileri başka kullanıcıya karışmamalıdır."""
    db_path = _setup_db(tmp_path)
    today = date(2026, 12, 19)

    log_routine_completion(1, today, "morning", True, note="Kullanıcı 1", db_path=db_path)
    log_skin_checkin(1, skin_score=5, hydration_feel=5, sensitivity_feel=1, db_path=db_path)

    log_routine_completion(2, today, "evening", False, note="Kullanıcı 2", db_path=db_path)
    log_skin_checkin(2, skin_score=2, hydration_feel=2, sensitivity_feel=4, db_path=db_path)

    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO analyses (user_id, kind, input_summary, score, result)
                VALUES (1, 'inci', 'INCI (2 bileşen): Glycerin, Niacinamide', 90, '{}'),
                       (2, 'inci', 'INCI (1 bileşen): Alcohol Denat', 40, '{}');
                """
            )
    finally:
        conn.close()

    user1 = get_value_analytics(1, reference_date=today, db_path=db_path)
    user2 = get_value_analytics(2, reference_date=today, db_path=db_path)

    assert user1["streak_days"] == 1
    assert user1["average_score"] == 90.0
    assert user1["hydration_avg"] == 5.0

    assert user2["streak_days"] == 0
    assert user2["average_score"] == 40.0
    assert user2["hydration_avg"] == 2.0


def test_progress_input_validations_and_date_formats(tmp_path: Path):
    """Geçersiz user_id, dönem, tarih ve puan tipleri uygun hata fırlatmalıdır."""
    from datetime import datetime

    db_path = _setup_db(tmp_path)

    with pytest.raises(ValueError):
        log_routine_completion(0, "2026-12-19", "morning", True, db_path=db_path)

    with pytest.raises(ValueError):
        log_routine_completion(1, "2026-12-19", 123, True, db_path=db_path)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        log_routine_completion(1, "2026-12-19", "gece", True, db_path=db_path)

    with pytest.raises(ValueError):
        log_routine_completion(1, "19-12-2026", "morning", True, db_path=db_path)

    with pytest.raises(ValueError):
        log_routine_completion(1, 20261219, "morning", True, db_path=db_path)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        log_skin_checkin(1, skin_score=True, hydration_feel=3, sensitivity_feel=3, db_path=db_path)

    # datetime ve string ISO tarihleri kabul edilmelidir
    dt = datetime(2026, 12, 18, 10, 30)
    log_routine_completion(1, dt, "akşam", True, db_path=db_path)
    log_routine_completion(1, "2026-12-17", "morning", True, db_path=db_path)

    # Bugün (19'u) tamamlanmamış olsa bile dün (18'i) ve 17'si tamamlandıysa seri=2 olmalı
    analytics = get_value_analytics(1, reference_date=date(2026, 12, 19), db_path=db_path)
    assert analytics["streak_days"] == 2

    # Çok eski tarih referansıyla ne bugün ne dün tamamlanmışsa seri=0 olmalı
    analytics_far = get_value_analytics(1, reference_date=date(2026, 12, 25), db_path=db_path)
    assert analytics_far["streak_days"] == 0


def test_feel_trend_and_risky_ingredient_summary(tmp_path: Path):
    """Çoklu check-in eğilimleri ve riskli/bilinmeyen bileşen özetleri doğru hesaplanmalıdır."""
    db_path = _setup_db(tmp_path)
    today = date(2026, 12, 19)

    # Nem artıyor (2 -> 4), hassasiyet azalıyor (4 -> 2)
    log_skin_checkin(1, skin_score=3, hydration_feel=2, sensitivity_feel=4, db_path=db_path)
    log_skin_checkin(1, skin_score=4, hydration_feel=4, sensitivity_feel=2, db_path=db_path)

    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO analyses (user_id, kind, input_summary, score, result)
                VALUES (1, 'inci', '', 70, '{}'),
                       (1, 'inci', 'INCI (3 bileşen): BilinmeyenBilesen, Fragrance, Alcohol Denat.', 55, '{}');
                """
            )
    finally:
        conn.close()

    analytics = get_value_analytics(1, reference_date=today, db_path=db_path)
    assert "artış" in analytics["feel_trend_summary"]
    assert "azalma" in analytics["feel_trend_summary"]
    assert isinstance(analytics["top_risky"], list)

    # İkinci kullanıcıda nem azalıyor (4 -> 2), hassasiyet artıyor (2 -> 4)
    log_skin_checkin(2, skin_score=4, hydration_feel=4, sensitivity_feel=2, db_path=db_path)
    log_skin_checkin(2, skin_score=2, hydration_feel=2, sensitivity_feel=4, db_path=db_path)
    analytics2 = get_value_analytics(2, reference_date=today, db_path=db_path)
    assert "azalış" in analytics2["feel_trend_summary"]
    assert "artış" in analytics2["feel_trend_summary"]
