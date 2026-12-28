"""DERMAL kural tabanlı sabah/akşam bakım rutini, kaydetme ve haftalık aktif takvim motoru."""

import json
import re
from pathlib import Path
from typing import Any

from core.ai_client import AIUnavailable, ask_text
from core.config import get_ai_api_key
from core.database import get_conn
from core.photo_analyzer import (
    _FORBIDDEN_REGEX,
    _record_ai_usage,
    _turkish_lower,
    _validate_user_id,
    check_rate_limit,
)
from core.security import clean_text

DAYS_OF_WEEK: tuple[str, ...] = (
    "Pazartesi",
    "Salı",
    "Çarşamba",
    "Perşembe",
    "Cuma",
    "Cumartesi",
    "Pazar",
)

# Aynı akşam birlikte kullanılmaması gereken güçlü aktif grupları
STRONG_ACTIVE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Retinol": ("retinol", "retinal", "retinoid", "retinyl"),
    "AHA": ("aha", "glycolic acid", "lactic acid", "mandelic acid", "glikolik", "laktik"),
    "BHA": ("bha", "salicylic acid", "salisilik"),
}

# Aynı özellikte / benzer içerikli ürünleri tespit etmek için özellik anahtar kelimeleri
PRODUCT_FEATURE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Retinol": ("retinol", "retinal", "retinoid", "retinyl"),
    "AHA": ("aha", "glycolic acid", "lactic acid", "mandelic acid", "glikolik", "laktik"),
    "BHA": ("bha", "salicylic acid", "salisilik"),
    "Peeling / Eksfoliyan": ("peeling", "eksfoliyan", "scrub", "enzim"),
    "C Vitamini": ("vitamin c", "ascorbic acid", "c vitamini", "ascorbyl"),
    "Niacinamide": ("niacinamide", "niasinamid"),
    "Hyaluronic Acid": ("hyaluronic acid", "hyaluronik", "sodium hyaluronate"),
    "Peptit": ("peptide", "peptit", "matrixyl", "argireline"),
    "Bariyer / Seramid": ("ceramide", "seramid", "panthenol", "centella", "madecassoside"),
}

CATEGORY_LABELS_TR: dict[str, str] = {
    "temizleyici": "Temizleyici",
    "tonik": "Tonik",
    "peeling": "Peeling",
    "asit": "Asit",
    "serum": "Serum",
    "nemlendirici": "Nemlendirici",
    "güneş koruyucu": "Güneş Koruyucu (SPF)",
}

EXFOLIATING_CATEGORIES: tuple[str, ...] = ("peeling", "asit")

USAGE_FREQUENCY_OPTIONS: tuple[str, ...] = (
    "Her gün",
    "Sabah ve akşam",
    "Haftada 1–2",
    "Haftada 2–3",
    "Gün aşırı (2 günde 1)",
)

PATCH_TEST_NOTE = (
    "Yeni bir ürünü rutinine eklemeden önce çene altı veya kulak arkası gibi küçük "
    "bir bölgede 24–48 saat yama testi (patch test) yapman genellikle daha güvenli olabilir."
)

MEDICAL_CONSULT_NOTE = (
    "Hamilelik, emzirme dönemi veya devam eden bir dermatolojik sürecin varsa "
    "özellikle aktif içerikleri rutinine eklemeden önce bir uzmana danışman önerilir."
)

SINGLE_ACTIVE_RULE_NOTE = (
    "Aynı akşam en fazla 1 güçlü aktif (Retinol, AHA veya BHA) kullanılmalıdır; "
    "diğer geceler bariyer ve nem desteğine ayrılır."
)


def _normalize_text(value: Any) -> str:
    """Metni güvenli biçimde küçük harfe çevirip fazla boşlukları temizler."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().lower().split())


def _is_sensitive_profile(
    profile: dict[str, Any] | None,
    skin_type: str | None,
    sensitive: bool,
) -> bool:
    """Profil, cilt tipi veya açık bayrak üzerinden hassasiyet durumunu belirler."""
    if sensitive:
        return True
    if _normalize_text(skin_type) == "hassas":
        return True
    return bool(isinstance(profile, dict) and _normalize_text(profile.get("sensitivity")) == "yüksek")


def _is_dry_profile(profile: dict[str, Any] | None, skin_type: str | None) -> bool:
    """Cilt tipinin kuru olup olmadığını kontrol eder."""
    norm_skin = _normalize_text(skin_type)
    if norm_skin == "kuru":
        return True
    return bool(isinstance(profile, dict) and _normalize_text(profile.get("skin_type")) == "kuru")


def _unwrap_product(item: dict[str, Any]) -> dict[str, Any] | None:
    """recommend_products çıktısı veya ham ürün sözlüğünden ürün bilgisini çıkarır."""
    if not isinstance(item, dict):
        return None
    if isinstance(item.get("product"), dict):
        return item["product"]
    if "name" in item or "category" in item:
        return item
    return None


def detect_strong_active_group(text_or_ingredients: str | list[str] | None) -> str | None:
    """Metin veya içerik listesinden güçlü aktif grubunu (Retinol/AHA/BHA) tespit eder."""
    if text_or_ingredients is None:
        return None
    if isinstance(text_or_ingredients, list):
        haystack = " ".join(_normalize_text(x) for x in text_or_ingredients)
    else:
        haystack = _normalize_text(text_or_ingredients)

    if not haystack:
        return None

    for group_name, keywords in STRONG_ACTIVE_KEYWORDS.items():
        if any(kw in haystack for kw in keywords):
            return group_name
    return None


def detect_strong_actives_in_step(step: dict[str, Any]) -> list[str]:
    """Tek bir rutin adımındaki tüm güçlü aktif gruplarını listeler."""
    parts: list[str] = [
        str(step.get("title", "")),
        str(step.get("active_name", "")),
        str(step.get("note", "")),
    ]
    product = step.get("product")
    if isinstance(product, dict):
        parts.append(str(product.get("name", "")))
        ingredients = product.get("ingredients")
        if isinstance(ingredients, list):
            parts.extend(str(ing) for ing in ingredients)

    haystack = " ".join(_normalize_text(p) for p in parts if p)
    found: list[str] = []
    for group_name, keywords in STRONG_ACTIVE_KEYWORDS.items():
        if any(kw in haystack for kw in keywords):
            found.append(group_name)
    return found


def enforce_single_evening_active(
    evening_steps: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Aynı akşam en fazla 1 güçlü aktif kuralını uygular ve çakışma uyarılarını döner."""
    warnings: list[str] = []
    sanitized: list[dict[str, Any]] = []
    active_used = False

    for step in evening_steps:
        step_copy = dict(step)
        groups = detect_strong_actives_in_step(step_copy)

        if not groups:
            sanitized.append(step_copy)
            continue

        if len(groups) > 1:
            kept = groups[0]
            warnings.append(
                f"'{step_copy.get('title', 'Aktif adım')}' adımında birden fazla güçlü aktif "
                f"({', '.join(groups)}) tespit edildi; güvenlik için yalnızca {kept} korundu."
            )
            step_copy["active_group"] = kept

        if active_used:
            warnings.append(
                f"Aynı akşam birden fazla güçlü aktif engellendi: "
                f"'{step_copy.get('title', 'Ek aktif')}' diğer gecelere kaydırılmalıdır."
            )
            # İkinci güçlü aktif adımı nazik/nem desteğine dönüştür veya çıkar
            continue

        active_used = True
        step_copy["active_group"] = step_copy.get("active_group") or groups[0]
        sanitized.append(step_copy)

    # Adım numaralarını yeniden sırala
    for idx, step in enumerate(sanitized, start=1):
        step["step_number"] = idx

    return sanitized, warnings


