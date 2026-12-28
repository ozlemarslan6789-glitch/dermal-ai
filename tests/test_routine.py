"""DERMAL Faz 6 Gün 1: Kural tabanlı bakım rutini motoru testleri."""

import time
from types import SimpleNamespace

import pytest

from core.database import get_conn, init_db
from core.recommender import recommend_products
from core.routine import (
    DAYS_OF_WEEK,
    analyze_product_bundle,
    build_weekly_schedule,
    customize_routine_step,
    detect_strong_actives_in_step,
    enforce_single_evening_active,
    generate_routine,
    generate_routine_from_products,
    get_routine_tips,
    get_user_routines,
    save_user_routine,
)


def test_morning_routine_always_has_spf_as_mandatory_last_step():
    """Tüm cilt tiplerinde sabah rutini 4 adım ve son adım zorunlu SPF olmalıdır."""
    for skin_type in ("kuru", "yagli", "karma", "normal", "hassas"):
        routine = generate_routine(profile={}, skin_type=skin_type, sensitive=(skin_type == "hassas"))
        morning = routine["morning"]

        assert len(morning) == 4
        assert [s["step_number"] for s in morning] == [1, 2, 3, 4]
        assert morning[1]["optional"] is True  # Antioksidan / Nem Serumu isteğe bağlı

        last_step = morning[-1]
        assert last_step["category"] == "güneş koruyucu"
        assert last_step["optional"] is False
        assert "SPF" in last_step["title"]


def test_dry_and_sensitive_cleanser_notes_and_evening_double_cleanse():
    """Kuru/hassas ciltte su/krem temizleyici notu, akşam ise çift aşamalı temizlik notu bulunmalıdır."""
    routine = generate_routine(profile={"sensitivity": "yüksek"}, skin_type="kuru", sensitive=True)

    morning_cleanser = routine["morning"][0]
    evening_cleanser = routine["evening"][0]

    assert "su" in morning_cleanser["note"].lower()
    assert "krem" in morning_cleanser["note"].lower()
    assert "çift aşamalı" in evening_cleanser["note"].lower()


def test_single_strong_active_per_evening_enforcement():
    """Aynı akşam birden fazla güçlü aktif (Retinol, AHA, BHA) asla yer almamalıdır."""
    conflicting_steps = [
        {"step_number": 1, "title": "Temizleyici", "note": "Nazik temizlik"},
        {"step_number": 2, "title": "Retinol Serumu", "note": "Gece retinol"},
        {"step_number": 3, "title": "AHA Glikolik Asit", "note": "Eksfoliasyon"},
        {"step_number": 4, "title": "BHA Salisilik Asit", "note": "Gözenek"},
        {"step_number": 5, "title": "Onarıcı Nemlendirici", "note": "Bariyer"},
    ]

    sanitized, warnings = enforce_single_evening_active(conflicting_steps)

    strong_steps = [s for s in sanitized if detect_strong_actives_in_step(s)]
    assert len(strong_steps) == 1
    assert len(warnings) >= 2
    assert [s["step_number"] for s in sanitized] == list(range(1, len(sanitized) + 1))


def test_safety_notes_include_patch_test_and_medical_consult():
    """Güvenlik notlarında yama testi ve hamilelik/emzirme/uzman uyarısı bulunmalıdır."""
    routine = generate_routine(profile={"concerns": ["ince çizgi"]}, skin_type="normal", sensitive=False)
    joined_notes = " ".join(routine["safety_notes"]).lower()

    assert "yama testi" in joined_notes or "patch test" in joined_notes
    assert "hamilelik" in joined_notes
    assert "emzirme" in joined_notes
    assert "uzman" in joined_notes


def test_weekly_schedule_frequency_and_no_consecutive_actives():
    """Haftalık takvim 7 gün olmalı; hassasta 2, standartta 3 aktif gece ve ardışık aktif olmamalıdır."""
    sensitive_schedule = build_weekly_schedule(
        profile={"sensitivity": "yüksek"},
        skin_type="hassas",
        sensitive=True,
    )
    standard_schedule = build_weekly_schedule(
        profile={"concerns": ["akne eğilimi"]},
        skin_type="yagli",
        sensitive=False,
    )

    for sched, expected_count in ((sensitive_schedule, 2), (standard_schedule, 3)):
        assert len(sched) == 7
        assert tuple(item["day"] for item in sched) == DAYS_OF_WEEK

        active_indices = [i for i, item in enumerate(sched) if item["is_active_night"]]
        assert len(active_indices) == expected_count

        # Ardışık iki gece aktif olmamalı
        from itertools import pairwise
        for prev, curr in pairwise(active_indices):
            assert curr - prev >= 2

        # Dinlenme gecelerinde güçlü aktif grubu bulunmamalı
        for item in sched:
            if not item["is_active_night"]:
                assert item["active_group"] is None


