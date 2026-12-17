"""DERMAL INCI içerik listesi ayrıştırma, indeksleme ve uyum puanlama motoru."""

from functools import lru_cache
import json
from pathlib import Path
import re
from typing import Any

from core.security import MAX_INCI_LEN, clean_text

DEFAULT_INGREDIENTS_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "ingredients.json"
)

# Kullanıcının profilindeki Türkçe alerjen adlarını sözlükteki kanonik adlara eşler
ALLERGY_CANONICAL_MAP: dict[str, set[str]] = {
    "parfüm": {"fragrance/parfum", "limonene", "linalool"},
    "alkol denat.": {"alcohol denat."},
    "mentol": {"menthol"},
    "esansiyel yağlar": {"essential oils", "limonene", "linalool"},
    "sülfat": {"sodium lauryl sulfate"},
}

_PAREN_RE = re.compile(r"\([^)]*\)")
_SPLIT_RE = re.compile(r"[,;\r\n]+")
_PREFIX_RE = re.compile(r"^(?:ingredients|içindekiler)\s*:\s*", re.IGNORECASE)


def _normalize_term(term: str) -> str:
    """Bileşen adını fazla boşluklardan arındırıp küçük harfe çevirir."""
    return " ".join(term.strip().lower().split())


@lru_cache(maxsize=4)
def load_ingredients_data(
    path: Path | str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Kozmetik bileşen sözlüğünü JSON dosyasından okur ve önbellekler."""
    target = Path(path) if path is not None else DEFAULT_INGREDIENTS_PATH
    raw = target.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Bileşen sözlüğü liste biçiminde olmalıdır.")
    return tuple(data)


def build_ingredient_index(
    items: list[dict[str, Any]] | tuple[dict[str, Any], ...],
) -> dict[str, dict[str, Any]]:
    """Tüm bileşen adlarını ve takma adlarını küçük harfe indirgeyerek O(1) arama sözlüğü döner."""
    index: dict[str, dict[str, Any]] = {}
    for item in items:
        canonical = _normalize_term(str(item.get("name", "")))
        if not canonical:
            continue
        index[canonical] = item
        for alias in item.get("aliases", []):
            alias_norm = _normalize_term(str(alias))
            if alias_norm and alias_norm not in index:
                index[alias_norm] = item
    return index


@lru_cache(maxsize=4)
def get_default_index(
    path: Path | str | None = None,
) -> dict[str, dict[str, Any]]:
    """Varsayılan bileşen sözlüğü için önbellekli O(1) arama indeksi döner."""
    items = load_ingredients_data(path)
    return build_ingredient_index(items)


def parse_inci_text(raw_text: str) -> list[str]:
    """Ham INCI metnini temizler, böler, parantez notlarını siler ve sırayı koruyarak tekilleştirir."""
    cleaned = clean_text(raw_text, MAX_INCI_LEN)
    if not cleaned:
        return []

    cleaned = _PREFIX_RE.sub("", cleaned, count=1)

    seen: set[str] = set()
    parsed: list[str] = []
    for part in _SPLIT_RE.split(cleaned):
        # Parantez içi açıklamaları (ör. % oranları veya alternatif adlar) temizle
        without_parens = _PAREN_RE.sub("", part)
        token = _normalize_term(without_parens)
        if not token or token in seen:
            continue
        seen.add(token)
        parsed.append(token)
    return parsed


def _extract_profile_allergens(profile: dict[str, Any] | None) -> list[str]:
    """Kullanıcı profilinden tüm alerjen adlarını tekilleştirerek çıkarır."""
    if not isinstance(profile, dict):
        return []

    raw_allergens: list[str] = []
    if isinstance(profile.get("all_allergies"), list):
        raw_allergens.extend(str(a) for a in profile["all_allergies"])
    else:
        if isinstance(profile.get("allergies"), list):
            raw_allergens.extend(str(a) for a in profile["allergies"])
        custom = profile.get("custom_allergy")
        if isinstance(custom, str) and custom.strip():
            raw_allergens.append(custom)

    seen: set[str] = set()
    result: list[str] = []
    for allergen in raw_allergens:
        norm = _normalize_term(allergen)
        if norm and norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def _score_label(score: int) -> str:
    """Sayısal uyum skorunu kullanıcı dostu Türkçe etikete çevirir."""
    if score >= 80:
        return "Yüksek Uyum"
    if score >= 60:
        return "Orta Uyum"
    return "Dikkat Gerektirir"


def analyze_ingredients(
    parsed_list: list[str],
    profile: dict[str, Any] | None = None,
    index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Ayrıştırılmış INCI listesini kullanıcı profiliyle karşılaştırıp uyum raporu üretir."""
    lookup = index if index is not None else get_default_index()

    matched: list[dict[str, Any]] = []
    matched_by_name: dict[str, dict[str, Any]] = {}
    unknown: list[str] = []
    raw_tokens_norm: set[str] = set()

    for raw_token in parsed_list:
        token = _normalize_term(str(raw_token))
        if not token:
            continue
        raw_tokens_norm.add(token)
        item = lookup.get(token)
        if item is None:
            if token not in unknown:
                unknown.append(token)
            continue
        canonical = _normalize_term(str(item["name"]))
        if canonical not in matched_by_name:
            matched_by_name[canonical] = item
            matched.append(item)

    # Uyum skoru hesabı: 70 taban + faydalı (+5, max +20) - yüksek risk (15) - orta risk (7)
    beneficial: list[dict[str, Any]] = []
    caution_items: list[dict[str, Any]] = []
    high_risk_count = 0
    medium_risk_count = 0

    for item in matched:
        risk = item.get("irritation_risk", "düşük")
        if risk == "yüksek":
            high_risk_count += 1
            caution_items.append(item)
        elif risk == "orta":
            medium_risk_count += 1
            caution_items.append(item)
        else:
            beneficial.append(item)

    if not matched and not unknown:
        score = 0
        beneficial_bonus = 0
        high_risk_penalty = 0
        medium_risk_penalty = 0
    else:
        beneficial_bonus = min(len(beneficial) * 5, 20)
        high_risk_penalty = high_risk_count * 15
        medium_risk_penalty = medium_risk_count * 7
        raw_score = 70 + beneficial_bonus - high_risk_penalty - medium_risk_penalty
        score = max(0, min(100, raw_score))

    # Alerjen çakışması kontrolü
    allergen_alerts: list[dict[str, str]] = []
    seen_alert_pairs: set[tuple[str, str]] = set()
    for allergen in _extract_profile_allergens(profile):
        targets = set(ALLERGY_CANONICAL_MAP.get(allergen, ()))
        targets.add(allergen)

        # Takma ad üzerinden de kanonik bileşen adına ulaş
        if allergen in lookup:
            targets.add(_normalize_term(str(lookup[allergen]["name"])))

        for target in sorted(targets):
            if target in matched_by_name:
                pair = (allergen, target)
                if pair not in seen_alert_pairs:
                    seen_alert_pairs.add(pair)
                    allergen_alerts.append(
                        {
                            "allergen": allergen,
                            "ingredient": matched_by_name[target]["name"],
                            "message": (
                                f"Profilinizdeki '{allergen}' hassasiyetiyle eşleşen "
                                f"bileşen bulundu: {matched_by_name[target]['name']}."
                            ),
                        }
                    )
            elif target in raw_tokens_norm:
                pair = (allergen, target)
                if pair not in seen_alert_pairs:
                    seen_alert_pairs.add(pair)
                    allergen_alerts.append(
                        {
                            "allergen": allergen,
                            "ingredient": target,
                            "message": (
                                f"Profilinizdeki '{allergen}' hassasiyetiyle eşleşen "
                                f"bileşen bulundu: {target}."
                            ),
                        }
                    )

    # Bileşen etkileşimi kontrolü (avoid_with alanı üzerinden simetrik tekilleştirme)
    interaction_warnings: list[dict[str, Any]] = []
    seen_interactions: set[tuple[str, str]] = set()
    for item in matched:
        name_a = _normalize_term(str(item["name"]))
        for avoid in item.get("avoid_with", []):
            name_b = _normalize_term(str(avoid))
            if name_b in matched_by_name:
                pair = tuple(sorted((name_a, name_b)))
                if pair not in seen_interactions:
                    seen_interactions.add(pair)
                    interaction_warnings.append(
                        {
                            "ingredients": [pair[0], pair[1]],
                            "message": (
                                f"{pair[0]} ve {pair[1]} aynı listede yer alıyor; "
                                "aynı rutinde dikkatli kullanın."
                            ),
                        }
                    )

    # Veri yeterliliği kontrolü: bilinmeyen oranı > %40 ise uyarı üret
    total_count = len(matched) + len(unknown)
    unknown_ratio = (len(unknown) / total_count) if total_count > 0 else 0.0
    insufficient_data = unknown_ratio > 0.40
    data_warning = (
        "Yetersiz veri: listedeki bileşenlerin önemli kısmı sözlükte yok."
        if insufficient_data
        else None
    )

    return {
        "score": score,
        "score_label": _score_label(score),
        "score_breakdown": {
            "base_score": 70 if total_count > 0 else 0,
            "beneficial_count": len(beneficial),
            "beneficial_bonus": beneficial_bonus,
            "high_risk_count": high_risk_count,
            "high_risk_penalty": high_risk_penalty,
            "medium_risk_count": medium_risk_count,
            "medium_risk_penalty": medium_risk_penalty,
            "final_score": score,
        },
        "total_count": total_count,
        "matched_count": len(matched),
        "unknown_count": len(unknown),
        "unknown_ratio": round(unknown_ratio, 4),
        "insufficient_data": insufficient_data,
        "data_warning": data_warning,
        "allergen_alerts": allergen_alerts,
        "interaction_warnings": interaction_warnings,
        "matched": matched,
        "beneficial": beneficial,
        "caution_items": caution_items,
        "unknown": unknown,
    }
