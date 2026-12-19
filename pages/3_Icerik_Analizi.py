"""DERMAL ürün içerik (INCI) analizi ve kişisel uyum skoru ekranı."""

import json
import sqlite3
from typing import Any

import streamlit as st

from core.ai_client import AIUnavailable, ask_text
from core.database import get_conn, init_db
from core.ingredients import (
    analyze_ingredients,
    build_ingredient_index,
    load_ingredients_data,
    parse_inci_text,
)
from core.profile import get_latest_quiz, get_profile
from core.recommender import load_products, recommend_products
from core.security import MAX_INCI_LEN, clean_text
from core.ui import page_header, require_login

SAMPLE_INCI_TEXT = (
    "Aqua, Glycerin, Niacinamide, Panthenol, Hyaluronic Acid, "
    "Ceramide NP, Squalane, Allantoin, Tocopherol, Phenoxyethanol, "
    "Ethylhexylglycerin, Xanthan Gum, Fragrance"
)

AI_TERM_SYSTEM_PROMPT = (
    "Sen DERMAL uygulamasının kozmetik içerik sözlüğü asistanısın. "
    "Görevin yalnızca INCI listesindeki kozmetik bileşen terimlerinin genel "
    "kozmetik işlevini Türkçe olarak kısaca açıklamaktır. "
    "Kesinlikle tıbbi teşhis koyma, hastalık adı kullanma, ilaç/doz/tedavi önerme. "
    "'Tedavi eder' veya 'geçirir' gibi ifadeler kullanma; bunun yerine "
    "'genellikle', 'destekleyebilir', 'nemlendirmeye yardımcı olabilir' gibi "
    "bilgilendirici bir dil kullan. Her terimi 1-2 kısa cümleyle açıkla."
)

RISK_BADGES: dict[str, str] = {
    "düşük": "🟢 Düşük",
    "orta": "🟡 Orta",
    "yüksek": "🔴 Yüksek",
}

RECOMMENDATION_CATEGORIES: tuple[str, ...] = (
    "Tümü",
    "Temizleyici",
    "Serum",
    "Nemlendirici",
    "Güneş Koruyucu",
)

CATEGORY_BADGES: dict[str, str] = {
    "temizleyici": "🧼 Temizleyici",
    "tonik": "💧 Tonik",
    "serum": "✨ Serum",
    "nemlendirici": "🧴 Nemlendirici",
    "güneş koruyucu": "☀️ Güneş Koruyucu",
}

BUDGET_BADGES: dict[str, str] = {
    "düşük": "🟢 Düşük Bütçe",
    "orta": "🟡 Orta Bütçe",
    "yüksek": "🔵 Yüksek Bütçe",
}


@st.cache_data(show_spinner=False)
def _get_cached_ingredient_index() -> dict[str, dict[str, Any]]:
    """Kozmetik bileşen sözlüğünü önbellekli olarak yükler ve O(1) indeks döner."""
    items = load_ingredients_data()
    return build_ingredient_index(items)


@st.cache_data(show_spinner=False)
def _get_cached_products() -> tuple[dict[str, Any], ...]:
    """Örnek ürün kataloğunu önbellekli olarak yükler."""
    return load_products()


def _score_badge(score: int, label: str) -> tuple[str, str]:
    """Uyum skoruna göre ikon/metin rozeti ve durum seviyesini döndürür."""
    if score >= 80:
        return f"🟢 {label}", "success"
    if score >= 60:
        return f"🟡 {label}", "warning"
    return f"🔴 {label}", "error"


def _build_input_summary(parsed_list: list[str]) -> str:
    """Veritabanına kaydedilecek kısa içerik özeti metnini üretir."""
    if not parsed_list:
        return "Boş içerik listesi"
    preview = ", ".join(parsed_list[:6])
    if len(parsed_list) > 6:
        preview = f"{preview} (+{len(parsed_list) - 6} bileşen)"
    return clean_text(preview, 200)


