"""Kişiselleştirilmiş ürün öneri motoru (core/recommender.py) birim testleri."""

from core.ingredients import build_ingredient_index, get_default_index
from core.recommender import load_products, recommend_products


def _sample_index():
    """Testler için küçük, kontrollü bir bileşen indeksi oluşturur."""
    items = [
        {
            "name": "glycerin",
            "aliases": [],
            "category": "Nemlendirici (Humektan)",
            "benefits": ["Cilde nem çekmeye yardımcı olur"],
            "irritation_risk": "düşük",
        },
        {
            "name": "niacinamide",
            "aliases": ["vitamin b3"],
            "category": "Aktif / Bariyer Desteği",
            "benefits": ["Yağ dengesini destekler", "Gözenek görünümünü azaltmaya yardımcı olur"],
            "irritation_risk": "düşük",
        },
        {
            "name": "fragrance/parfum",
            "aliases": ["parfum"],
            "category": "Koku Verici",
            "benefits": [],
            "irritation_risk": "yüksek",
        },
        {
            "name": "retinol",
            "aliases": [],
            "category": "Aktif (A Vitamini)",
            "benefits": ["İnce çizgi görünümünü azaltmaya yardımcı olur"],
            "irritation_risk": "yüksek",
        },
    ]
    return build_ingredient_index(items)


