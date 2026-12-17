import time

from core.ingredients import (
    analyze_ingredients,
    build_ingredient_index,
    load_ingredients_data,
    parse_inci_text,
)


def test_build_ingredient_index_maps_names_and_aliases():
    """Tüm bileşen adları ve takma adları küçük harfle O(1) sözlüğe eklenmelidir."""
    items = load_ingredients_data()
    index = build_ingredient_index(items)

    assert "aqua" in index
    assert "water" in index
    assert index["aqua"] is index["water"]
    assert index["vitamin b3"]["name"] == "niacinamide"
    assert index["sls"]["name"] == "sodium lauryl sulfate"


def test_parse_inci_text_splits_cleans_and_deduplicates():
    """Virgül/satır/noktalı virgül bölmeli, parantezleri silmeli ve sırayı korumalıdır."""
    raw = (
        "Ingredients: Aqua (Purified Water), Glycerin (Bitkisel); "
        "Niacinamide (%5)\nAQUA, Panthenol (Provitamin B5), glycerin"
    )
    parsed = parse_inci_text(raw)

    assert parsed == ["aqua", "glycerin", "niacinamide", "panthenol"]


def test_parse_inci_text_empty_and_max_length():
    """Boş/geçersiz girdide boş liste dönmeli, uzun metni 3000 karakterde kesmelidir."""
    assert parse_inci_text("") == []
    assert parse_inci_text("   \n\t ") == []
    assert parse_inci_text(None) == []  # type: ignore[arg-type]

    long_text = ", ".join(f"ingredient_{i}" for i in range(400))
    assert len(long_text) > 3000
    parsed = parse_inci_text(long_text)
    assert len(parsed) > 0
    assert sum(len(x) for x in parsed) <= 3000


def test_analyze_ingredients_score_formula_and_clamping():
    """70 taban + faydalı (+5, maks +20) - yüksek (15) - orta (7) kuralı çalışmalıdır."""
    # 5 düşük riskli faydalı (+20 kapak) -> 70 + 20 = 90
    low_risk = parse_inci_text("Aqua, Glycerin, Niacinamide, Panthenol, Squalane")
    res_high = analyze_ingredients(low_risk, profile={})
    assert res_high["score"] == 90
    assert res_high["score_breakdown"]["beneficial_bonus"] == 20

    # 1 yüksek risk (-15) + 1 orta risk (-7) + 1 düşük risk (+5) -> 70 + 5 - 15 - 7 = 53
    mixed = parse_inci_text("Aqua, Fragrance, Salicylic Acid")
    res_mixed = analyze_ingredients(mixed, profile={})
    assert res_mixed["score"] == 53
    assert res_mixed["score_breakdown"]["high_risk_penalty"] == 15
    assert res_mixed["score_breakdown"]["medium_risk_penalty"] == 7

    # Çoklu yüksek riskle 0'ın altına düşmemeli
    harsh = parse_inci_text(
        "Retinol, Alcohol Denat., Menthol, Fragrance, Sodium Lauryl Sulfate, Glycolic Acid"
    )
    res_low = analyze_ingredients(harsh, profile={})
    assert res_low["score"] == 0


def test_analyze_ingredients_allergen_conflict():
    """Profildeki alerjenlerle eşleşen bileşenler için uyarı üretilmelidir."""
    parsed = parse_inci_text("Aqua, Glycerin, Parfum, Alcohol Denat., Limonene")
    profile = {
        "allergies": ["parfüm", "alkol denat."],
        "custom_allergy": "limonene",
    }
    res = analyze_ingredients(parsed, profile=profile)

    matched_allergens = {a["allergen"] for a in res["allergen_alerts"]}
    assert "parfüm" in matched_allergens
    assert "alkol denat." in matched_allergens
    assert "limonene" in matched_allergens
    assert len(res["allergen_alerts"]) >= 3


def test_analyze_ingredients_interaction_warnings():
    """Retinol + AHA/BHA veya güçlü asit + saf C vitamini etkileşimi yakalanmalıdır."""
    parsed = parse_inci_text("Aqua, Retinol, Salicylic Acid, Ascorbic Acid")
    res = analyze_ingredients(parsed, profile={})

    messages = [w["message"] for w in res["interaction_warnings"]]
    assert len(messages) >= 2
    assert all("aynı rutinde dikkatli kullanın" in msg for msg in messages)


def test_analyze_ingredients_insufficient_data_warning():
    """Bilinmeyen bileşen oranı %40'ı aşarsa yetersiz veri uyarısı verilmelidir."""
    # 2 bilinen, 3 bilinmeyen -> %60 bilinmeyen (> %40)
    mostly_unknown = parse_inci_text("Aqua, Glycerin, FooBar1, FooBar2, FooBar3")
    res_warn = analyze_ingredients(mostly_unknown, profile={})
    assert res_warn["insufficient_data"] is True
    assert res_warn["unknown_ratio"] == 0.6
    assert "Yetersiz veri" in (res_warn["data_warning"] or "")

    # 3 bilinen, 2 bilinmeyen -> %40 bilinmeyen (<= %40, uyarı yok)
    borderline = parse_inci_text("Aqua, Glycerin, Panthenol, FooBar1, FooBar2")
    res_ok = analyze_ingredients(borderline, profile={})
    assert res_ok["insufficient_data"] is False
    assert res_ok["data_warning"] is None


def test_analyze_3000_char_inci_performance_under_500ms():
    """3000 karakterlik INCI ayrıştırma ve analiz işlemi 500 ms altında tamamlanmalıdır."""
    # Önbelleği ısıt (uygulama açılışındaki @st.cache_data karşılığı)
    _ = analyze_ingredients(["aqua"], profile={})

    base_tokens = [
        "Aqua",
        "Glycerin",
        "Niacinamide",
        "Panthenol",
        "Hyaluronic Acid",
        "Retinol",
        "Salicylic Acid",
        "UnknownExtractAlpha",
        "UnknownPeptideBeta",
    ]
    raw_3000 = (", ".join(base_tokens * 30))[:3000]
    assert len(raw_3000) == 3000

    start = time.perf_counter()
    parsed = parse_inci_text(raw_3000)
    res = analyze_ingredients(parsed, profile={"allergies": ["parfüm"]})
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert res["total_count"] > 0
    assert elapsed_ms < 500.0, f"Analiz çok yavaş: {elapsed_ms:.2f} ms"