def _save_inci_analysis(
    user_id: int,
    parsed_list: list[str],
    analysis: dict[str, Any],
) -> int:
    """INCI analiz özetini parametreli sorguyla analyses tablosuna kaydeder."""
    input_summary = _build_input_summary(parsed_list)
    score = int(analysis.get("score", 0))
    result_payload = json.dumps(
        {
            "score": score,
            "score_label": analysis.get("score_label", ""),
            "matched_count": analysis.get("matched_count", 0),
            "unknown_count": analysis.get("unknown_count", 0),
            "allergen_count": len(analysis.get("allergen_alerts", [])),
            "interaction_count": len(analysis.get("interaction_warnings", [])),
        },
        ensure_ascii=False,
    )

    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (user_id, kind, input_summary, score, result)
            VALUES (?, 'inci', ?, ?, ?);
            """,
            (int(user_id), input_summary, score, result_payload),
        )
        return int(cursor.lastrowid)


def _list_recent_inci_analyses(user_id: int, limit: int = 5) -> list[dict[str, Any]]:
    """Kullanıcının son INCI analiz kayıtlarını veritabanından okur."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, input_summary, score, created_at
            FROM analyses
            WHERE user_id = ? AND kind = 'inci'
            ORDER BY id DESC
            LIMIT ?;
            """,
            (int(user_id), int(limit)),
        ).fetchall()
    return [dict(row) for row in rows]


def _render_alerts_section(analysis: dict[str, Any]) -> None:
    """Sonuç hiyerarşisi 1: Alerjen, etkileşim ve veri yeterliliği uyarıları."""
    allergen_alerts = analysis.get("allergen_alerts", [])
    interaction_warnings = analysis.get("interaction_warnings", [])
    data_warning = analysis.get("data_warning")

    if allergen_alerts:
        st.markdown("### 🚨 Alerjen Uyarıları")
        for alert in allergen_alerts:
            st.error(alert.get("message", "Profil alerjeni ile eşleşme bulundu."), icon="🚨")

    if interaction_warnings:
        st.markdown("### ⚠️ Bileşen Etkileşim Notları")
        for warning in interaction_warnings:
            st.warning(warning.get("message", "Birlikte kullanımda dikkat gerektirir."), icon="⚠️")

    if data_warning:
        st.warning(str(data_warning), icon="ℹ️")


def _render_score_card(analysis: dict[str, Any]) -> None:
    """Sonuç hiyerarşisi 2: Genel Uyum Skoru kartı ve hesaplama şeffaflığı."""
    score = int(analysis.get("score", 0))
    label = str(analysis.get("score_label", "Değerlendirildi"))
    badge_text, status_level = _score_badge(score, label)
    breakdown = analysis.get("score_breakdown", {})

    with st.container(border=True):
        st.markdown("### 🎯 Genel Uyum Skoru")
        col_metric, col_badge = st.columns([1, 2])
        with col_metric:
            st.metric("Uyum Skoru", f"{score} / 100")
        with col_badge:
            if status_level == "success":
                st.success(badge_text, icon="✅")
            elif status_level == "warning":
                st.warning(badge_text, icon="⚠️")
            else:
                st.error(badge_text, icon="🔴")

        st.caption(
            f"Toplam {analysis.get('total_count', 0)} bileşen incelendi · "
            f"{analysis.get('matched_count', 0)} sözlükte eşleşti · "
            f"{analysis.get('unknown_count', 0)} bilinmeyen"
        )

        with st.expander("Skor nasıl hesaplandı?"):
            st.markdown(
                f"- **Taban puan:** {breakdown.get('base_score', 0)}\n"
                f"- **Faydalı bileşen katkısı:** +{breakdown.get('beneficial_bonus', 0)} "
                f"({breakdown.get('beneficial_count', 0)} bileşen, her biri +5, en fazla +20)\n"
                f"- **Yüksek tahriş riski kesintisi:** -{breakdown.get('high_risk_penalty', 0)} "
                f"({breakdown.get('high_risk_count', 0)} bileşen, her biri -15)\n"
                f"- **Orta tahriş riski kesintisi:** -{breakdown.get('medium_risk_penalty', 0)} "
                f"({breakdown.get('medium_risk_count', 0)} bileşen, her biri -7)\n"
                f"- **Nihai skor (0–100 aralığına sabitlenir):** **{breakdown.get('final_score', score)}**"
            )


def _format_ingredient_rows(items: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Bileşen listesini mobil uyumlu tablo satırlarına dönüştürür."""
    rows: list[dict[str, str]] = []
    for item in items:
        risk_key = str(item.get("irritation_risk", "düşük"))
        benefits = ", ".join(str(b) for b in item.get("benefits", [])[:3])
        note = str(item.get("notes", ""))
        rows.append(
            {
                "Bileşen": str(item.get("name", "")),
                "Kategori": str(item.get("category", "")),
                "Tahriş Riski": RISK_BADGES.get(risk_key, risk_key),
                "Fayda / Not": f"{benefits} — {note}".strip(" —"),
            }
        )
    return rows


