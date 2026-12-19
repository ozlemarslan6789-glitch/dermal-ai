import json
from pathlib import Path

INGREDIENTS_PATH = Path(__file__).resolve().parent.parent / "data" / "ingredients.json"
REQUIRED_KEYS = {
    "name",
    "aliases",
    "category",
    "benefits",
    "irritation_risk",
    "notes",
    "caution_for",
    "avoid_with",
}
ALLOWED_RISKS = {"düşük", "orta", "yüksek"}


def load_ingredients():
    """data/ingredients.json dosyasını okur ve Python listesi döner."""
    raw = INGREDIENTS_PATH.read_text(encoding="utf-8")
    return json.loads(raw)


def test_ingredients_json_valid_and_count():
    """JSON geçerli olmalı ve en az 40 kozmetik bileşeni içermelidir."""
    items = load_ingredients()
    assert isinstance(items, list)
    assert len(items) >= 40


def test_ingredients_required_fields_and_types():
    """Her bileşen zorunlu alanları doğru tiplerle içermelidir."""
    items = load_ingredients()
    for item in items:
        assert REQUIRED_KEYS.issubset(item.keys()), f"Eksik alan: {item.get('name')}"
        assert isinstance(item["name"], str) and item["name"].strip()
        assert isinstance(item["category"], str) and item["category"].strip()
        assert isinstance(item["notes"], str) and item["notes"].strip()
        assert isinstance(item["aliases"], list)
        assert isinstance(item["benefits"], list) and len(item["benefits"]) >= 1
        assert isinstance(item["caution_for"], list)
        assert isinstance(item["avoid_with"], list)


def test_irritation_risk_whitelist():
    """irritation_risk yalnızca izin verilen değerlerden biri olmalıdır."""
    items = load_ingredients()
    for item in items:
        assert item["irritation_risk"] in ALLOWED_RISKS, (
            f"Geçersiz risk değeri ({item['name']}): {item['irritation_risk']}"
        )


def test_no_duplicate_names_or_aliases():
    """Bileşen adları ve takma adları (aliases) kendi aralarında çakışmamalıdır."""
    items = load_ingredients()
    seen_terms: dict[str, str] = {}
    for item in items:
        canonical = item["name"].strip().lower()
        assert canonical not in seen_terms, (
            f"Çakışan bileşen adı: {canonical} ({seen_terms[canonical]} ile)"
        )
        seen_terms[canonical] = canonical

        for alias in item["aliases"]:
            alias_norm = alias.strip().lower()
            assert alias_norm, f"Boş takma ad: {canonical}"
            assert alias_norm not in seen_terms, (
                f"Çakışan takma ad '{alias_norm}': {canonical} ve {seen_terms[alias_norm]}"
            )
            seen_terms[alias_norm] = canonical


def test_no_medical_claims_in_notes():
    """Sözlük notlarında tıbbi tedavi/ilaç iddiası bulunmamalıdır."""
    forbidden = ("tedavi eder", "iyileştirir", "hastalık", "reçete", "ilaç")
    items = load_ingredients()
    for item in items:
        combined = " ".join([item["notes"], *item["benefits"]]).lower()
        for word in forbidden:
            assert word not in combined, (
                f"Yasaklı tıbbi ifade '{word}' bulundu: {item['name']}"
            )


PRODUCTS_PATH = Path(__file__).resolve().parent.parent / "data" / "products.json"
PRODUCT_REQUIRED_KEYS = {
    "id",
    "name",
    "category",
    "skin_types",
    "concerns",
    "ingredients",
    "price_band",
    "usage_time",
}
ALLOWED_CATEGORIES = {"temizleyici", "tonik", "serum", "nemlendirici", "güneş koruyucu"}
ALLOWED_SKIN_TYPES = {"kuru", "yağlı", "karma", "normal", "hassas"}
ALLOWED_CONCERNS = {
    "nem desteği",
    "ton eşitsizliği",
    "akne eğilimi",
    "ince çizgi",
    "gözenek görünümü",
}
ALLOWED_PRICE_BANDS = {"düşük", "orta", "yüksek"}
ALLOWED_USAGE_TIMES = {"sabah", "akşam", "her ikisi"}