def test_routine_matches_recommended_products():
    """recommend_products çıktısı verildiğinde uygun adımlara örnek ürünler eşleşmelidir."""
    profile = {
        "skin_type": "karma",
        "sensitivity": "düşük",
        "concerns": ["gözenek görünümü"],
        "allergies": [],
        "budget": "orta",
    }
    recs = recommend_products(profile, skin_type="karma", sensitive=False, limit=12)
    routine = generate_routine(
        profile=profile,
        skin_type="karma",
        sensitive=False,
        recommended_products=recs,
    )

    all_steps = routine["morning"] + routine["evening"]
    matched_products = [s["product"] for s in all_steps if s.get("product") is not None]
    assert len(matched_products) >= 2


def test_routine_generation_performance_under_50ms():
    """Kural tabanlı rutin üretimi 50 ms altında tamamlanmalıdır."""
    profile = {"concerns": ["ton eşitsizliği"], "sensitivity": "orta"}

    start = time.perf_counter()
    for _ in range(10):
        generate_routine(profile=profile, skin_type="karma", sensitive=False)
    elapsed_ms = ((time.perf_counter() - start) / 10) * 1000

    assert elapsed_ms < 50.0


def _create_test_user(db_path, email: str = "rutin@example.com") -> int:
    """Testler için veritabanını hazırlar ve örnek kullanıcı kimliği döner."""
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO users (email, password_hash, display_name, consent_at)
                VALUES (?, ?, ?, datetime('now'));
                """,
                (email, b"hash", "Test Kullanıcı"),
            )
            return int(cursor.lastrowid)
    finally:
        conn.close()


def test_save_and_get_user_routines_preserves_morning_and_evening(tmp_path):
    """Sabah ve akşam rutinleri ayrı ayrı kaydedilir ve tekrar yüklendiğinde korunur."""
    db_path = tmp_path / "dermal_test.db"
    user_id = _create_test_user(db_path, "user1@example.com")
    other_user_id = _create_test_user(db_path, "user2@example.com")

    routine = generate_routine(profile={"concerns": ["akne eğilimi"]}, skin_type="yagli")
    save_user_routine(user_id, "sabah", routine["morning"], db_path=db_path)
    save_user_routine(user_id, "akşam", routine["evening"], db_path=db_path)

    loaded = get_user_routines(user_id, db_path=db_path)
    other_loaded = get_user_routines(other_user_id, db_path=db_path)

    assert len(loaded["sabah"]) == len(routine["morning"])
    assert len(loaded["akşam"]) == len(routine["evening"])
    assert loaded["sabah"][-1]["category"] == "güneş koruyucu"
    assert other_loaded == {"sabah": [], "akşam": []}


def test_save_user_routine_rejects_invalid_period_or_empty_steps(tmp_path):
    """Geçersiz dönem veya boş adım listesi ValueError ile reddedilmelidir."""
    db_path = tmp_path / "dermal_invalid.db"
    user_id = _create_test_user(db_path)

    with pytest.raises(ValueError):
        save_user_routine(user_id, "gece", [{"title": "Adım"}], db_path=db_path)

    with pytest.raises(ValueError):
        save_user_routine(user_id, "sabah", [], db_path=db_path)


def test_customize_routine_step_note_and_product_conflict_guard():
    """Adım notu güncellenebilmeli, ürün atanabilmeli ve akşam çoklu aktif engellenmelidir."""
    routine = generate_routine(profile={"concerns": ["ince çizgi"]}, skin_type="normal")

    updated_morning, warnings_morning = customize_routine_step(
        routine["morning"],
        step_number=1,
        note="Sabahları yalnızca ılık su ile durulama tercih edildi.",
        product={"id": "p1", "name": "Nazik Temizleyici", "category": "temizleyici"},
        period="sabah",
    )
    assert warnings_morning == []
    assert "ılık su" in updated_morning[0]["note"]
    assert updated_morning[0]["product"]["name"] == "Nazik Temizleyici"

    # Akşam rutininin 1. adımına BHA içeren ürün atanmaya çalışılırsa (2. adımda Retinol varken)
    updated_evening, warnings_evening = customize_routine_step(
        routine["evening"],
        step_number=1,
        product={
            "id": "p2",
            "name": "BHA Temizleyici",
            "category": "temizleyici",
            "ingredients": ["Salicylic Acid"],
        },
        period="akşam",
    )
    assert len(warnings_evening) >= 1
    strong_steps = [s for s in updated_evening if detect_strong_actives_in_step(s)]
    assert len(strong_steps) == 1


def test_get_routine_tips_rule_based_and_red_flag_and_rate_limit(tmp_path, monkeypatch):
    """AI kapalıyken, kırmızı bayrakta ve hız sınırında güvenli kural tabanlı ipuçları dönmelidir."""
    db_path = tmp_path / "dermal_tips.db"
    user_id = _create_test_user(db_path)
    routine = generate_routine(profile={"sensitivity": "yüksek"}, skin_type="hassas", sensitive=True)

    # 1. AI kapalıyken kural tabanlı ipuçları
    offline_res = get_routine_tips(
        user_id,
        routine,
        {"sensitivity": "yüksek"},
        use_ai=False,
        db_path=db_path,
    )
    assert offline_res["source"] == "rule_based"
    assert offline_res["red_flag"] is False
    assert "güneş koruyucu" in offline_res["tips"].lower()

    # 2. Kırmızı bayrak tespitinde AI çağrılmadan uzman uyarısı
    red_flag_res = get_routine_tips(
        user_id,
        routine,
        user_note="Yüzümde kanama ve şiddetli ağrı var.",
        use_ai=True,
        db_path=db_path,
    )
    assert red_flag_res["red_flag"] is True
    assert red_flag_res["source"] == "rule_based"
    assert "uzman" in red_flag_res["tips"].lower()

    # 3. Sahte AI istemcisi ile başarılı çağrı ve ardından hız sınırı düşüşü
    class FakeMessages:
        def create(self, **kwargs):
            return SimpleNamespace(
                content=[
                    SimpleNamespace(
                        type="text",
                        text="Temiz cilde ince katman halinde uygulamak genellikle daha konforlu olabilir.",
                    )
                ]
            )

    fake_client = SimpleNamespace(messages=FakeMessages())
    ai_res = get_routine_tips(
        user_id,
        routine,
        use_ai=True,
        use_cache=False,
        db_path=db_path,
        client=fake_client,
    )
    assert ai_res["source"] == "ai"
    assert ai_res["rate_limited"] is False

    # Hız sınırını 1'e düşürerek limit aşıldığında çökmeden kural tabanlıya düşmesini test et
    monkeypatch.setattr("core.photo_analyzer.AI_CALLS_PER_MIN", 1)
    limited_res = get_routine_tips(
        user_id,
        routine,
        use_ai=True,
        use_cache=False,
        db_path=db_path,
        client=fake_client,
    )
    assert limited_res["source"] == "rule_based"
    assert limited_res["rate_limited"] is True


def test_analyze_product_bundle_detects_conflicts_duplicates_and_missing():
    """Toplu ürün eklemede çakışan aktifler, aynı özellik/kategori tekrarları ve eksikler yakalanmalıdır."""
    bundle = [
        {"id": "p1", "name": "Köpük Temizleyici 1", "category": "temizleyici", "ingredients": ["aqua", "glycerin"]},
        {"id": "p2", "name": "Jel Temizleyici 2", "category": "temizleyici", "ingredients": ["aqua", "niacinamide"]},
        {"id": "p3", "name": "Niacinamide Serum", "category": "serum", "ingredients": ["aqua", "niacinamide"]},
        {"id": "p4", "name": "C Vitamini Serum", "category": "serum", "ingredients": ["aqua", "ascorbic acid"]},
        {"id": "p5", "name": "Retinol Gece Serumu", "category": "serum", "ingredients": ["aqua", "retinol"]},
        {"id": "p6", "name": "Salisilik BHA Tonik", "category": "tonik", "ingredients": ["aqua", "salicylic acid"]},
    ]
    analysis = analyze_product_bundle(bundle)

    assert analysis["has_alerts"] is True
    conflict_titles = [c["title"] for c in analysis["conflicts"]]
    assert any("Çakışan Güçlü Aktif" in t for t in conflict_titles)
    assert any("C Vitamini" in t for t in conflict_titles)

    dup_titles = [d["title"] for d in analysis["duplicates"]]
    assert any("Temizleyici" in t for t in dup_titles)
    assert any("Niacinamide" in t for t in dup_titles)

    # Nemlendirici ve SPF eksikliği bildirilmeli
    assert len(analysis["missing"]) == 2


def test_generate_routine_from_products_places_items_and_alternates_actives():
    """5-6 ürün eklendiğinde sabah/akşam rutini kurulmalı ve çakışan aktifler haftalık takvime ayrılmalıdır."""
    bundle = [
        {"id": "c1", "name": "Nazik Temizleyici", "category": "temizleyici", "usage_time": "her ikisi", "ingredients": ["aqua", "glycerin"]},
        {"id": "s1", "name": "C Vitamini Serumu", "category": "serum", "usage_time": "sabah", "ingredients": ["aqua", "ascorbic acid"]},
        {"id": "s2", "name": "Retinol Serumu", "category": "serum", "usage_time": "akşam", "ingredients": ["aqua", "retinol"]},
        {"id": "t1", "name": "BHA Arındırıcı Tonik", "category": "tonik", "usage_time": "akşam", "ingredients": ["aqua", "salicylic acid"]},
        {"id": "m1", "name": "Seramid Nemlendirici", "category": "nemlendirici", "usage_time": "her ikisi", "ingredients": ["aqua", "ceramide np"]},
        {"id": "spf1", "name": "SPF 50 Güneş Kremi", "category": "güneş koruyucu", "usage_time": "sabah", "ingredients": ["aqua", "zinc oxide"]},
    ]
    routine = generate_routine_from_products(bundle, profile={}, skin_type="karma", sensitive=False)

    morning_products = [s["product"]["name"] for s in routine["morning"] if s.get("product")]
    assert "Nazik Temizleyici" in morning_products
    assert "C Vitamini Serumu" in morning_products
    assert "Seramid Nemlendirici" in morning_products
    assert "SPF 50 Güneş Kremi" in morning_products
    assert routine["morning"][-1]["category"] == "güneş koruyucu"

    # Akşam adımında en fazla 1 güçlü aktif olmalı
    evening_actives = [
        grp
        for step in routine["evening"]
        for grp in detect_strong_actives_in_step(step)
    ]
    assert len(evening_actives) <= 1

    # Haftalık takvimde hem Retinol hem BHA dönüşümlü gecelere ayrılmalı
    active_nights = [d for d in routine["weekly_schedule"] if d["is_active_night"]]
    active_groups = {d["active_group"] for d in active_nights}
    assert "Retinol" in active_groups
    assert "BHA" in active_groups


def test_peeling_category_and_usage_frequency_in_routine():
    """Peeling kategorisi ve özel kullanım sıklığı analiz ile rutin adımlarına yansımalıdır."""
    daily_peeling = {
        "id": "custom-1",
        "name": "Enzim Peeling",
        "category": "peeling",
        "usage_time": "akşam",
        "usage_frequency": "Her gün",
        "ingredients": [],
    }
    retinol_serum = {
        "id": "custom-2",
        "name": "Retinol Serum",
        "category": "serum",
        "usage_time": "akşam",
        "usage_frequency": "Haftada 2–3",
        "ingredients": ["retinol"],
    }
    analysis = analyze_product_bundle([daily_peeling, retinol_serum])
    conflict_titles = [c["title"] for c in analysis["conflicts"]]
    assert any("Peeling Kullanım Sıklığı Uyarısı" in t for t in conflict_titles)
    assert any("Çakışan Güçlü Aktif" in t for t in conflict_titles)

    weekly_peeling = {
        "id": "custom-3",
        "name": "Nazik Kil Peeling",
        "category": "peeling",
        "usage_time": "akşam",
        "usage_frequency": "Haftada 1–2",
        "ingredients": [],
    }
    routine = generate_routine_from_products(
        [weekly_peeling],
        profile={},
        skin_type="normal",
        sensitive=False,
    )
    peeling_steps = [
        s for s in routine["evening"] if (s.get("product") or {}).get("name") == "Nazik Kil Peeling"
    ]
    assert len(peeling_steps) == 1
    assert peeling_steps[0]["frequency"] == "Haftada 1–2"
    assert any(
        d["is_active_night"] and d["active_group"] == "Peeling"
        for d in routine["weekly_schedule"]
    )

    # Asit kategorisi de aynı şekilde sıklık uyarısı ve akşam aktif yerleşimi almalı
    acid_product = {
        "id": "custom-4",
        "name": "Glikolik Asit Solüsyonu",
        "category": "asit",
        "usage_time": "akşam",
        "usage_frequency": "Haftada 2–3",
        "ingredients": [],
    }
    acid_conflict = analyze_product_bundle([acid_product, retinol_serum])
    assert any(
        "Çakışan Güçlü Aktif" in c["title"] for c in acid_conflict["conflicts"]
    )
    acid_routine = generate_routine_from_products(
        [acid_product],
        profile={},
        skin_type="normal",
        sensitive=False,
    )
    acid_steps = [
        s for s in acid_routine["evening"] if (s.get("product") or {}).get("name") == "Glikolik Asit Solüsyonu"
    ]
    assert len(acid_steps) == 1
    assert acid_steps[0]["frequency"] == "Haftada 2–3"