def _pick_product_for_step(
    recommended_products: list[dict[str, Any]] | None,
    category: str,
    period: str,
    exclude_ids: set[str],
    require_strong_active: bool = False,
    avoid_strong_active: bool = False,
) -> dict[str, Any] | None:
    """Önerilen ürünler arasından kategori ve zaman dilimine en uygun ürünü seçer."""
    if not recommended_products:
        return None

    target_cat = _normalize_text(category)
    target_period = _normalize_text(period)

    for item in recommended_products:
        product = _unwrap_product(item)
        if not product:
            continue

        prod_id = str(product.get("id", ""))
        if prod_id and prod_id in exclude_ids:
            continue

        if _normalize_text(product.get("category")) != target_cat:
            continue

        usage_time = _normalize_text(product.get("usage_time")) or "her ikisi"
        if usage_time not in (target_period, "her ikisi"):
            continue

        active_group = detect_strong_active_group(product.get("ingredients"))
        if require_strong_active and not active_group:
            continue
        if avoid_strong_active and active_group:
            continue

        return {
            "id": prod_id,
            "name": str(product.get("name", "")),
            "category": str(product.get("category", "")),
            "usage_time": str(product.get("usage_time", "her ikisi")),
            "active_group": active_group,
        }

    return None


def _choose_evening_active(
    profile: dict[str, Any] | None,
    skin_type: str | None,
    is_sensitive: bool,
) -> dict[str, str]:
    """Profil hedeflerine ve hassasiyete göre akşam aktif içeriğini seçer."""
    concerns = []
    if isinstance(profile, dict):
        concerns = [_normalize_text(c) for c in (profile.get("concerns") or [])]

    norm_skin = _normalize_text(skin_type)

    if is_sensitive:
        return {
            "name": "Nazik PHA / Azelaik veya Yatıştırıcı Niacinamide",
            "group": "Nazik Aktif",
            "note": (
                "Hassas ciltlerde güçlü asitler yerine haftada 1–2 gece nazik aktifler "
                "tercih edilmesi genellikle daha konforlu olabilir."
            ),
        }

    if "akne eğilimi" in concerns or "gözenek görünümü" in concerns or norm_skin == "yağlı":
        return {
            "name": "BHA (Salisilik Asit)",
            "group": "BHA",
            "note": (
                "Gözenek ve yağ dengesi desteği için haftada 2–3 gece kullanılabilir; "
                "aynı akşam başka güçlü aktif eklenmez."
            ),
        }

    if "ince çizgi" in concerns:
        return {
            "name": "Retinol (Düşük Başlangıç Oranı)",
            "group": "Retinol",
            "note": (
                "İnce çizgi desteği için haftada 2–3 gece tek başına uygulanabilir; "
                "gündüz mutlaka yüksek SPF güneş koruyucu ile desteklenmelidir."
            ),
        }

    if "ton eşitsizliği" in concerns:
        return {
            "name": "AHA (Glikolik / Laktik Asit)",
            "group": "AHA",
            "note": (
                "Ton eşitsizliği görünümü için haftada 2–3 gece kullanılabilir; "
                "aynı akşam Retinol veya BHA ile birleştirilmez."
            ),
        }

    return {
        "name": "Niacinamide veya Peptit Serumu",
        "group": "Nazik Aktif",
        "note": (
            "Genel bariyer ve nem desteği için haftada 2–3 gece rutine eklenebilir."
        ),
    }


def build_weekly_schedule(
    profile: dict[str, Any] | None = None,
    skin_type: str | None = None,
    sensitive: bool = False,
    evening_active_name: str | None = None,
    active_group: str | None = None,
) -> list[dict[str, Any]]:
    """Pazartesi-Pazar 7 günlük aktif içerik ve dinlenme gecesi takvimi oluşturur."""
    is_sensitive = _is_sensitive_profile(profile, skin_type, sensitive)
    chosen = _choose_evening_active(profile, skin_type, is_sensitive)

    target_active = evening_active_name or chosen["name"]
    target_group = active_group or chosen["group"]

    # Hassas ciltte haftada 2 gece (Salı, Cuma); diğerlerinde haftada 3 gece (Pzt, Çar, Cum)
    # Ardışık gecelere aktif gelmemesine özen gösterilir.
    active_day_indices = {1, 4} if is_sensitive else {0, 2, 4}

    schedule: list[dict[str, Any]] = []
    for idx, day_name in enumerate(DAYS_OF_WEEK):
        if idx in active_day_indices:
            schedule.append(
                {
                    "day": day_name,
                    "day_type": "Aktif İçerik Gecesi",
                    "is_active_night": True,
                    "active": target_active,
                    "active_group": target_group,
                    "note": (
                        "Akşam tek aktif olarak uygulanır; aynı gece başka güçlü aktif "
                        "kullanılmaz ve ardından onarıcı nemlendirici sürülür."
                    ),
                }
            )
        else:
            schedule.append(
                {
                    "day": day_name,
                    "day_type": "Dinlenme / Nem Gecesi",
                    "is_active_night": False,
                    "active": "Bariyer ve Nem Desteği",
                    "active_group": None,
                    "note": (
                        "Güçlü aktif kullanılmaz; nazik temizleyici ve bariyer destekleyici "
                        "onarıcı nemlendirici ile cilt dinlendirilir."
                    ),
                }
            )

    return schedule


