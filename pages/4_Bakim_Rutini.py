"""DERMAL sabah ve akşam bakım rutini oluşturucu, takvim ve kayıt ekranı."""

from typing import Any

import streamlit as st

from core.database import init_db
from core.profile import get_latest_quiz, get_profile
from core.recommender import load_products, recommend_products
from core.routine import (
    MAX_ROUTINE_NOTE_LEN,
    MAX_STEP_NOTE_LEN,
    MEDICAL_CONSULT_NOTE,
    PATCH_TEST_NOTE,
    SINGLE_ACTIVE_RULE_NOTE,
    USAGE_FREQUENCY_OPTIONS,
    analyze_product_bundle,
    build_weekly_schedule,
    customize_routine_step,
    generate_routine,
    generate_routine_from_products,
    get_routine_tips,
    get_user_routines,
    save_user_routine,
)
from core.security import clean_text
from core.ui import page_header, require_login

# Ekran oturum durumu anahtarları
_STATE_KEY = "routine_draft"
_TIPS_KEY = "routine_tips_result"
_CUSTOM_PRODUCTS_KEY = "routine_custom_products"
_LAST_ALERT_SIG_KEY = "routine_last_alert_sig"


def _resolve_skin_context(user_id: int) -> tuple[dict[str, Any], str, bool, bool]:
    """Kullanıcının profilini, cilt tipini ve hassasiyet bilgisini çözer."""
    profile = get_profile(user_id) or {}
    latest_quiz = get_latest_quiz(user_id)
    has_quiz = latest_quiz is not None

    skin_type = (
        (latest_quiz or {}).get("skin_type")
        or profile.get("skin_type")
        or "normal"
    )
    sensitive = bool((latest_quiz or {}).get("sensitive", False)) or (
        str(profile.get("sensitivity", "")).strip().lower() == "yüksek"
    )
    return profile, str(skin_type), sensitive, has_quiz