def _render_ingredients_tables(analysis: dict[str, Any]) -> None:
    """Sonuç hiyerarşisi 3: Faydalı bileşenler ve dikkat gerektirenler tablosu."""
    beneficial = analysis.get("beneficial", [])
    caution_items = analysis.get("caution_items", [])

    st.markdown("### 🧪 Bileşen Dağılımı")
    tab_beneficial, tab_caution = st.tabs(
        [
            f"✅ Faydalı & Düşük Riskli ({len(beneficial)})",
            f"⚠️ Dikkat Gerektirenler ({len(caution_items)})",
        ]
    )

    with tab_beneficial:
        if beneficial:
            st.dataframe(
                _format_ingredient_rows(beneficial),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Bu listede düşük riskli faydalı bileşen eşleşmesi bulunamadı.", icon="ℹ️")

    with tab_caution:
        if caution_items:
            st.dataframe(
                _format_ingredient_rows(caution_items),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("Orta veya yüksek tahriş riskli bileşen tespit edilmedi.", icon="✅")


def _explain_unknown_terms(unknown_terms: list[str]) -> str:
    """Bilinmeyen INCI terimleri için AI'dan kısa kozmetik sözlük açıklaması alır."""
    limited_terms = [clean_text(term, 80) for term in unknown_terms[:10] if term.strip()]
    user_prompt = (
        "Aşağıdaki kozmetik INCI terimlerinin her birini genel kozmetik "
        "işlevi açısından 1-2 kısa cümleyle açıkla:\n- " + "\n- ".join(limited_terms)
    )
    return ask_text(AI_TERM_SYSTEM_PROMPT, user_prompt, max_tokens=450)


def _render_unknown_section(analysis: dict[str, Any]) -> None:
    """Sonuç hiyerarşisi 4: Bilinmeyen bileşenler ve isteğe bağlı AI terim açıklaması."""
    unknown = analysis.get("unknown", [])
    if not unknown:
        return

    with st.container(border=True):
        st.markdown("### 🔎 Sözlükte Bulunmayan Bileşenler")
        st.write(", ".join(f"`{term}`" for term in unknown))
        st.caption(
            "Bu terimler yerel 40 bileşenlik sözlükte yer almıyor. "
            "İsterseniz genel kozmetik anlamlarını yapay zekâ ile özetleyebilirsiniz."
        )

        col_explain, col_chat = st.columns(2)
        with col_explain:
            explain_clicked = st.button(
                "🤖 Bilinmeyen Terimleri AI ile Açıkla",
                key="explain_unknown_inci_btn",
                use_container_width=True,
            )
        with col_chat:
            if st.button(
                "💬 Sohbet Asistanında Sor",
                key="ask_unknown_inci_chat_btn",
                use_container_width=True,
            ):
                terms_preview = ", ".join(unknown[:6])
                st.session_state["chat_prefill"] = (
                    f"Şu kozmetik içerik terimleri ne işe yarar ve cilt tipim için "
                    f"nelere dikkat etmeliyim: {terms_preview}"
                )[:500]
                st.switch_page("pages/6_Sohbet_Asistani.py")

        if explain_clicked:
            try:
                with st.spinner("Kozmetik terimler açıklanıyor..."):
                    ai_notes = _explain_unknown_terms(unknown)
                st.session_state["last_inci_ai_notes"] = ai_notes
            except AIUnavailable:
                st.info(
                    "Yapay zekâ servisi şu anda kullanılamıyor. "
                    "Lütfen biraz sonra tekrar deneyin.",
                    icon="🤖",
                )
            except (ValueError, RuntimeError, OSError):
                st.warning(
                    "Terim açıklaması şu anda oluşturulamadı.",
                    icon="⚠️",
                )

        ai_notes = st.session_state.get("last_inci_ai_notes")
        if isinstance(ai_notes, str) and ai_notes.strip():
            st.markdown("**Genel Kozmetik Terim Açıklamaları**")
            st.write(ai_notes)


def _render_recent_history(user_id: int) -> None:
    """Kullanıcının son INCI içerik analizlerini listeler."""
    st.divider()
    st.markdown("### 🗂️ Son İçerik Analizleri")
    try:
        history = _list_recent_inci_analyses(user_id, limit=5)
    except (sqlite3.Error, ValueError, OSError):
        st.warning("Geçmiş analizler şu anda yüklenemedi.", icon="⚠️")
        return

    if not history:
        st.info("Henüz kaydedilmiş ürün içerik analizi bulunmuyor.", icon="📄")
        return

    for item in history:
        score = item.get("score")
        score_text = f"{score}/100" if score is not None else "-"
        with st.container(border=True):
            st.markdown(f"**Skor: {score_text}** · {item.get('input_summary', '')}")
            st.caption(f"Tarih: {item.get('created_at', '')}")


def _render_empty_quiz_state() -> None:
    """Cilt testi tamamlanmadığında boş durum mesajı ve yönlendirme düğmesi gösterir."""
    with st.container(border=True):
        st.info(
            "Kişiselleştirilmiş öneriler için önce Cilt Profili testini tamamlamalısın.",
            icon="🧴",
        )
        if st.button(
            "🧴 Cilt Profili Testine Git",
            type="primary",
            use_container_width=True,
            key="go_to_skin_quiz_btn",
        ):
            st.switch_page("pages/1_Cilt_Profili.py")


def _add_to_routine_draft(product: dict[str, Any]) -> bool:
    """Seçilen örnek ürünü oturumdaki bakım rutini taslağına ekler."""
    draft = st.session_state.setdefault("routine_draft", [])
    product_id = str(product.get("id", ""))
    if any(str(item.get("id", "")) == product_id for item in draft):
        return False

    draft.append(
        {
            "id": product_id,
            "name": str(product.get("name", "Örnek Ürün")),
            "category": str(product.get("category", "")),
            "usage_time": str(product.get("usage_time", "her ikisi")),
            "price_band": str(product.get("price_band", "")),
        }
    )
    return True


def _render_routine_draft() -> None:
    """Oturumdaki bakım rutini taslağını özet kart olarak gösterir."""
    draft = st.session_state.get("routine_draft", [])
    if not isinstance(draft, list) or not draft:
        return

    st.divider()
    with st.container(border=True):
        st.markdown(f"### 📋 Bakım Rutini Taslağım ({len(draft)} ürün)")
        st.caption(
            "Seçtiğiniz örnek ürünler geçici rutin taslağınıza eklendi. "
            "Sabah/akşam rutin planlayıcısı sonraki fazda kalıcı hale getirilecektir."
        )
        for idx, item in enumerate(draft):
            col_info, col_remove = st.columns([4, 1])
            cat_key = str(item.get("category", "")).lower()
            cat_badge = CATEGORY_BADGES.get(cat_key, cat_key.capitalize())
            with col_info:
                st.markdown(
                    f"- **{item.get('name', '')}** · {cat_badge} · "
                    f"Kullanım: `{item.get('usage_time', 'her ikisi')}`"
                )
            with col_remove:
                if st.button(
                    "Kaldır",
                    key=f"remove_draft_{item.get('id', idx)}",
                    use_container_width=True,
                ):
                    st.session_state["routine_draft"] = [
                        d for d in draft if d.get("id") != item.get("id")
                    ]
                    st.rerun()


def _render_recommendation_card(rec: dict[str, Any]) -> None:
    """Tek bir kişiselleştirilmiş örnek ürün öneri kartını çizer."""
    product = rec["product"]
    product_id = str(product.get("id", ""))
    product_name = str(product.get("name", "Örnek Ürün"))
    cat_key = str(product.get("category", "")).lower()
    cat_badge = CATEGORY_BADGES.get(cat_key, cat_key.capitalize())
    budget_key = str(product.get("price_band", "")).lower()
    budget_badge = BUDGET_BADGES.get(budget_key, budget_key.capitalize())
    match_percent = int(rec.get("match_percent", 0))
    top_ingredients = rec.get("top_ingredients", [])
    reasons = rec.get("reasons", [])

    draft = st.session_state.get("routine_draft", [])
    in_draft = any(str(item.get("id", "")) == product_id for item in draft)

    with st.container(border=True):
        st.markdown(f"#### {product_name}")
        st.markdown(
            f"{cat_badge} &nbsp;·&nbsp; {budget_badge} &nbsp;·&nbsp; "
            f"🎯 **%{match_percent} Uyum**"
        )

        if top_ingredients:
            ing_text = ", ".join(top_ingredients[:3])
            st.markdown(f"**Öne çıkan bileşenler:** {ing_text}")

        st.caption("ℹ️ Örnek/bilgilendirme amaçlı ürün verisi")

        with st.expander("Neden sana önerildi?"):
            for reason in reasons:
                st.markdown(f"- {reason}")

        if in_draft:
            st.button(
                "✅ Bakım Rutini Taslağında",
                key=f"in_routine_{product_id}",
                disabled=True,
                use_container_width=True,
            )
        else:
            if st.button(
                "➕ Bakım Rutinime Ekle",
                key=f"add_routine_{product_id}",
                use_container_width=True,
            ):
                _add_to_routine_draft(product)
                st.success(f"'{product_name}' bakım rutini taslağına eklendi.", icon="✅")
                st.rerun()


def _render_recommendations_tab(
    user_id: int,
    profile: dict[str, Any] | None,
) -> None:
    """Kişiselleştirilmiş örnek ürün önerileri sekmesini çizer."""
    try:
        latest_quiz = get_latest_quiz(user_id)
    except (sqlite3.Error, ValueError, OSError):
        st.warning("Cilt profili test bilgisi şu anda yüklenemedi.", icon="⚠️")
        return

    if latest_quiz is None:
        _render_empty_quiz_state()
        return

    quiz_label = str(latest_quiz.get("label", "Belirlenmedi"))
    allergies = (profile or {}).get("allergies") or []
    allergy_text = ", ".join(str(a) for a in allergies) if allergies else "Belirtilmedi"
    st.caption(f"Cilt Profili: **{quiz_label}** · Bildirilen Alerjenler: **{allergy_text}**")

    selected_category = st.selectbox(
        "Kategori Filtresi",
        options=RECOMMENDATION_CATEGORIES,
        key="rec_category_filter",
    )

    try:
        with st.spinner("Profilinize uygun örnek ürünler sıralanıyor..."):
            products = _get_cached_products()
            index = _get_cached_ingredient_index()
            recommendations = recommend_products(
                profile=profile,
                skin_type=latest_quiz.get("skin_type"),
                sensitive=bool(latest_quiz.get("sensitive", False)),
                products=products,
                ingredient_index=index,
                limit=5,
                category=selected_category,
            )
    except (ValueError, OSError):
        st.error(
            "Öneriler hesaplanırken beklenmeyen bir sorun oluştu. Lütfen tekrar deneyin.",
            icon="⚠️",
        )
        return

    if not recommendations:
        st.info(
            "Seçili kategoride profilinize ve alerji filtrelerinize uygun örnek ürün bulunamadı.",
            icon="ℹ️",
        )
    else:
        for rec in recommendations:
            _render_recommendation_card(rec)

    _render_routine_draft()


def _render_inci_tab(
    user_id: int,
    profile: dict[str, Any] | None,
) -> None:
    """INCI içerik analizi ve geçmiş sekmesini çizer."""
    if "inci_input_text" not in st.session_state:
        st.session_state["inci_input_text"] = ""

    with st.form("inci_analysis_form"):
        raw_inci = st.text_area(
            "INCI İçerik Listesi",
            key="inci_input_text",
            max_chars=MAX_INCI_LEN,
            height=150,
            placeholder=(
                "Örn: Aqua, Glycerin, Niacinamide, Panthenol, Salicylic Acid..."
            ),
            help=f"Virgül, noktalı virgül veya satır sonu ile ayrılmış en fazla {MAX_INCI_LEN} karakter.",
        )

        col_sample, col_submit = st.columns(2)
        with col_sample:
            load_sample = st.form_submit_button(
                "📋 Örnek Etiket Yükle",
                use_container_width=True,
            )
        with col_submit:
            submit_analysis = st.form_submit_button(
                "🔍 İçerikleri Değerlendir",
                type="primary",
                use_container_width=True,
            )

    if load_sample:
        st.session_state["inci_input_text"] = SAMPLE_INCI_TEXT
        st.rerun()

    if submit_analysis:
        parsed_list = parse_inci_text(raw_inci)
        if not parsed_list:
            st.warning(
                "Lütfen analiz etmek için geçerli bir INCI içerik listesi girin.",
                icon="⚠️",
            )
        else:
            try:
                index = _get_cached_ingredient_index()
                analysis = analyze_ingredients(parsed_list, profile=profile, index=index)
                _save_inci_analysis(user_id, parsed_list, analysis)
                st.session_state["last_inci_analysis"] = analysis
                st.session_state.pop("last_inci_ai_notes", None)
                st.success("İçerik analizi tamamlandı ve geçmişinize kaydedildi.", icon="✅")
            except (sqlite3.Error, ValueError, OSError):
                st.error(
                    "İçerik analizi sırasında beklenmeyen bir sorun oluştu. Lütfen tekrar deneyin.",
                    icon="⚠️",
                )

    last_analysis = st.session_state.get("last_inci_analysis")
    if isinstance(last_analysis, dict) and "score" in last_analysis:
        _render_alerts_section(last_analysis)
        _render_score_card(last_analysis)
        _render_ingredients_tables(last_analysis)
        _render_unknown_section(last_analysis)

    _render_recent_history(user_id)


def main() -> None:
    """Ürün içerik (INCI) analizi ve kişiselleştirilmiş öneriler sayfasını çalıştırır."""
    init_db()
    user = require_login()
    user_id = int(user["id"])

    page_header(
        "Ürün İçerik Analizi",
        "INCI içeriklerini incele veya cilt profiline uygun örnek ürünleri keşfet",
    )

    profile = get_profile(user_id)
    tab_inci, tab_recs = st.tabs(
        ["🔬 INCI İçerik Analizi", "✨ Kişiselleştirilmiş Öneriler"]
    )

    with tab_inci:
        _render_inci_tab(user_id, profile)

    with tab_recs:
        _render_recommendations_tab(user_id, profile)


if __name__ == "__main__":
    main()