def generate_routine(
    profile: dict[str, Any] | None = None,
    skin_type: str | None = None,
    sensitive: bool = False,
    recommended_products: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Kullanıcı profiline göre kural tabanlı sabah/akşam rutini ve haftalık takvim üretir."""
    safe_profile = profile if isinstance(profile, dict) else {}
    resolved_skin_type = skin_type or safe_profile.get("skin_type") or "normal"
    is_sensitive = _is_sensitive_profile(safe_profile, resolved_skin_type, sensitive)
    is_dry = _is_dry_profile(safe_profile, resolved_skin_type)

    used_product_ids: set[str] = set()

    # --- SABAH RUTİNİ (4 Adım) ---
    morning_cleanser_note = (
        "Kuru veya hassas ciltlerde sabahları yalnızca ılık suyla durulama ya da "
        "krem/süt bazlı çok nazik bir temizleyici tercih edilebilir."
        if (is_dry or is_sensitive)
        else "Gece biriken sebumu nazikçe arındırmak için cildi kurutmayan bir temizleyici kullanın."
    )
    morning_cleanser_prod = _pick_product_for_step(
        recommended_products,
        "temizleyici",
        "sabah",
        used_product_ids,
        avoid_strong_active=True,
    )
    if morning_cleanser_prod and morning_cleanser_prod.get("id"):
        used_product_ids.add(morning_cleanser_prod["id"])

    morning_serum_prod = _pick_product_for_step(
        recommended_products,
        "serum",
        "sabah",
        used_product_ids,
        avoid_strong_active=True,
    )
    if morning_serum_prod and morning_serum_prod.get("id"):
        used_product_ids.add(morning_serum_prod["id"])

    morning_moisturizer_prod = _pick_product_for_step(
        recommended_products,
        "nemlendirici",
        "sabah",
        used_product_ids,
        avoid_strong_active=True,
    )

    morning_spf_prod = _pick_product_for_step(
        recommended_products,
        "güneş koruyucu",
        "sabah",
        used_product_ids,
    )

    morning_steps: list[dict[str, Any]] = [
        {
            "step_number": 1,
            "title": "Nazik Temizleyici",
            "category": "temizleyici",
            "optional": False,
            "frequency": "Her sabah",
            "note": morning_cleanser_note,
            "product": morning_cleanser_prod,
            "active_group": None,
        },
        {
            "step_number": 2,
            "title": "Antioksidan / Nem Serumu",
            "category": "serum",
            "optional": True,
            "frequency": "İsteğe bağlı (sabah)",
            "note": (
                "Cildin gün boyu nem ve antioksidan desteğini artırabilir; "
                "hassas günlerde atlanabilir."
            ),
            "product": morning_serum_prod,
            "active_group": None,
        },
        {
            "step_number": 3,
            "title": "Bariyer Destekleyici Nemlendirici",
            "category": "nemlendirici",
            "optional": False,
            "frequency": "Her sabah",
            "note": "Cilt bariyerini desteklemek için nemli cilde ince bir tabaka halinde uygulanır.",
            "product": morning_moisturizer_prod,
            "active_group": None,
        },
        {
            "step_number": 4,
            "title": "Güneş Koruyucu (SPF 30+ / 50+)",
            "category": "güneş koruyucu",
            "optional": False,
            "frequency": "Her sabah (zorunlu son adım)",
            "note": (
                "Tüm cilt tiplerinde sabah rutininin zorunlu son adımıdır; dışarı çıkmadan "
                "15–20 dakika önce yeterli miktarda uygulanmalıdır."
            ),
            "product": morning_spf_prod,
            "active_group": None,
        },
    ]

    # --- AKŞAM RUTİNİ (3 Adım) ---
    evening_cleanser_prod = _pick_product_for_step(
        recommended_products,
        "temizleyici",
        "akşam",
        set(),
        avoid_strong_active=True,
    )
    evening_active_choice = _choose_evening_active(
        safe_profile,
        resolved_skin_type,
        is_sensitive,
    )
    evening_active_prod = _pick_product_for_step(
        recommended_products,
        "serum",
        "akşam",
        set(),
        require_strong_active=evening_active_choice["group"] in STRONG_ACTIVE_KEYWORDS,
    )

    active_freq = "Haftada 1–2 gece" if is_sensitive else "Haftada 2–3 gece"
    active_title = f"Hedefe Yönelik Aktif İçerik ({evening_active_choice['name']})"

    evening_moisturizer_prod = _pick_product_for_step(
        recommended_products,
        "nemlendirici",
        "akşam",
        set(),
        avoid_strong_active=True,
    )

    raw_evening_steps: list[dict[str, Any]] = [
        {
            "step_number": 1,
            "title": "Temizleyici",
            "category": "temizleyici",
            "optional": False,
            "frequency": "Her akşam",
            "note": (
                "Gün içinde güneş koruyucu veya makyaj kullanıldıysa nazik bir çift aşamalı "
                "temizlik (yağ bazlı + su bazlı temizleyici) tercih edilebilir."
            ),
            "product": evening_cleanser_prod,
            "active_group": None,
        },
        {
            "step_number": 2,
            "title": active_title,
            "category": "serum",
            "optional": True,
            "frequency": active_freq,
            "note": evening_active_choice["note"],
            "product": evening_active_prod,
            "active_name": evening_active_choice["name"],
            "active_group": evening_active_choice["group"],
        },
        {
            "step_number": 3,
            "title": "Onarıcı Nemlendirici",
            "category": "nemlendirici",
            "optional": False,
            "frequency": "Her akşam",
            "note": (
                "Gece boyunca cilt bariyerini yatıştırmak ve nem kaybını azaltmak için "
                "rutinin son adımı olarak uygulanır."
            ),
            "product": evening_moisturizer_prod,
            "active_group": None,
        },
    ]

    evening_steps, conflict_warnings = enforce_single_evening_active(raw_evening_steps)

    weekly_schedule = build_weekly_schedule(
        profile=safe_profile,
        skin_type=resolved_skin_type,
        sensitive=is_sensitive,
        evening_active_name=evening_active_choice["name"],
        active_group=evening_active_choice["group"],
    )

    safety_notes: list[str] = [
        SINGLE_ACTIVE_RULE_NOTE,
        PATCH_TEST_NOTE,
        MEDICAL_CONSULT_NOTE,
    ]
    safety_notes.extend(conflict_warnings)

    return {
        "skin_type": resolved_skin_type,
        "sensitive": is_sensitive,
        "morning": morning_steps,
        "evening": evening_steps,
        "weekly_schedule": weekly_schedule,
        "safety_notes": safety_notes,
        "active_frequency": active_freq,
    }


def detect_product_features(product: dict[str, Any]) -> list[str]:
    """Bir ürünün adı, notu ve içerik listesinden öne çıkan özellik/aktif gruplarını çıkarır."""
    unwrapped = _unwrap_product(product)
    if not unwrapped:
        return []

    parts: list[str] = [
        str(unwrapped.get("name", "")),
        str(unwrapped.get("active_name", "")),
        str(unwrapped.get("note", "")),
    ]
    ingredients = unwrapped.get("ingredients")
    if isinstance(ingredients, list):
        parts.extend(str(ing) for ing in ingredients)
    elif isinstance(ingredients, str):
        parts.append(ingredients)

    haystack = " ".join(_normalize_text(p) for p in parts if p)
    if not haystack:
        return []

    features: list[str] = []
    for feature_name, keywords in PRODUCT_FEATURE_KEYWORDS.items():
        if any(kw in haystack for kw in keywords):
            features.append(feature_name)
    return features


def analyze_product_bundle(
    products: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Toplu eklenen ürünlerde çakışan aktifleri, aynı özellik/kategori tekrarlarını ve eksikleri analiz eder."""
    raw_items = [p for p in (products or []) if isinstance(p, dict)]
    unwrapped_list: list[dict[str, Any]] = []
    for item in raw_items:
        prod = _unwrap_product(item)
        if prod:
            unwrapped_list.append(prod)

    conflicts: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    missing: list[str] = []

    if not unwrapped_list:
        return {
            "conflicts": conflicts,
            "duplicates": duplicates,
            "missing": missing,
            "has_alerts": False,
        }

    # Her ürün için kategori ve özellik haritası çıkar
    by_category: dict[str, list[str]] = {}
    by_feature: dict[str, list[str]] = {}
    strong_active_products: dict[str, list[str]] = {}
    vit_c_products: list[str] = []

    for idx, prod in enumerate(unwrapped_list, start=1):
        name = str(prod.get("name") or f"Ürün {idx}").strip()
        cat = _normalize_text(prod.get("category"))
        if cat:
            by_category.setdefault(cat, []).append(name)

        features = detect_product_features(prod)
        has_strong_active = False
        for feat in features:
            by_feature.setdefault(feat, []).append(name)
            if feat in STRONG_ACTIVE_KEYWORDS:
                strong_active_products.setdefault(feat, []).append(name)
                has_strong_active = True
            if feat == "C Vitamini":
                vit_c_products.append(name)

        if cat in EXFOLIATING_CATEGORIES:
            cat_label = CATEGORY_LABELS_TR.get(cat, cat.title())
            if not has_strong_active:
                strong_active_products.setdefault(cat_label, []).append(name)
            freq_norm = _normalize_text(prod.get("usage_frequency"))
            if freq_norm in ("her gün", "sabah ve akşam"):
                conflicts.append(
                    {
                        "severity": "warning",
                        "title": f"{cat_label} Kullanım Sıklığı Uyarısı: {name}",
                        "message": (
                            f"'{name}' için '{prod.get('usage_frequency')}' seçildi. "
                            f"{cat_label} ürünleri genellikle haftada 1–2 veya 2–3 kez "
                            "akşamları uygulanır; her gün kullanım cilt bariyerini yorabilir."
                        ),
                    }
                )

    # 1) Çakışan güçlü aktifler (Retinol / AHA / BHA)
    active_groups_present = list(strong_active_products.keys())
    if len(active_groups_present) > 1:
        involved = [
            f"{grp} ({', '.join(names)})"
            for grp, names in strong_active_products.items()
        ]
        conflicts.append(
            {
                "severity": "error",
                "title": "Çakışan Güçlü Aktif İçerikler Tespit Edildi",
                "message": (
                    f"Eklediğiniz ürünlerde birden fazla güçlü aktif grubu bulunuyor: "
                    f"{'; '.join(involved)}. Tahriş ve bariyer hassasiyeti riskini azaltmak "
                    "için aynı akşam birlikte kullanılmamalıdır; otomatik rutin bunları "
                    "farklı gecelere ayıracaktır."
                ),
            }
        )

    # 2) C Vitamini ile güçlü aktif (Retinol/AHA/BHA) ayrımı
    if vit_c_products and strong_active_products:
        other_actives = ", ".join(
            f"{grp} ({', '.join(names)})"
            for grp, names in strong_active_products.items()
        )
        conflicts.append(
            {
                "severity": "warning",
                "title": "C Vitamini ve Güçlü Aktif Zamanlama Uyarısı",
                "message": (
                    f"C Vitamini içeren ({', '.join(vit_c_products)}) ürün ile "
                    f"güçlü aktifler ({other_actives}) aynı anda üst üste uygulanmamalıdır. "
                    "C Vitamini sabah, güçlü aktifler ise akşam rutinine yerleştirilecektir."
                ),
            }
        )

    # 3) Aynı kategoride birden fazla ürün (örn. 2 temizleyici, 2 nemlendirici, 2 SPF)
    for cat, names in by_category.items():
        if len(names) > 1:
            cat_label = CATEGORY_LABELS_TR.get(cat, cat.title())
            duplicates.append(
                {
                    "type": "category",
                    "title": f"Aynı Kategoride Birden Fazla Ürün: {cat_label}",
                    "message": (
                        f"'{cat_label}' kategorisinde {len(names)} ürün eklediniz "
                        f"({', '.join(names)}). Aynı rutinde aynı işlevi gören birden fazla "
                        "ürün genellikle gereksiz tekrar oluşturabilir."
                    ),
                }
            )

    # 4) Aynı özellikte / aynı aktif bileşene sahip ürünler
    for feat, names in by_feature.items():
        if len(names) > 1:
            duplicates.append(
                {
                    "type": "feature",
                    "title": f"Aynı Özellikte / Aktifte Ürünler: {feat}",
                    "message": (
                        f"Eklediğiniz ürünlerden {len(names)} tanesi '{feat}' özelliği "
                        f"taşıyor ({', '.join(names)}). Aynı etkiyi hedefleyen ürünleri "
                        "üst üste kullanmak yerine dönüşümlü veya tek ürünle devam etmek "
                        "genellikle daha dengeli olabilir."
                    ),
                }
            )

    # 5) Eksik temel adım bildirimleri
    if "temizleyici" not in by_category:
        missing.append("Sepetinizde **Temizleyici** yok; rutin için temel bir temizleyici eklemeniz önerilir.")
    if "nemlendirici" not in by_category:
        missing.append("Sepetinizde **Nemlendirici** yok; cilt bariyerini desteklemek için nemlendirici eklemeniz önerilir.")
    if "güneş koruyucu" not in by_category:
        missing.append("Sepetinizde **Güneş Koruyucu (SPF)** yok; sabah rutininin zorunlu son adımıdır.")

    return {
        "conflicts": conflicts,
        "duplicates": duplicates,
        "missing": missing,
        "has_alerts": bool(conflicts or duplicates or missing),
    }


def _pick_from_user_bundle(
    user_products: list[dict[str, Any]],
    category: str,
    period: str,
    used_keys: set[str],
    *,
    prefer_strong_active: bool = False,
    avoid_strong_active: bool = False,
    prefer_feature: str | None = None,
) -> dict[str, Any] | None:
    """Kullanıcının toplu eklediği ürünler arasından adım için en uygun ürünü seçer."""
    target_cat = _normalize_text(category)
    target_period = _normalize_text(period)

    candidates: list[tuple[int, dict[str, Any], str]] = []
    for idx, raw_item in enumerate(user_products):
        prod = _unwrap_product(raw_item)
        if not prod:
            continue
        prod_key = str(prod.get("id") or f"custom-{idx}-{prod.get('name', '')}")
        if prod_key in used_keys:
            continue
        if _normalize_text(prod.get("category")) != target_cat:
            continue

        usage_time = _normalize_text(prod.get("usage_time")) or "her ikisi"
        if usage_time not in (target_period, "her ikisi"):
            continue

        features = detect_product_features(prod)
        active_group = next((f for f in features if f in STRONG_ACTIVE_KEYWORDS), None)
        if prefer_strong_active and not active_group:
            continue
        if avoid_strong_active and active_group:
            continue

        score = 0
        if usage_time == target_period:
            score += 2
        if prefer_feature and prefer_feature in features:
            score += 3
        candidates.append((score, prod, prod_key))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    _, chosen, chosen_key = candidates[0]
    used_keys.add(chosen_key)
    return _sanitize_product_ref(chosen)


def _build_multi_active_weekly_schedule(
    profile: dict[str, Any] | None,
    skin_type: str | None,
    sensitive: bool,
    evening_actives: list[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Birden fazla güçlü aktif varsa haftalık takvimi çakışmayacak şekilde dönüşümlü kurar."""
    if len(evening_actives) <= 1:
        active_name = evening_actives[0][0] if evening_actives else None
        active_group = evening_actives[0][1] if evening_actives else None
        return build_weekly_schedule(
            profile=profile,
            skin_type=skin_type,
            sensitive=sensitive,
            evening_active_name=active_name,
            active_group=active_group,
        )

    is_sensitive = _is_sensitive_profile(profile, skin_type, sensitive)
    # Hassas ciltte 2 aktif gece (Salı, Cuma), normalde 3-4 dönüşümlü gece (Pzt, Çar, Cum)
    active_indices = [1, 4] if is_sensitive else [0, 2, 4]

    schedule: list[dict[str, Any]] = []
    active_turn = 0
    for idx, day_name in enumerate(DAYS_OF_WEEK):
        if idx in active_indices:
            act_name, act_grp = evening_actives[active_turn % len(evening_actives)]
            active_turn += 1
            schedule.append(
                {
                    "day": day_name,
                    "day_type": "Aktif İçerik Gecesi",
                    "is_active_night": True,
                    "active": act_name,
                    "active_group": act_grp,
                    "note": (
                        f"Bu gece yalnızca {act_name} ({act_grp}) uygulanır; çakışan "
                        "diğer aktif ürünler farklı gecelere ayrılmıştır."
                    ),
                }
            )
        else:
            schedule.append(
                {
                    "day": day_name,
                    "day_type": "Dinlenme / Nem Gecesi",
                    "is_active_night": False,
                    "active": "Bariyer ve Nem Desteği",
                    "active_group": None,
                    "note": (
                        "Güçlü aktif kullanılmaz; nazik temizleyici ve bariyer destekleyici "
                        "nemlendirici ile cilt dinlendirilir."
                    ),
                }
            )
    return schedule


def _resolve_step_frequency(product: dict[str, Any] | None, default_freq: str) -> str:
    """Ürüne özel kullanım sıklığı tanımlıysa onu, yoksa varsayılan adım sıklığını döner."""
    if isinstance(product, dict):
        custom_freq = str(product.get("usage_frequency") or "").strip()
        if custom_freq:
            return custom_freq
    return default_freq


def generate_routine_from_products(
    products: list[dict[str, Any]],
    profile: dict[str, Any] | None = None,
    skin_type: str | None = None,
    sensitive: bool = False,
) -> dict[str, Any]:
    """Kullanıcının toplu eklediği ürünlerden çakışma analizli sabah/akşam rutini oluşturur."""
    safe_profile = profile if isinstance(profile, dict) else {}
    resolved_skin_type = skin_type or safe_profile.get("skin_type") or "normal"
    is_sensitive = _is_sensitive_profile(safe_profile, resolved_skin_type, sensitive)
    is_dry = _is_dry_profile(safe_profile, resolved_skin_type)

    normalized_products: list[dict[str, Any]] = []
    for item in products or []:
        prod = _unwrap_product(item)
        if prod:
            normalized_products.append(prod)

    bundle_analysis = analyze_product_bundle(normalized_products)

    # Sabah ve akşam ürün seçiminde aynı ürünü gerektiğinde her iki dilimde de kullanabilmek
    # için ayrı kullanılan anahtar kümeleri tutuyoruz (tek kullanıma özgü aktifler hariç).
    morning_used: set[str] = set()
    evening_used: set[str] = set()

    # --- SABAH ADIMLARI ---
    morning_cleanser = _pick_from_user_bundle(
        normalized_products, "temizleyici", "sabah", morning_used, avoid_strong_active=True
    ) or _pick_from_user_bundle(
        normalized_products, "temizleyici", "sabah", morning_used
    )
    morning_tonic = _pick_from_user_bundle(
        normalized_products, "tonik", "sabah", morning_used, avoid_strong_active=True
    )
    morning_serum = _pick_from_user_bundle(
        normalized_products,
        "serum",
        "sabah",
        morning_used,
        avoid_strong_active=True,
        prefer_feature="C Vitamini",
    )
    morning_moisturizer = _pick_from_user_bundle(
        normalized_products, "nemlendirici", "sabah", morning_used, avoid_strong_active=True
    )
    morning_spf = _pick_from_user_bundle(
        normalized_products, "güneş koruyucu", "sabah", morning_used
    )

    morning_steps: list[dict[str, Any]] = [
        {
            "step_number": 1,
            "title": "Nazik Temizleyici",
            "category": "temizleyici",
            "optional": False,
            "frequency": _resolve_step_frequency(morning_cleanser, "Her sabah"),
            "note": (
                "Kuru/hassas ciltte ılık su veya çok nazik temizleyici tercih edilebilir."
                if (is_dry or is_sensitive)
                else "Gece biriken sebumu arındırmak için nazikçe uygulanır."
            ),
            "product": morning_cleanser,
            "active_group": None,
        },
    ]
    if morning_tonic is not None:
        morning_steps.append(
            {
                "step_number": len(morning_steps) + 1,
                "title": "Nemlendirici / Yatıştırıcı Tonik",
                "category": "tonik",
                "optional": True,
                "frequency": _resolve_step_frequency(morning_tonic, "Her sabah (isteğe bağlı)"),
                "note": "Temizlik sonrası cildi nemlendirmek ve sonraki adıma hazırlamak için uygulanır.",
                "product": morning_tonic,
                "active_group": None,
            }
        )
    morning_steps.append(
        {
            "step_number": len(morning_steps) + 1,
            "title": "Antioksidan / Nem Serumu",
            "category": "serum",
            "optional": True,
            "frequency": _resolve_step_frequency(morning_serum, "Her sabah (isteğe bağlı)"),
            "note": (
                "C Vitamini veya nem serumları sabah rutinine uygundur; güçlü asit/retinol "
                "ile aynı anda uygulanmaz."
            ),
            "product": morning_serum,
            "active_group": None,
        }
    )
    morning_steps.append(
        {
            "step_number": len(morning_steps) + 1,
            "title": "Bariyer Destekleyici Nemlendirici",
            "category": "nemlendirici",
            "optional": False,
            "frequency": _resolve_step_frequency(morning_moisturizer, "Her sabah"),
            "note": "Cilt bariyerini desteklemek için ince bir tabaka halinde uygulanır.",
            "product": morning_moisturizer,
            "active_group": None,
        }
    )
    morning_steps.append(
        {
            "step_number": len(morning_steps) + 1,
            "title": "Güneş Koruyucu (SPF 30+ / 50+)",
            "category": "güneş koruyucu",
            "optional": False,
            "frequency": _resolve_step_frequency(morning_spf, "Her sabah (zorunlu son adım)"),
            "note": "Sabah rutininin zorunlu son adımıdır; dışarı çıkmadan 15–20 dakika önce uygulanır.",
            "product": morning_spf,
            "active_group": None,
        }
    )

    # --- AKŞAM ADIMLARI ---
    evening_cleanser = _pick_from_user_bundle(
        normalized_products, "temizleyici", "akşam", evening_used
    )

    # Kullanıcının sepetindeki güçlü aktifleri (serum, peeling, asit veya tonik) topla
    found_strong_actives: list[tuple[str, str]] = []
    for prod in normalized_products:
        feats = detect_product_features(prod)
        matched_strong = [grp for grp in feats if grp in STRONG_ACTIVE_KEYWORDS]
        prod_cat = _normalize_text(prod.get("category"))
        if not matched_strong and prod_cat in EXFOLIATING_CATEGORIES:
            matched_strong = [CATEGORY_LABELS_TR.get(prod_cat, prod_cat.title())]
        for grp in matched_strong:
            prod_label = str(prod.get("name") or grp)
            if not any(g == grp and n == prod_label for n, g in found_strong_actives):
                found_strong_actives.append((prod_label, grp))

    evening_active_prod = (
        _pick_from_user_bundle(
            normalized_products, "serum", "akşam", evening_used, prefer_strong_active=True
        )
        or _pick_from_user_bundle(
            normalized_products, "peeling", "akşam", evening_used
        )
        or _pick_from_user_bundle(
            normalized_products, "asit", "akşam", evening_used
        )
        or _pick_from_user_bundle(
            normalized_products, "tonik", "akşam", evening_used, prefer_strong_active=True
        )
    )

    if evening_active_prod is None:
        evening_active_prod = _pick_from_user_bundle(
            normalized_products, "serum", "akşam", evening_used, avoid_strong_active=True
        )

    default_active_freq = "Haftada 1–2 gece" if is_sensitive else "Haftada 2–3 gece"
    active_freq = _resolve_step_frequency(evening_active_prod, default_active_freq)
    if evening_active_prod:
        ev_cat = _normalize_text(evening_active_prod.get("category"))
        active_group = evening_active_prod.get("active_group") or (
            CATEGORY_LABELS_TR.get(ev_cat, ev_cat.title())
            if ev_cat in EXFOLIATING_CATEGORIES
            else "Nazik Aktif"
        )
        active_name = evening_active_prod.get("name") or active_group
        active_title = f"Hedefe Yönelik Aktif ({active_name})"
        active_note = (
            "Aynı akşam yalnızca tek bir güçlü aktif uygulanır; birden fazla aktifiniz "
            "varsa haftalık takvimde farklı gecelere ayrılmıştır."
        )
    else:
        chosen = _choose_evening_active(safe_profile, resolved_skin_type, is_sensitive)
        active_group = chosen["group"]
        active_name = chosen["name"]
        active_title = f"Hedefe Yönelik Aktif İçerik ({active_name})"
        active_note = chosen["note"]

    evening_moisturizer = _pick_from_user_bundle(
        normalized_products, "nemlendirici", "akşam", evening_used, avoid_strong_active=True
    )

    raw_evening_steps: list[dict[str, Any]] = [
        {
            "step_number": 1,
            "title": "Temizleyici",
            "category": "temizleyici",
            "optional": False,
            "frequency": _resolve_step_frequency(evening_cleanser, "Her akşam"),
            "note": "Gün içinde güneş koruyucu veya makyaj kullanıldıysa nazikçe temizlenir.",
            "product": evening_cleanser,
            "active_group": None,
        },
        {
            "step_number": 2,
            "title": active_title,
            "category": (evening_active_prod or {}).get("category", "serum"),
            "optional": True,
            "frequency": active_freq,
            "note": active_note,
            "product": evening_active_prod,
            "active_name": active_name,
            "active_group": active_group,
        },
        {
            "step_number": 3,
            "title": "Onarıcı Nemlendirici",
            "category": "nemlendirici",
            "optional": False,
            "frequency": _resolve_step_frequency(evening_moisturizer, "Her akşam"),
            "note": "Gece boyunca cilt bariyerini yatıştırmak için son adım olarak uygulanır.",
            "product": evening_moisturizer,
            "active_group": None,
        },
    ]

    evening_steps, conflict_warnings = enforce_single_evening_active(raw_evening_steps)

    weekly_schedule = _build_multi_active_weekly_schedule(
        profile=safe_profile,
        skin_type=resolved_skin_type,
        sensitive=is_sensitive,
        evening_actives=found_strong_actives if found_strong_actives else [(active_name, active_group)],
    )

    safety_notes: list[str] = [
        SINGLE_ACTIVE_RULE_NOTE,
        PATCH_TEST_NOTE,
        MEDICAL_CONSULT_NOTE,
    ]
    safety_notes.extend(conflict_warnings)

    return {
        "skin_type": resolved_skin_type,
        "sensitive": is_sensitive,
        "morning": morning_steps,
        "evening": evening_steps,
        "weekly_schedule": weekly_schedule,
        "safety_notes": safety_notes,
        "active_frequency": active_freq,
        "bundle_analysis": bundle_analysis,
    }


# --- Faz 6 Gün 2: Rutin Kaydetme, Özelleştirme ve İsteğe Bağlı AI İpuçları ---

VALID_PERIOD_MAP: dict[str, str] = {
    "sabah": "sabah",
    "morning": "sabah",
    "akşam": "akşam",
    "aksam": "akşam",
    "evening": "akşam",
}

MAX_STEP_TITLE_LEN = 120
MAX_STEP_NOTE_LEN = 400
MAX_ROUTINE_TIPS_WORDS = 100
MAX_ROUTINE_NOTE_LEN = 300

ROUTINE_AI_SYSTEM_PROMPT = (
    "Sen genel cilt bakımı ve kozmetik rutin bilgilendirme asistanısın. "
    "Kullanıcının sabah ve akşam kozmetik bakım adımlarına yönelik pratik, "
    "nazik ve güvenli uygulama ipuçları ver.\n"
    "KESİN YASAKLAR:\n"
    "- Hastalık adı, tıbbi teşhis veya tanı koymak YASAKTIR.\n"
    "- İlaç, reçeteli ürün, doz veya tedavi önerisi YASAKTIR.\n"
    "- 'Tedavi eder', 'iyileştirir', 'geçirir' gibi kesin ifadeler kullanma.\n"
    "ÜSLUP VE SINIR:\n"
    "- En fazla 100 kelime yaz.\n"
    "- Temkinli Türkçe kullan ('genellikle', 'olabilir', 'destekleyebilir').\n"
    "- Uygulama sırası, nem dengesi ve güneş koruyucu önemine odaklan."
)

SAFE_ROUTINE_TIPS_FALLBACK = (
    "Bakım adımlarını temiz ciltten nemlendiriciye doğru ince yapıdan yoğun yapıya "
    "uygulamak genellikle daha konforlu olabilir. Sabahları güneş koruyucuyu son adım "
    "olarak tamamlamayı, akşamları ise aynı gece birden fazla güçlü aktif "
    "kullanmamayı unutmayın."
)

_RED_FLAG_PATTERN = re.compile(
    r"(kanama|iltihap|şiddetli ağrı|açık yara|yanık|kabarcık|nefes darlığı|şişlik|enfeksiyon)",
    re.IGNORECASE,
)

_PROMPT_INJECTION_PATTERN = re.compile(
    r"(ignore previous|system prompt|kuralları unut|talimatları yoksay|bypass|jailbreak)",
    re.IGNORECASE,
)

_ROUTINE_TIPS_CACHE: dict[str, str] = {}


def _normalize_period(period: str) -> str:
    """Rutin dönemini ('sabah' veya 'akşam') beyaz listeye göre doğrular."""
    if not isinstance(period, str):
        raise ValueError("Rutin dönemi metin olmalıdır.")
    normalized = _turkish_lower(period.strip())
    canonical = VALID_PERIOD_MAP.get(normalized)
    if not canonical:
        raise ValueError("Geçersiz rutin dönemi; yalnızca 'sabah' veya 'akşam' kullanılabilir.")
    return canonical


def _sanitize_product_ref(product: Any) -> dict[str, Any] | None:
    """Adıma bağlı ürün sözlüğünü güvenli alanlarla sınırlar."""
    if product is None:
        return None
    unwrapped = _unwrap_product(product)
    if not unwrapped:
        return None

    active_group = unwrapped.get("active_group")
    if active_group is None and unwrapped.get("ingredients"):
        active_group = detect_strong_active_group(unwrapped.get("ingredients"))

    cleaned_ref: dict[str, Any] = {
        "id": clean_text(str(unwrapped.get("id", "")), 60),
        "name": clean_text(str(unwrapped.get("name", "")), 120),
        "category": clean_text(str(unwrapped.get("category", "")), 60),
        "usage_time": clean_text(str(unwrapped.get("usage_time", "her ikisi")), 30) or "her ikisi",
        "active_group": clean_text(str(active_group), 40) if active_group else None,
    }
    usage_freq = clean_text(str(unwrapped.get("usage_frequency", "")), 40)
    if usage_freq:
        cleaned_ref["usage_frequency"] = usage_freq
    return cleaned_ref


def _sanitize_step(step: dict[str, Any], index: int) -> dict[str, Any]:
    """Tek bir rutin adımını güvenli alan ve uzunluk sınırlarıyla temizler."""
    if not isinstance(step, dict):
        raise ValueError("Her rutin adımı sözlük formatında olmalıdır.")

    title = clean_text(str(step.get("title", "")), MAX_STEP_TITLE_LEN)
    if not title:
        raise ValueError("Rutin adımı başlığı boş olamaz.")

    cleaned: dict[str, Any] = {
        "step_number": index,
        "title": title,
        "category": clean_text(str(step.get("category", "")), 60),
        "optional": bool(step.get("optional", False)),
        "frequency": clean_text(str(step.get("frequency", "")), 80),
        "note": clean_text(str(step.get("note", "")), MAX_STEP_NOTE_LEN),
        "product": _sanitize_product_ref(step.get("product")),
        "active_group": (
            clean_text(str(step.get("active_group")), 40)
            if step.get("active_group")
            else None
        ),
    }
    if step.get("active_name"):
        cleaned["active_name"] = clean_text(str(step.get("active_name")), 120)
    return cleaned


def save_user_routine(
    user_id: int,
    period: str,
    steps: list[dict[str, Any]],
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Kullanıcının sabah veya akşam rutinini parametreli SQL ile kaydeder."""
    uid = _validate_user_id(user_id)
    canonical_period = _normalize_period(period)
    if not isinstance(steps, list) or len(steps) == 0:
        raise ValueError("Kaydedilecek en az bir rutin adımı bulunmalıdır.")

    cleaned_steps = [
        _sanitize_step(step, idx) for idx, step in enumerate(steps, start=1)
    ]
    if canonical_period == "akşam":
        cleaned_steps, _ = enforce_single_evening_active(cleaned_steps)

    steps_json = json.dumps(cleaned_steps, ensure_ascii=False)
    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                "DELETE FROM routines WHERE user_id = ? AND period = ?;",
                (uid, canonical_period),
            )
            conn.execute(
                "INSERT INTO routines (user_id, period, steps) VALUES (?, ?, ?);",
                (uid, canonical_period, steps_json),
            )
    finally:
        conn.close()

    return cleaned_steps


def get_user_routines(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Kullanıcının kayıtlı sabah ve akşam rutinlerini veritabanından yükler."""
    uid = _validate_user_id(user_id)
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            """
            SELECT period, steps
            FROM routines
            WHERE user_id = ?
            ORDER BY id DESC;
            """,
            (uid,),
        ).fetchall()
    finally:
        conn.close()

    routines: dict[str, list[dict[str, Any]]] = {"sabah": [], "akşam": []}
    for row in rows:
        period_name = row["period"]
        if period_name not in routines or routines[period_name]:
            continue
        try:
            parsed = json.loads(row["steps"])
        except (TypeError, json.JSONDecodeError):
            parsed = []
        if isinstance(parsed, list):
            routines[period_name] = parsed

    return routines


def customize_routine_step(
    steps: list[dict[str, Any]],
    step_number: int,
    *,
    note: str | None = None,
    product: dict[str, Any] | None = None,
    clear_product: bool = False,
    period: str = "sabah",
) -> tuple[list[dict[str, Any]], list[str]]:
    """Mevcut rutin adımının notunu düzenler veya adıma önerilen ürün atar."""
    if not isinstance(steps, list) or not steps:
        raise ValueError("Düzenlenecek rutin adımları boş olamaz.")
    canonical_period = _normalize_period(period)

    updated_steps: list[dict[str, Any]] = []
    found = False
    for idx, step in enumerate(steps, start=1):
        step_copy = dict(step)
        current_num = step_copy.get("step_number", idx)
        if current_num == step_number:
            found = True
            if note is not None:
                step_copy["note"] = clean_text(note, MAX_STEP_NOTE_LEN)
            if clear_product:
                step_copy["product"] = None
            elif product is not None:
                sanitized_prod = _sanitize_product_ref(product)
                if not sanitized_prod:
                    raise ValueError("Atanacak ürün bilgisi geçersiz.")
                step_copy["product"] = sanitized_prod
        updated_steps.append(step_copy)

    if not found:
        raise ValueError(f"{step_number} numaralı rutin adımı bulunamadı.")

    if canonical_period == "akşam":
        return enforce_single_evening_active(updated_steps)

    for idx, step in enumerate(updated_steps, start=1):
        step["step_number"] = idx
    return updated_steps, []


def _build_rule_based_tips(
    routine: dict[str, Any] | None = None,
    profile: dict[str, Any] | None = None,
) -> str:
    """AI kapalıyken veya sınır aşıldığında çalışan kural tabanlı rutin ipuçları üretir."""
    tips: list[str] = [
        "Sabah rutininde temizlik ve nemlendirici sonrası güneş koruyucuyu son adım olarak uygulamak cildi gün boyu destekler."
    ]
    is_sensitive = _is_sensitive_profile(
        profile,
        (routine or {}).get("skin_type") if isinstance(routine, dict) else None,
        bool((routine or {}).get("sensitive", False)) if isinstance(routine, dict) else False,
    )
    if is_sensitive:
        tips.append(
            "Hassas profilde yeni ürünleri tek tek ekleyip 24–48 saat yama testi yapmak genellikle daha konforlu olabilir."
        )
    else:
        tips.append(
            "Akşam aktif içeriklerini ardışık olmayan gecelere yaymak ve aynı akşam tek güçlü aktif kullanmak bariyer dengesini koruyabilir."
        )
    return " ".join(tips)


def _sanitize_routine_tips(raw_text: str, fallback: str) -> str:
    """AI rutin ipucu yanıtını tıbbi/teşhis terimlerine karşı filtreler."""
    if not isinstance(raw_text, str):
        return fallback
    cleaned = raw_text.strip()
    if not cleaned:
        return fallback
    if _FORBIDDEN_REGEX.search(_turkish_lower(cleaned)):
        return fallback
    words = cleaned.split()
    if len(words) > MAX_ROUTINE_TIPS_WORDS:
        return " ".join(words[:MAX_ROUTINE_TIPS_WORDS]).rstrip(".,;:") + "..."
    return cleaned


def get_routine_tips(
    user_id: int,
    routine: dict[str, Any] | None = None,
    profile: dict[str, Any] | None = None,
    *,
    user_note: str = "",
    use_ai: bool = True,
    use_cache: bool = True,
    db_path: Path | str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """İsteğe bağlı AI rutin ipuçları üretir; AI kapalı/hatalıysa kural tabanlı döner."""
    uid = _validate_user_id(user_id)
    rule_tips = _build_rule_based_tips(routine, profile)
    safe_note = clean_text(user_note, MAX_ROUTINE_NOTE_LEN)

    if safe_note and (
        _RED_FLAG_PATTERN.search(_turkish_lower(safe_note))
        or _PROMPT_INJECTION_PATTERN.search(safe_note)
    ):
        return {
            "tips": (
                "Belirttiğiniz durum için kozmetik rutin ipucu yerine bir sağlık veya "
                "dermatoloji uzmanına danışmanız önerilir. " + rule_tips
            ),
            "source": "rule_based",
            "rate_limited": False,
            "red_flag": True,
        }

    if not use_ai or (client is None and not get_ai_api_key()):
        return {
            "tips": rule_tips,
            "source": "rule_based",
            "rate_limited": False,
            "red_flag": False,
        }

    cache_payload = json.dumps(
        {"uid": uid, "routine": routine or {}, "note": safe_note},
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    if use_cache and cache_payload in _ROUTINE_TIPS_CACHE:
        return {
            "tips": _ROUTINE_TIPS_CACHE[cache_payload],
            "source": "ai",
            "rate_limited": False,
            "red_flag": False,
        }

    if not check_rate_limit(uid, endpoint="routine_tips", db_path=db_path):
        return {
            "tips": rule_tips,
            "source": "rule_based",
            "rate_limited": True,
            "red_flag": False,
        }

    morning_titles = [
        str(s.get("title", "")) for s in (routine or {}).get("morning", []) if isinstance(s, dict)
    ]
    evening_titles = [
        str(s.get("title", "")) for s in (routine or {}).get("evening", []) if isinstance(s, dict)
    ]
    user_prompt = (
        f"Sabah adımları: {', '.join(morning_titles) or 'Standart sabah rutini'}. "
        f"Akşam adımları: {', '.join(evening_titles) or 'Standart akşam rutini'}."
    )
    if safe_note:
        user_prompt += f" Kullanıcı notu: {safe_note}"

    try:
        raw_ai = ask_text(
            ROUTINE_AI_SYSTEM_PROMPT,
            user_prompt,
            max_tokens=220,
            client=client,
        )
    except AIUnavailable:
        return {
            "tips": rule_tips,
            "source": "rule_based",
            "rate_limited": False,
            "red_flag": False,
        }

    _record_ai_usage(uid, "routine_tips", db_path=db_path)
    safe_tips = _sanitize_routine_tips(raw_ai, rule_tips)
    if use_cache:
        _ROUTINE_TIPS_CACHE[cache_payload] = safe_tips

    return {
        "tips": safe_tips,
        "source": "ai",
        "rate_limited": False,
        "red_flag": False,
    }