def load_products():
    """data/products.json dosyasını okur ve Python listesi döner."""
    raw = PRODUCTS_PATH.read_text(encoding="utf-8")
    return json.loads(raw)


def test_products_json_valid_and_count():
    """Ürün JSON geçerli olmalı ve en az 35 örnek ürün içermelidir."""
    items = load_products()
    assert isinstance(items, list)
    assert len(items) == 35


def test_products_required_fields_and_types():
    """Her ürün zorunlu alanları doğru tiplerle ve benzersiz id/ad ile içermelidir."""
    items = load_products()
    seen_ids: set[str] = set()
    seen_names: set[str] = set()

    for item in items:
        assert PRODUCT_REQUIRED_KEYS.issubset(item.keys()), f"Eksik alan: {item.get('id')}"
        assert isinstance(item["id"], str) and item["id"].strip()
        assert isinstance(item["name"], str) and item["name"].strip()
        assert isinstance(item["category"], str)
        assert isinstance(item["skin_types"], list) and len(item["skin_types"]) >= 1
        assert isinstance(item["concerns"], list) and len(item["concerns"]) >= 1
        assert isinstance(item["ingredients"], list) and len(item["ingredients"]) >= 1
        assert isinstance(item["price_band"], str)
        assert isinstance(item["usage_time"], str)

        assert item["id"] not in seen_ids, f"Tekrarlanan ürün id: {item['id']}"
        seen_ids.add(item["id"])
        name_norm = item["name"].strip().lower()
        assert name_norm not in seen_names, f"Tekrarlanan ürün adı: {item['name']}"
        seen_names.add(name_norm)


def test_products_allowed_values_and_coverage():
    """Kategoriler, cilt tipleri, hedefler, bütçe ve kullanım zamanı geçerli olmalı ve tümünü kapsamalıdır."""
    items = load_products()
    covered_categories: set[str] = set()
    covered_skin_types: set[str] = set()

    for item in items:
        assert item["category"] in ALLOWED_CATEGORIES, f"Geçersiz kategori: {item['category']}"
        assert item["price_band"] in ALLOWED_PRICE_BANDS, f"Geçersiz bütçe: {item['price_band']}"
        assert item["usage_time"] in ALLOWED_USAGE_TIMES, f"Geçersiz kullanım zamanı: {item['usage_time']}"
        covered_categories.add(item["category"])

        for skin_type in item["skin_types"]:
            assert skin_type in ALLOWED_SKIN_TYPES, f"Geçersiz cilt tipi: {skin_type}"
            covered_skin_types.add(skin_type)

        for concern in item["concerns"]:
            assert concern in ALLOWED_CONCERNS, f"Geçersiz hedef: {concern}"

    assert covered_categories == ALLOWED_CATEGORIES
    assert covered_skin_types == ALLOWED_SKIN_TYPES


def test_products_ingredients_exist_in_dictionary():
    """Her ürünün ingredients listesi data/ingredients.json ile uyumlu olmalıdır."""
    ingredient_names = {item["name"].strip().lower() for item in load_ingredients()}
    products = load_products()

    for product in products:
        for ing in product["ingredients"]:
            assert ing.strip().lower() in ingredient_names, (
                f"Sözlükte olmayan bileşen '{ing}' bulundu: {product['id']}"
            )


def test_products_no_medical_claims():
    """Örnek ürün adlarında tıbbi tedavi veya ilaç iddiası bulunmamalıdır."""
    forbidden = ("tedavi", "iyileştirir", "hastalık", "reçete", "ilaç")
    for product in load_products():
        name_lower = product["name"].lower()
        for word in forbidden:
            assert word not in name_lower, f"Yasaklı tıbbi ifade '{word}': {product['name']}"
