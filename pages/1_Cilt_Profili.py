"""DERMAL cilt profili oluşturma ve 10 soruluk cilt tipi testi ekranı."""

from pathlib import Path
from typing import Any

import streamlit as st

from core.database import init_db
from core.profile import (
    AGE_RANGES,
    BUDGETS,
    COMMON_ALLERGIES,
    CONCERNS,
    MAX_CUSTOM_ALLERGY_LEN,
    SENSITIVITY_LEVELS,
    get_latest_quiz,
    get_profile,
    save_profile,
    save_quiz_result,
)
from core.skin_quiz import QUESTIONS, calculate_skin_type
from core.ui import page_header, require_login


def _option_index(value: str | None, options: tuple[str, ...]) -> int | None:
    """Kayıtlı metin değerinin seçenek demetindeki sırasını döndürür."""
    if value is not None and value in options:
        return options.index(value)
    return None


def _render_skin_type_badge(quiz_result: dict[str, Any]) -> None:
    """Kayıtlı veya yeni hesaplanan cilt tipi sonucunu rozet ve açıklamayla çizer."""
    label = quiz_result.get("label", "Belirlenmedi")
    sensitive = bool(quiz_result.get("sensitive"))
    scores = quiz_result.get("scores", {})
    description = quiz_result.get("description", "")
    tips = quiz_result.get("tips", [])
    sensitivity_info = quiz_result.get("sensitivity_info")

    badge_icon = "🟠" if sensitive else "🟢"
    with st.container(border=True):
        st.markdown(f"#### {badge_icon} Büyük olasılıkla: {label}")
        if description:
            st.write(description)

        if tips:
            st.markdown("**Genel Bakım İpuçları:**")
            for tip in tips:
                st.markdown(f"- {tip}")

        if sensitivity_info:
            st.info(
                f"**{sensitivity_info['label']}:** {sensitivity_info['description']}",
                icon="🛡️",
            )

        with st.expander("Skor nasıl hesaplandı?"):
            st.caption(
                "10 sorudaki her yanıt kuru, yağlı ve hassas eğilim puanlarına "
                "0–2 arası katkı sağlar; sonuç bu toplam puanlara göre belirlenir."
            )
            st.caption(
                f"Kuru puanı: {scores.get('kuru', 0)} · "
                f"Yağlı puanı: {scores.get('yagli', 0)} · "
                f"Hassasiyet puanı: {scores.get('hassas', 0)}"
            )


