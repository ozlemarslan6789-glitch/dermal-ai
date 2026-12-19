"""DERMAL kişiselleştirilmiş bakım ve örnek ürün öneri motoru."""

from functools import lru_cache
import json
from pathlib import Path
from typing import Any

from core.ingredients import (
    _extract_profile_allergens,
    analyze_ingredients,
    get_default_index,
)

DEFAULT_PRODUCTS_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "products.json"
)

# core/profile.py içindeki ASCII anahtarları ürün verisindeki Türkçe adlara eşler
_SKIN_TYPE_ALIASES: dict[str, str] = {
    "yagli": "yağlı",
    "yağlı": "yağlı",
    "kuru": "kuru",
    "karma": "karma",
    "normal": "normal",
    "hassas": "hassas",
}

_SKIN_TYPE_LABELS: dict[str, str] = {
    "kuru": "Kuru",
    "yağlı": "Yağlı",
    "karma": "Karma",
    "normal": "Normal",
    "hassas": "Hassas",
}

_BUDGET_RANK: dict[str, int] = {
    "düşük": 1,
    "orta": 2,
    "yüksek": 3,
}

# Hedeflere göre ürün içindeki faydalı bileşenleri eşleştirmek için anahtar kelimeler
_CONCERN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "nem desteği": ("nem", "humektan", "bariyer", "yatıştır"),
    "ton eşitsizliği": ("ton", "aydınlat", "leke", "c vitamini", "niacinamide"),
    "akne eğilimi": ("akne", "gözenek", "sebum", "yağ dengesi", "salisilik", "bha"),
    "ince çizgi": ("çizgi", "yaşlanma", "kolajen", "peptit", "retinol", "elastikiyet"),
    "gözenek görünümü": ("gözenek", "sebum", "yağ dengesi", "niacinamide", "salisilik"),
}


def _normalize_text(value: str | None) -> str:
    """Metni küçük harfe çevirip baş/son boşluklarını temizler."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().lower().split())


def _normalize_skin_type(skin_type: str | None) -> str:
    """Cilt tipi adını ürün şemasındaki standart Türkçe biçime çevirir."""
    norm = _normalize_text(skin_type)
    return _SKIN_TYPE_ALIASES.get(norm, norm)


@lru_cache(maxsize=4)
def load_products(
    path: Path | str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Örnek ürün kataloğunu JSON dosyasından okur ve önbellekler."""
    target = Path(path) if path is not None else DEFAULT_PRODUCTS_PATH
    raw = target.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Ürün kataloğu liste biçiminde olmalıdır.")
    return tuple(data)


def _find_supporting_ingredients(
    concern: str,
    beneficial_items: list[dict[str, Any]],
) -> list[str]:
    """Belirli bir cilt hedefiyle ilişkili faydalı bileşen adlarını bulur."""
    keywords = _CONCERN_KEYWORDS.get(concern, ())
    if not keywords:
        return []

    matches: list[str] = []
    for item in beneficial_items:
        haystack = " ".join(
            [
                str(item.get("name", "")),
                str(item.get("category", "")),
                " ".join(str(b) for b in item.get("benefits", [])),
                str(item.get("notes", "")),
            ]
        ).lower()
        if any(kw in haystack for kw in keywords):
            name = str(item.get("name", "")).strip()
            if name and name not in matches:
                matches.append(name.title())
        if len(matches) >= 2:
            break
    return matches


def _build_reasons(
    skin_matched: bool,
    norm_skin: str,
    is_sensitive: bool,
    has_high_risk: bool,
    matched_concerns: list[str],
    beneficial_items: list[dict[str, Any]],
    profile_allergens: list[str],
    user_budget: str,
    budget_exceeded: bool,
    product_skin_types: set[str],
) -> list[str]:
    """Önerilen ürün için insan dilinde 'Neden Önerildi?' gerekçeleri üretir."""
    reasons: list[str] = []

    if skin_matched and norm_skin:
        label = _SKIN_TYPE_LABELS.get(norm_skin, norm_skin.capitalize())
        reasons.append(f"{label} cilt tipinizle uyumlu")

    if is_sensitive:
        if "hassas" in product_skin_types and not has_high_risk:
            reasons.append("Hassas cilt profilinizle uyumlu, yüksek tahriş riskli bileşen içermez")
        elif not has_high_risk:
            reasons.append("Yüksek tahriş riskli bileşen içermez")

    for concern in matched_concerns:
        supporting = _find_supporting_ingredients(concern, beneficial_items)
        concern_title = concern.capitalize()
        if supporting:
            ing_text = ", ".join(supporting)
            reasons.append(f"{concern_title} hedefiniz için {ing_text} içerir")
        else:
            reasons.append(f"{concern_title} hedefinizle uyumlu")

    if profile_allergens:
        allergen_text = ", ".join(profile_allergens)
        reasons.append(f"Bildirdiğiniz {allergen_text} alerjenini içermez")

    if user_budget and not budget_exceeded:
        reasons.append(f"Bütçe tercihinizle ({user_budget}) uyumlu")

    if not reasons:
        reasons.append("Genel içerik uyumu dengeli")

    return reasons