def test_allergen_product_is_strictly_eliminated():
    """Profildeki alerjeni içeren ürünler puanı ne olursa olsun tamamen elenmelidir."""
    index = _sample_index()
    products = [
        {
            "id": "p1",
            "name": "Parfümlü Nemlendirici",
            "category": "nemlendirici",
            "skin_types": ["karma"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide", "fragrance/parfum"],
            "price_band": "düşük",
            "usage_time": "her ikisi",
        },
        {
            "id": "p2",
            "name": "Parfümsüz Nemlendirici",
            "category": "nemlendirici",
            "skin_types": ["karma"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "düşük",
            "usage_time": "her ikisi",
        },
    ]
    profile = {
        "allergies": ["parfüm"],
        "concerns": ["nem desteği"],
        "budget": "düşük",
    }

    results = recommend_products(
        profile=profile,
        skin_type="karma",
        sensitive=False,
        products=products,
        ingredient_index=index,
    )

    assert len(results) == 1
    assert results[0]["product"]["id"] == "p2"
    assert any("parfüm" in r.lower() for r in results[0]["reasons"])


def test_skin_type_match_and_yagli_normalization_priority():
    """Cilt tipine tam uyan ürün (+30) uymayan ürüne göre daha üstte sıralanmalıdır."""
    index = _sample_index()
    products = [
        {
            "id": "p-dry",
            "name": "Kuru Cilt Kremi",
            "category": "nemlendirici",
            "skin_types": ["kuru"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "orta",
            "usage_time": "her ikisi",
        },
        {
            "id": "p-oily",
            "name": "Yağlı Cilt Jeli",
            "category": "nemlendirici",
            "skin_types": ["yağlı"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "orta",
            "usage_time": "her ikisi",
        },
    ]
    profile = {"allergies": [], "concerns": ["nem desteği"], "budget": "orta"}

    # core/profile.py'den gelen ASCII "yagli" değeri "yağlı" ile eşleşmeli
    results = recommend_products(
        profile=profile,
        skin_type="yagli",
        sensitive=False,
        products=products,
        ingredient_index=index,
    )

    assert len(results) == 2
    assert results[0]["product"]["id"] == "p-oily"
    assert results[0]["score"] - results[1]["score"] == 30.0
    assert any("Yağlı cilt tipinizle uyumlu" in r for r in results[0]["reasons"])


def test_sensitive_skin_applies_high_risk_penalty():
    """Hassas cilt profilinde yüksek tahriş riskli içerik barındıran ürün -20 ceza almalıdır."""
    index = _sample_index()
    products = [
        {
            "id": "p-retinol",
            "name": "Yoğun Retinol Serum",
            "category": "serum",
            "skin_types": ["normal"],
            "concerns": ["ince çizgi"],
            "ingredients": ["glycerin", "retinol"],
            "price_band": "orta",
            "usage_time": "akşam",
        },
        {
            "id": "p-gentle",
            "name": "Nazik Bariyer Serumu",
            "category": "serum",
            "skin_types": ["normal"],
            "concerns": ["ince çizgi"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "orta",
            "usage_time": "her ikisi",
        },
    ]
    profile = {"allergies": [], "concerns": ["ince çizgi"], "budget": "orta"}

    results = recommend_products(
        profile=profile,
        skin_type="normal",
        sensitive=True,
        products=products,
        ingredient_index=index,
    )

    assert results[0]["product"]["id"] == "p-gentle"
    assert results[1]["product"]["id"] == "p-retinol"
    assert results[1]["has_high_risk"] is True
    assert results[0]["score"] > results[1]["score"] + 20.0


def test_budget_exceeded_applies_penalty():
    """Kullanıcı bütçe bandını aşan ürün -10 puan cezası almalıdır."""
    index = _sample_index()
    products = [
        {
            "id": "p-low",
            "name": "Ekonomik Nemlendirici",
            "category": "nemlendirici",
            "skin_types": ["kuru"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "düşük",
            "usage_time": "her ikisi",
        },
        {
            "id": "p-high",
            "name": "Lüks Nemlendirici",
            "category": "nemlendirici",
            "skin_types": ["kuru"],
            "concerns": ["nem desteği"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "yüksek",
            "usage_time": "her ikisi",
        },
    ]
    profile = {"allergies": [], "concerns": ["nem desteği"], "budget": "düşük"}

    results = recommend_products(
        profile=profile,
        skin_type="kuru",
        sensitive=False,
        products=products,
        ingredient_index=index,
    )

    assert results[0]["product"]["id"] == "p-low"
    assert results[0]["budget_exceeded"] is False
    assert results[1]["budget_exceeded"] is True
    assert results[0]["score"] - results[1]["score"] == 10.0


def test_concern_score_cap_and_reasons_generation():
    """Hedef eşleşme bonusu en fazla +30 olmalı ve insan dilinde gerekçeler üretilmelidir."""
    index = _sample_index()
    products = [
        {
            "id": "p-multi",
            "name": "Çok Amaçlı Serum",
            "category": "serum",
            "skin_types": ["karma"],
            "concerns": ["nem desteği", "ton eşitsizliği", "akne eğilimi", "gözenek görünümü"],
            "ingredients": ["glycerin", "niacinamide"],
            "price_band": "orta",
            "usage_time": "her ikisi",
        }
    ]
    profile = {
        "allergies": [],
        "concerns": ["nem desteği", "ton eşitsizliği", "akne eğilimi", "gözenek görünümü"],
        "budget": "orta",
    }

    results = recommend_products(
        profile=profile,
        skin_type="karma",
        sensitive=False,
        products=products,
        ingredient_index=index,
    )

    assert len(results) == 1
    item = results[0]
    # 30 (cilt tipi) + 30 (max hedef) + 80 * 0.3 (24.0) = 84.0
    assert item["score"] == 84.0
    assert item["match_percent"] == 84
    assert len(item["reasons"]) >= 3
    assert any("Glycerin" in r or "Niacinamide" in r for r in item["reasons"])


def test_integration_with_real_catalog_and_category_filter():
    """Gerçek products.json kataloğu ile kategori filtresi ve alerjen elemesi çalışmalıdır."""
    products = load_products()
    index = get_default_index()
    profile = {
        "allergies": ["parfüm"],
        "concerns": ["nem desteği"],
        "budget": "orta",
    }

    results = recommend_products(
        profile=profile,
        skin_type="kuru",
        sensitive=True,
        products=products,
        ingredient_index=index,
        limit=5,
        category="nemlendirici",
    )

    assert 1 <= len(results) <= 5
    for rec in results:
        assert rec["product"]["category"] == "nemlendirici"
        ingredients_lower = [ing.lower() for ing in rec["product"]["ingredients"]]
        assert "fragrance/parfum" not in ingredients_lower
        assert "limonene" not in ingredients_lower
        assert "linalool" not in ingredients_lower