def _extract_evening_active(evening_steps: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    """Akşam adımlarından aktif içerik adını ve grubunu çıkarır."""
    for step in evening_steps:
        active_group = step.get("active_group")
        if active_group:
            active_name = step.get("active_name") or step.get("title")
            return str(active_name), str(active_group)
    return None, None


def _build_initial_draft(
    user_id: int,
    profile: dict[str, Any],
    skin_type: str,
    sensitive: bool,
) -> dict[str, Any] | None:
    """Veritabanında kayıtlı rutin varsa ekran taslağına dönüştürür."""
    saved = get_user_routines(user_id)
    morning = saved.get("sabah") or []
    evening = saved.get("akşam") or []
    if not morning and not evening:
        return None

    active_name, active_group = _extract_evening_active(evening)
    weekly = build_weekly_schedule(
        profile=profile,
        skin_type=skin_type,
        sensitive=sensitive,
        evening_active_name=active_name,
        active_group=active_group,
    )
    return {
        "user_id": user_id,
        "skin_type": skin_type,
        "sensitive": sensitive,
        "morning": morning,
        "evening": evening,
        "weekly_schedule": weekly,
        "safety_notes": [
            SINGLE_ACTIVE_RULE_NOTE,
            PATCH_TEST_NOTE,
            MEDICAL_CONSULT_NOTE,
        ],
        "saved": True,
    }


def _get_candidate_products(
    profile: dict[str, Any],
    skin_type: str,
    sensitive: bool,
) -> list[dict[str, Any]]:
    """Profille uyumlu ürün önerilerini ve katalog ürünlerini getirir."""
    recommended = recommend_products(
        profile=profile,
        skin_type=skin_type,
        sensitive=sensitive,
        limit=20,
    )
    if recommended:
        return recommended
    return list(load_products())


def _render_step_card(
    step: dict[str, Any],
    period: str,
    candidate_products: list[dict[str, Any]],
    draft: dict[str, Any],
) -> None:
    """Tek bir rutin adımını numarası, notu, ürünü ve düzenleme seçeneğiyle çizer."""
    step_num = int(step.get("step_number", 1))
    title = str(step.get("title", f"Adım {step_num}"))
    optional = bool(step.get("optional", False))
    frequency = str(step.get("frequency", ""))
    note = str(step.get("note", ""))
    active_group = step.get("active_group")
    product = step.get("product") if isinstance(step.get("product"), dict) else None

    badge_text = "✨ İsteğe bağlı" if optional else "✅ Temel adım"

    with st.container(border=True):
        st.markdown(f"**{step_num}. {title}**")
        meta_parts = [badge_text]
        if frequency:
            meta_parts.append(f"🕒 {frequency}")
        if active_group:
            meta_parts.append(f"🧪 Aktif Grup: {active_group}")
        st.caption(" · ".join(meta_parts))

        if note:
            st.write(note)

        if product:
            prod_name = product.get("name", "Örnek Ürün")
            prod_cat = product.get("category", "")
            prod_budget = product.get("budget", "")
            prod_meta = " · ".join(p for p in [prod_cat, prod_budget] if p)
            st.info(
                f"🧴 **Eşleşen Örnek Ürün:** {prod_name}"
                + (f" ({prod_meta})" if prod_meta else "")
            )
        else:
            st.caption("Bu adım için henüz örnek ürün atanmadı.")

        with st.expander("Adımı Özelleştir"):
            with st.form(f"edit_step_{period}_{step_num}", clear_on_submit=False):
                new_note = st.text_area(
                    "Adım Notu",
                    value=note,
                    max_chars=MAX_STEP_NOTE_LEN,
                    height=80,
                )

                step_category = str(step.get("category", "")).strip().lower()
                matching_prods = [
                    p
                    for p in candidate_products
                    if not step_category
                    or str(p.get("category", "")).strip().lower() == step_category
                ]
                if not matching_prods:
                    matching_prods = candidate_products

                option_labels = ["(Değiştirme)", "(Ürünü Kaldır)"]
                prod_by_label: dict[str, dict[str, Any]] = {}
                for prod in matching_prods[:10]:
                    label = f"{prod.get('name', 'Ürün')} ({prod.get('category', '')})"
                    option_labels.append(label)
                    prod_by_label[label] = prod

                selected_label = st.selectbox(
                    "Örnek Ürün Ata",
                    options=option_labels,
                    index=0,
                )
                submitted = st.form_submit_button("Adımı Güncelle")

            if submitted:
                period_key = "morning" if period == "sabah" else "evening"
                current_steps = draft.get(period_key) or []
                clear_prod = selected_label == "(Ürünü Kaldır)"
                chosen_prod = prod_by_label.get(selected_label)

                updated_steps, warnings = customize_routine_step(
                    current_steps,
                    step_num,
                    note=new_note,
                    product=chosen_prod,
                    clear_product=clear_prod,
                    period=period,
                )
                draft[period_key] = updated_steps
                draft["saved"] = False

                if period == "akşam":
                    active_name, active_grp = _extract_evening_active(updated_steps)
                    draft["weekly_schedule"] = build_weekly_schedule(
                        skin_type=draft.get("skin_type"),
                        sensitive=bool(draft.get("sensitive", False)),
                        evening_active_name=active_name,
                        active_group=active_grp,
                    )

                st.session_state[_STATE_KEY] = draft
                for warn in warnings:
                    st.warning(warn, icon="⚠️")
                st.success(f"{step_num}. adım güncellendi. Değişiklikleri kaydetmeyi unutmayın.")
                st.rerun()


def _render_weekly_schedule_card(weekly_schedule: list[dict[str, Any]]) -> None:
    """7 günlük aktif içerik ve dinlenme gecesi takvimini mobil uyumlu kartta gösterir."""
    with st.container(border=True):
        st.markdown("### 📅 Haftalık Aktif Takvimi (Pazartesi – Pazar)")
        st.caption(
            "Aynı akşam birden fazla güçlü aktif kullanılmaz; aktif geceler "
            "ardışık olmayacak şekilde dinlenme geceleriyle dengelenir."
        )
        for day_item in weekly_schedule:
            is_active = bool(day_item.get("is_active_night", False))
            icon = "🟠" if is_active else "🟢"
            day_name = day_item.get("day", "")
            day_type = day_item.get("day_type", "")
            active_label = day_item.get("active", "")
            day_note = day_item.get("note", "")

            with st.container(border=True):
                st.markdown(f"**{day_name}** · {icon} {day_type}")
                st.caption(f"Odak: {active_label}")
                if day_note:
                    st.caption(day_note)


def _render_tips_section(
    user_id: int,
    draft: dict[str, Any],
    profile: dict[str, Any],
) -> None:
    """İsteğe bağlı kural tabanlı veya AI destekli rutin ipuçları bölümünü çizer."""
    with st.container(border=True):
        st.markdown("### 💡 Rutin Uygulama İpuçları")
        st.caption(
            "İsteğe bağlı olarak rutininizle ilgili kısa bir not ekleyip pratik "
            "uygulama ipuçları alabilirsiniz."
        )
        with st.form("routine_tips_form", clear_on_submit=False):
            user_note = st.text_input(
                "Kısa Notunuz (isteğe bağlı)",
                max_chars=MAX_ROUTINE_NOTE_LEN,
                placeholder="Örn. Akşamları cildim biraz gergin hissediyor",
            )
            use_ai = st.checkbox(
                "AI destekli ipucu kullan (kapalıysa kural tabanlı ipucu üretilir)",
                value=True,
            )
            tips_submitted = st.form_submit_button("İpucu Al")

        if tips_submitted:
            with st.spinner("Rutin ipuçları hazırlanıyor..."):
                result = get_routine_tips(
                    user_id=user_id,
                    routine=draft,
                    profile=profile,
                    user_note=user_note,
                    use_ai=use_ai,
                )
            st.session_state[_TIPS_KEY] = result

        tips_result = st.session_state.get(_TIPS_KEY)
        if isinstance(tips_result, dict) and tips_result.get("tips"):
            source_label = (
                "🤖 AI Destekli İpucu"
                if tips_result.get("source") == "ai"
                else "📘 Kural Tabanlı İpucu"
            )
            if tips_result.get("red_flag"):
                st.warning(tips_result["tips"], icon="⚠️")
            else:
                st.info(f"**{source_label}:** {tips_result['tips']}")
            if tips_result.get("rate_limited"):
                st.caption("Günlük AI ipucu sınırına ulaşıldığı için kural tabanlı ipucu gösterildi.")


def _render_bundle_alerts(analysis: dict[str, Any]) -> None:
    """Toplu ürün analizindeki çakışma, aynı özellik ve eksik adım uyarılarını gösterir."""
    conflicts = analysis.get("conflicts") or []
    duplicates = analysis.get("duplicates") or []
    missing = analysis.get("missing") or []

    for item in conflicts:
        msg = f"**{item.get('title', 'Çakışma Uyarısı')}**\n\n{item.get('message', '')}"
        if item.get("severity") == "error":
            st.error(msg, icon="🚨")
        else:
            st.warning(msg, icon="⚠️")

    for dup in duplicates:
        st.warning(
            f"**{dup.get('title', 'Benzer Ürün Uyarısı')}**\n\n{dup.get('message', '')}",
            icon="🔁",
        )

    for miss_msg in missing:
        st.info(miss_msg, icon="ℹ️")


def _render_bundle_builder(
    user_id: int,
    catalog_products: list[dict[str, Any]],
    candidate_products: list[dict[str, Any]],
    profile: dict[str, Any],
    skin_type: str,
    sensitive: bool,
) -> None:
    """Aynı anda 5-6 ürün ekleyip çakışma/benzerlik uyarısı alma ve otomatik rutin kurma alanı."""
    bundle_tab, profile_tab = st.tabs(
        ["🧺 Ürünlerimi Toplu Ekle (5–6 Ürün)", "✨ Profilime Göre Otomatik Öner"]
    )

    with bundle_tab:
        st.caption(
            "Kullandığınız veya almayı düşündüğünüz 5–6 ürünü aynı anda seçin ya da "
            "kendi ürününüzü ekleyin. Çakışan aktifler ve aynı özellikteki ürünler "
            "anında bildirilir; ardından size özel sabah/akşam rutini otomatik kurulur."
        )

        # Katalogdan çoklu ürün seçimi
        prod_by_label: dict[str, dict[str, Any]] = {}
        catalog_labels: list[str] = []
        for prod in catalog_products:
            label = f"{prod.get('name', 'Ürün')} ({prod.get('category', '')})"
            catalog_labels.append(label)
            prod_by_label[label] = prod

        selected_labels = st.multiselect(
            "Katalogdan Ürünleri Seçin (birden fazla seçebilirsiniz)",
            options=catalog_labels,
            placeholder="Örn. Temizleyici, C Vitamini, Retinol, Nemlendirici, SPF...",
        )

        # Kullanıcının kendi özel ürününü ekleme formu
        custom_products: list[dict[str, Any]] = list(
            st.session_state.get(_CUSTOM_PRODUCTS_KEY) or []
        )
        with st.expander("➕ Listede Olmayan Kendi Ürününü Ekle"):
            with st.form("add_custom_product_form", clear_on_submit=True):
                c_name = st.text_input(
                    "Ürün Adı",
                    max_chars=80,
                    placeholder="Örn. X Marka Retinol %0.5 Serum",
                )
                col1, col2, col3 = st.columns(3)
                with col1:
                    c_cat = st.selectbox(
                        "Kategori",
                        options=[
                            "temizleyici",
                            "tonik",
                            "peeling",
                            "asit",
                            "serum",
                            "nemlendirici",
                            "güneş koruyucu",
                        ],
                    )
                with col2:
                    c_time = st.selectbox(
                        "Kullanım Zamanı",
                        options=["her ikisi", "sabah", "akşam"],
                    )
                with col3:
                    c_freq = st.selectbox(
                        "Kullanım Sıklığı",
                        options=list(USAGE_FREQUENCY_OPTIONS),
                    )
                c_active = st.text_input(
                    "Öne Çıkan İçerik / Özellik (isteğe bağlı)",
                    max_chars=120,
                    placeholder="Örn. Retinol, Salicylic Acid, Glycolic Acid, Vitamin C, Niacinamide",
                )
                add_custom = st.form_submit_button("Listeye Ekle")

            if add_custom:
                safe_name = clean_text(c_name, 80)
                if not safe_name:
                    st.warning("Lütfen ürün adı girin.")
                else:
                    safe_active = clean_text(c_active, 120)
                    custom_products.append(
                        {
                            "id": f"custom-{len(custom_products) + 1}",
                            "name": safe_name,
                            "category": c_cat,
                            "usage_time": c_time,
                            "usage_frequency": c_freq,
                            "ingredients": [x.strip() for x in safe_active.split(",") if x.strip()],
                        }
                    )
                    st.session_state[_CUSTOM_PRODUCTS_KEY] = custom_products
                    st.toast(f"'{safe_name}' ürün listenize eklendi.", icon="🧴")
                    st.rerun()

        if custom_products:
            st.markdown("**Eklediğiniz Özel Ürünler:**")
            for idx, cp in enumerate(custom_products):
                col_info, col_del = st.columns([5, 1])
                ing_text = ", ".join(cp.get("ingredients") or [])
                freq_text = cp.get("usage_frequency") or "Belirtilmedi"
                col_info.caption(
                    f"• **{cp['name']}** ({cp['category']} · {cp['usage_time']} · {freq_text})"
                    + (f" — _{ing_text}_" if ing_text else "")
                )
                if col_del.button("Sil", key=f"del_custom_prod_{idx}"):
                    custom_products.pop(idx)
                    st.session_state[_CUSTOM_PRODUCTS_KEY] = custom_products
                    st.rerun()

        combined_products: list[dict[str, Any]] = [
            prod_by_label[lbl] for lbl in selected_labels if lbl in prod_by_label
        ] + custom_products

        if combined_products:
            st.caption(f"📦 Toplam Seçili Ürün: **{len(combined_products)}**")
            analysis = analyze_product_bundle(combined_products)

            # Yeni bir çakışma/benzerlik durumu oluştuğunda anlık bildirim (toast) gönder
            alert_sig = (
                len(combined_products),
                len(analysis["conflicts"]),
                len(analysis["duplicates"]),
            )
            if (analysis["conflicts"] or analysis["duplicates"]) and (
                st.session_state.get(_LAST_ALERT_SIG_KEY) != alert_sig
            ):
                st.toast(
                    f"⚠️ {len(analysis['conflicts'])} çakışma ve "
                    f"{len(analysis['duplicates'])} benzer ürün uyarısı tespit edildi!",
                    icon="⚠️",
                )
                st.session_state[_LAST_ALERT_SIG_KEY] = alert_sig

            _render_bundle_alerts(analysis)

            if st.button(
                "🧪 Ürünlerimle Otomatik Rutin Oluştur",
                type="primary",
                use_container_width=True,
            ):
                with st.spinner("Ürünleriniz analiz edilip sabah/akşam rutini kuruluyor..."):
                    generated = generate_routine_from_products(
                        combined_products,
                        profile=profile,
                        skin_type=skin_type,
                        sensitive=sensitive,
                    )
                    generated["user_id"] = user_id
                    generated["saved"] = False
                    st.session_state[_STATE_KEY] = generated
                    st.session_state.pop(_TIPS_KEY, None)
                if analysis["conflicts"] or analysis["duplicates"]:
                    st.toast(
                        "Çakışan aktifler ayrı gecelere bölünerek güvenli rutin oluşturuldu.",
                        icon="🛡️",
                    )
                else:
                    st.toast("Ürünlerinizle otomatik rutin oluşturuldu!", icon="✅")
                st.rerun()

    with profile_tab:
        st.caption(
            "Hiç ürün seçmeden yalnızca cilt profilinize ve hedeflerinize göre "
            "örnek ürünlerle otomatik rutin oluşturun."
        )
        if st.button(
            "✨ Profilime Göre Otomatik Rutin Oluştur",
            type="secondary",
            use_container_width=True,
        ):
            with st.spinner("Cilt profilinize göre sabah ve akşam rutini hazırlanıyor..."):
                generated = generate_routine(
                    profile=profile,
                    skin_type=skin_type,
                    sensitive=sensitive,
                    recommended_products=candidate_products,
                )
                generated["user_id"] = user_id
                generated["saved"] = False
                st.session_state[_STATE_KEY] = generated
                st.session_state.pop(_TIPS_KEY, None)
            st.success(
                "Profilinize uygun sabah/akşam rutini ve haftalık takvim oluşturuldu. "
                "Adımları inceleyip aşağıdaki düğmeyle kaydedebilirsiniz."
            )
            st.rerun()


def render_routine_page() -> None:
    """Bakım rutini sayfasını çizer."""
    st.set_page_config(
        page_title="Bakım Rutini – DERMAL",
        page_icon="🗓️",
        layout="centered",
    )
    init_db()
    page_header(
        "Sabah ve Akşam Bakım Rutini",
        "Cildini yormayan, dengeli günlük ve haftalık bakım planı",
    )

    user = require_login()
    user_id = int(user["id"])

    profile, skin_type, sensitive, has_quiz = _resolve_skin_context(user_id)

    if not has_quiz:
        st.warning(
            "Henüz 10 soruluk cilt tipi testini çözmediniz. Varsayılan olarak "
            "`normal` cilt tipi üzerinden rutin oluşturabilir veya önce Cilt Profili "
            "ekranından testinizi tamamlayabilirsiniz.",
            icon="🧪",
        )

    draft = st.session_state.get(_STATE_KEY)
    if not isinstance(draft, dict) or draft.get("user_id") != user_id:
        loaded = _build_initial_draft(user_id, profile, skin_type, sensitive)
        if loaded is not None:
            draft = loaded
            st.session_state[_STATE_KEY] = draft
        else:
            draft = None

    candidate_products = _get_candidate_products(profile, skin_type, sensitive)
    all_catalog_products = list(load_products())

    # --- Toplu Ürün Ekleme, Çakışma/Benzerlik Uyarısı ve Otomatik Rutin ---
    _render_bundle_builder(
        user_id=user_id,
        catalog_products=all_catalog_products,
        candidate_products=candidate_products,
        profile=profile,
        skin_type=skin_type,
        sensitive=sensitive,
    )

    if draft is None:
        st.info(
            "Henüz kayıtlı bir bakım rutininiz bulunmuyor. Yukarıdaki "
            "**Profilime Göre Otomatik Rutin Oluştur** düğmesine tıklayarak "
            "kişisel rutininizi tek tıkla oluşturabilirsiniz.",
            icon="🗓️",
        )
        return

    # Güvenlik ve kullanım kuralları özeti
    safety_notes = draft.get("safety_notes") or [
        SINGLE_ACTIVE_RULE_NOTE,
        PATCH_TEST_NOTE,
        MEDICAL_CONSULT_NOTE,
    ]
    with st.container(border=True):
        st.markdown("### 🛡️ Güvenlik ve Kullanım Hatırlatmaları")
        for s_note in safety_notes:
            st.markdown(f"- {s_note}")

    # Sabah ve Akşam sekmeleri
    morning_tab, evening_tab = st.tabs(["☀️ Sabah Rutini", "🌙 Akşam Rutini"])

    with morning_tab:
        morning_steps = draft.get("morning") or []
        if not morning_steps:
            st.info("Sabah rutini adımı bulunamadı.")
        else:
            for step in morning_steps:
                _render_step_card(step, "sabah", candidate_products, draft)

    with evening_tab:
        evening_steps = draft.get("evening") or []
        if not evening_steps:
            st.info("Akşam rutini adımı bulunamadı.")
        else:
            for step in evening_steps:
                _render_step_card(step, "akşam", candidate_products, draft)

    st.divider()
    _render_weekly_schedule_card(draft.get("weekly_schedule") or [])

    st.divider()
    _render_tips_section(user_id, draft, profile)

    st.divider()
    if st.button("💾 Rutini Kaydet", use_container_width=True):
        morning_steps = draft.get("morning") or []
        evening_steps = draft.get("evening") or []
        if not morning_steps or not evening_steps:
            st.error("Kaydetmek için hem sabah hem akşam adımlarının hazır olması gerekir.")
        else:
            with st.spinner("Sabah ve akşam rutininiz kaydediliyor..."):
                saved_morning = save_user_routine(user_id, "sabah", morning_steps)
                saved_evening = save_user_routine(user_id, "akşam", evening_steps)
                draft["morning"] = saved_morning
                draft["evening"] = saved_evening
                draft["saved"] = True
                st.session_state[_STATE_KEY] = draft
            st.success(
                "Sabah ve akşam bakım rutininiz kaydedildi! Ana panelde özetini "
                "görebilirsiniz."
            )
            st.page_link("app.py", label="Ana Panele Dön", icon="🏠")


def main() -> None:
    """Sayfayı güvenli hata yakalama katmanıyla çalıştırır."""
    try:
        render_routine_page()
    except (RuntimeError, ValueError, OSError):
        st.error(
            "Bakım rutini sayfası yüklenirken beklenmeyen bir sorun oluştu. "
            "Lütfen sayfayı yenileyip tekrar deneyin."
        )


if __name__ == "__main__":
    main()