def recommend_products(
    profile: dict[str, Any] | None,
    skin_type: str | None,
    sensitive: bool = False,
    products: list[dict[str, Any]] | tuple[dict[str, Any], ...] | None = None,
    ingredient_index: dict[str, dict[str, Any]] | None = None,
    limit: int = 5,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """Kullanıcı profiline göre alerjenleri eleyip en uygun ürünleri puanlayarak sıralar."""
    if limit <= 0:
        return []

    safe_profile = profile if isinstance(profile, dict) else {}
    catalog = products if products is not None else load_products()
    lookup = ingredient_index if ingredient_index is not None else get_default_index()

    norm_skin = _normalize_skin_type(skin_type)
    norm_category = _normalize_text(category)
    if norm_category == "tümü":
        norm_category = ""

    is_sensitive = bool(sensitive) or (
        _normalize_text(safe_profile.get("sensitivity")) == "yüksek"
    )
    profile_concerns = [
        _normalize_text(c)
        for c in (safe_profile.get("concerns") or [])
        if _normalize_text(c)
    ]
    profile_allergens = _extract_profile_allergens(safe_profile)
    user_budget = _normalize_text(safe_profile.get("budget"))
    user_budget_rank = _BUDGET_RANK.get(user_budget, 0)

    scored_results: list[dict[str, Any]] = []

    for product in catalog:
        if not isinstance(product, dict):
            continue

        product_category = _normalize_text(product.get("category"))
        if norm_category and product_category != norm_category:
            continue

        ingredients = product.get("ingredients") or []
        analysis = analyze_ingredients(
            list(ingredients),
            profile=safe_profile,
            index=lookup,
        )

        # Sert eleme: profildeki herhangi bir alerjenle eşleşen ürün kesinlikle elenir
        if analysis["allergen_alerts"]:
            continue

        score = 0.0

        # 1) Cilt tipi tam uyumu (+30)
        product_skin_types = {
            _normalize_skin_type(st) for st in (product.get("skin_types") or [])
        }
        skin_matched = bool(norm_skin and norm_skin in product_skin_types)
        if skin_matched:
            score += 30.0

        # 2) Hedef (concerns) eşleşmesi: her eşleşme +10 (en fazla +30)
        product_concerns = {
            _normalize_text(c) for c in (product.get("concerns") or [])
        }
        matched_concerns = [c for c in profile_concerns if c in product_concerns]
        score += min(len(matched_concerns) * 10, 30)

        # 3) İçerik uyum skoru * 0.3
        ingredient_score = float(analysis["score"])
        score += ingredient_score * 0.3

        # 4) Hassas cilt profilinde yüksek tahriş riskli içerik cezası (-20)
        has_high_risk = analysis["score_breakdown"]["high_risk_count"] > 0
        if is_sensitive and has_high_risk:
            score -= 20.0

        # 5) Bütçe bandı aşımı cezası (-10)
        product_budget = _normalize_text(product.get("price_band"))
        product_budget_rank = _BUDGET_RANK.get(product_budget, 0)
        budget_exceeded = bool(
            user_budget_rank > 0
            and product_budget_rank > 0
            and product_budget_rank > user_budget_rank
        )
        if budget_exceeded:
            score -= 10.0

        beneficial_items = analysis.get("beneficial", [])
        top_ingredients = [
            str(item.get("name", "")).title()
            for item in beneficial_items[:3]
            if item.get("name")
        ]

        reasons = _build_reasons(
            skin_matched=skin_matched,
            norm_skin=norm_skin,
            is_sensitive=is_sensitive,
            has_high_risk=has_high_risk,
            matched_concerns=matched_concerns,
            beneficial_items=beneficial_items,
            profile_allergens=profile_allergens,
            user_budget=user_budget,
            budget_exceeded=budget_exceeded,
            product_skin_types=product_skin_types,
        )

        match_percent = max(0, min(100, round(score)))

        scored_results.append(
            {
                "product": product,
                "score": round(score, 2),
                "match_percent": match_percent,
                "ingredient_score": analysis["score"],
                "top_ingredients": top_ingredients,
                "reasons": reasons,
                "matched_concerns": matched_concerns,
                "budget_exceeded": budget_exceeded,
                "has_high_risk": has_high_risk,
            }
        )

    scored_results.sort(
        key=lambda item: (
            -item["score"],
            -item["ingredient_score"],
            str(item["product"].get("id", "")),
        )
    )
    return scored_results[:limit]