def _render_profile_tab(
    user_id: int,
    profile: dict[str, Any] | None,
    latest_quiz: dict[str, Any] | None,
) -> None:
    """Cilt Profilim sekmesini (aktif cilt tipi rozeti ve tercih formu) çizer."""
    st.markdown("### Aktif Cilt Tipi")
    if latest_quiz is not None:
        _render_skin_type_badge(latest_quiz)
    else:
        st.info(
            "Henüz cilt tipi testini çözmediniz. 'Cilt Tipi Testi' sekmesinden "
            "10 soruluk testi tamamlayarak cilt tipinizi belirleyebilirsiniz.",
            icon="🧪",
        )

    st.divider()
    st.markdown("### Kişisel Tercihler ve Hassasiyetler")

    saved_age = profile.get("age_range") if profile else None
    saved_sensitivity = profile.get("sensitivity") if profile else None
    saved_allergies = profile.get("allergies", []) if profile else []
    saved_custom_allergy = profile.get("custom_allergy", "") if profile else ""
    saved_concerns = profile.get("concerns", []) if profile else []
    saved_budget = profile.get("budget") if profile else None

    with st.form("skin_profile_form", clear_on_submit=False):
        age_range = st.selectbox(
            "Yaş Aralığı",
            options=AGE_RANGES,
            index=_option_index(saved_age, AGE_RANGES),
            placeholder="Yaş aralığınızı seçin",
        )
        sensitivity = st.selectbox(
            "Hassasiyet Düzeyi",
            options=SENSITIVITY_LEVELS,
            index=_option_index(saved_sensitivity, SENSITIVITY_LEVELS),
            placeholder="Hassasiyet düzeyinizi seçin",
        )
        allergies = st.multiselect(
            "Kaçınılacak İçerikler / Yaygın Alerjiler",
            options=COMMON_ALLERGIES,
            default=[item for item in saved_allergies if item in COMMON_ALLERGIES],
            placeholder="Varsa seçin",
        )
        custom_allergy = st.text_input(
            "Ek Alerji veya Hassasiyet Notu (isteğe bağlı)",
            value=saved_custom_allergy,
            max_chars=MAX_CUSTOM_ALLERGY_LEN,
            placeholder="Örn. lanolin, propolis",
        )
        concerns = st.multiselect(
            "Cilt Bakımı Hedefleri",
            options=CONCERNS,
            default=[item for item in saved_concerns if item in CONCERNS],
            placeholder="Öncelikli hedeflerinizi seçin",
        )
        budget = st.selectbox(
            "Bütçe Tercihi",
            options=BUDGETS,
            index=_option_index(saved_budget, BUDGETS),
            placeholder="Bütçe düzeyinizi seçin",
        )
        submitted = st.form_submit_button(
            "Profili Kaydet",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        try:
            with st.spinner("Cilt profiliniz kaydediliyor..."):
                save_profile(
                    user_id,
                    {
                        "age_range": age_range,
                        "sensitivity": sensitivity,
                        "allergies": allergies,
                        "custom_allergy": custom_allergy,
                        "concerns": concerns,
                        "budget": budget,
                    },
                )
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success("Cilt profiliniz başarıyla kaydedildi.")
            st.caption(
                "Sonraki adım olarak 'Cilt Tipi Testi' sekmesini çözebilir veya "
                "sol menüden analiz modüllerine geçebilirsiniz."
            )


def _count_answered_questions() -> int:
    """Oturumda yanıtlanmış test sorusu sayısını döndürür."""
    answered = 0
    for question in QUESTIONS:
        if st.session_state.get(f"quiz_{question['id']}") is not None:
            answered += 1
    return answered


def _render_next_step_actions() -> None:
    """Test tamamlandıktan sonra sonraki adım yönlendirme düğmelerini gösterir."""
    has_photo_page = Path("pages/2_Fotograf_Analizi.py").exists()
    has_product_page = Path("pages/3_Icerik_Analizi.py").exists()

    if has_photo_page or has_product_page:
        if has_photo_page:
            st.page_link(
                "pages/2_Fotograf_Analizi.py",
                label="Fotoğraf Analizine Geç",
                icon="📷",
                use_container_width=True,
            )
        if has_product_page:
            st.page_link(
                "pages/3_Icerik_Analizi.py",
                label="Ürün Analizine Geç",
                icon="🧴",
                use_container_width=True,
            )
        return

    if st.button(
        "Fotoğraf Analizi veya Ürün Analizine Geç →",
        use_container_width=True,
    ):
        st.info(
            "Sonucunuz kaydedildi; sonraki adımlar için sol menüden "
            "Fotoğraf Analizi veya Ürün Analizi sayfasını seçebilirsiniz.",
            icon="➡️",
        )


def _render_quiz_tab(user_id: int, latest_quiz: dict[str, Any] | None) -> None:
    """10 soruluk cilt tipi testi sekmesini ve sonuç kartını çizer."""
    total_questions = len(QUESTIONS)
    answered_count = _count_answered_questions()

    st.progress(answered_count / total_questions)
    st.caption(f"Cevaplanan: {answered_count}/{total_questions}")

    with st.form("skin_quiz_form", clear_on_submit=False):
        selected_answers: dict[str, int | None] = {}
        for idx, question in enumerate(QUESTIONS, start=1):
            qid = question["id"]
            options = question["options"]
            st.markdown(f"**{idx}. {question['question']}**")
            choice = st.radio(
                label=question["topic"],
                options=list(range(len(options))),
                index=None,
                format_func=lambda opt_idx, opts=options: opts[opt_idx]["label"],
                key=f"quiz_{qid}",
                label_visibility="collapsed",
            )
            selected_answers[qid] = choice

        quiz_submitted = st.form_submit_button(
            "Testi Tamamla ve Sonucu Kaydet",
            type="primary",
            use_container_width=True,
        )

    if quiz_submitted:
        missing = [
            idx
            for idx, question in enumerate(QUESTIONS, start=1)
            if selected_answers.get(question["id"]) is None
        ]
        if missing:
            missing_text = ", ".join(str(num) for num in missing)
            st.warning(
                f"Lütfen tüm soruları yanıtlayın. Eksik sorular: {missing_text}",
                icon="⚠️",
            )
        else:
            completed_answers = {
                qid: int(choice)
                for qid, choice in selected_answers.items()
                if choice is not None
            }
            try:
                with st.spinner("Cilt tipiniz hesaplanıyor ve kaydediliyor..."):
                    calculated = calculate_skin_type(completed_answers)
                    saved = save_quiz_result(user_id, completed_answers, calculated)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.session_state["quiz_just_completed"] = saved
                st.rerun()

    just_completed = st.session_state.get("quiz_just_completed")
    shown_result = just_completed or latest_quiz
    if shown_result is not None:
        st.divider()
        if just_completed is not None:
            st.success(
                "Test tamamlandı ve sonucunuz 'Cilt Profilim' sekmesine kaydedildi."
            )
        _render_skin_type_badge(shown_result)
        _render_next_step_actions()


def render_page() -> None:
    """Cilt Profili sayfasının ana akışını çizer."""
    st.set_page_config(
        page_title="DERMAL – Cilt Profili",
        page_icon="🧪",
        layout="centered",
    )
    init_db()
    user = require_login()
    page_header(
        "Cilt Profili",
        "Cildini tanıyalım; öneriler buna göre şekillenir",
    )

    user_id = int(user["id"])
    profile = get_profile(user_id)
    latest_quiz = get_latest_quiz(user_id)

    tab_profile, tab_quiz = st.tabs(["Cilt Profilim", "Cilt Tipi Testi"])
    with tab_profile:
        _render_profile_tab(user_id, profile, latest_quiz)
    with tab_quiz:
        _render_quiz_tab(user_id, latest_quiz)


def main() -> None:
    """Sayfayı güvenli hata yakalama katmanıyla çalıştırır."""
    try:
        render_page()
    except (RuntimeError, ValueError, OSError):
        st.error(
            "Sayfa yüklenirken beklenmeyen bir sorun oluştu. "
            "Lütfen sayfayı yenileyip tekrar deneyin."
        )


if __name__ == "__main__":
    main()
