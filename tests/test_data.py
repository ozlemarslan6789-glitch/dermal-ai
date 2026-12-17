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
