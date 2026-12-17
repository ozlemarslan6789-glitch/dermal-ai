"""DERMAL isteğe bağlı fotoğraf yükleme ve genel kozmetik cilt değerlendirme ekranı."""

import sqlite3
from pathlib import Path
from typing import Any

import streamlit as st

from core.ai_client import AIUnavailable
from core.database import init_db
from core.image_utils import ImageValidationError, prepare_safe_image
from core.photo_analyzer import (
    RateLimitExceeded,
    analyze_skin_photo,
    list_photo_analyses,
)
from core.profile import get_latest_quiz, get_profile
from core.ui import page_header, require_login

CONSENT_TEXT = (
    "Fotoğrafımın sunucuda saklanmayacağını, EXIF verilerinin silinerek yalnızca "
    "genel kozmetik özellik analizi için yapay zekâ servisine iletileceğini "
    "onaylıyorum (18+ yaş)"
)

PHOTO_TIPS: tuple[str, ...] = (
    "**Doğal gün ışığı:** Yüzünüze doğrudan pencere ışığı gelen aydınlık bir ortam seçin.",
    "**Filtresiz ve makyajsız:** Renk ve doku değerlendirmesinin şaşmaması için filtre veya makyaj olmadan çekin.",
    "**Net odak:** Kamerayı yüzünüze paralel tutun; aşırı yakın veya bulanık çekimlerden kaçının.",
)

CONTENT_ANALYSIS_PAGE = Path("pages/3_Icerik_Analizi.py")
ROUTINE_PAGE = Path("pages/4_Rutin_Olustur.py")


def build_profile_summary(
    profile: dict[str, Any] | None,
    latest_quiz: dict[str, Any] | None,
) -> dict[str, str]:
    """Kayıtlı profil ve test verilerinden kısa kozmetik özet sözlüğü oluşturur."""
    summary: dict[str, str] = {}
    if latest_quiz and latest_quiz.get("label"):
        summary["Cilt tipi"] = str(latest_quiz["label"])
    if profile:
        if profile.get("sensitivity"):
            summary["Hassasiyet"] = str(profile["sensitivity"])
        concerns = profile.get("concerns") or []
        if concerns:
            summary["Hedefler"] = ", ".join(str(item) for item in concerns[:3])
    return summary


def build_care_focus_items(
    profile: dict[str, Any] | None,
    latest_quiz: dict[str, Any] | None,
) -> list[str]:
    """Profil bilgilerine göre odaklanılabilecek genel kozmetik bakım alanlarını üretir."""
    items: list[str] = [
        "Cilt bariyerini yormayan nazik bir temizleyici ve düzenli nemlendirme rutini oluşturabilirsiniz.",
        "Gündüzleri geniş spektrumlu güneş koruyucu kullanımı genel cilt görünümünü destekleyebilir.",
    ]
    if profile:
        concerns = profile.get("concerns") or []
        if concerns:
            joined = ", ".join(str(item) for item in concerns[:3])
            items.append(f"Seçtiğiniz öncelikler ({joined}) için içerik etiketlerini inceleyebilirsiniz.")
        if profile.get("sensitivity") in ("Yüksek", "Orta"):
            items.append("Hassasiyet bildirdiğiniz için parfümsüz ve düşük tahriş potansiyelli formüllere yönelebilirsiniz.")
    elif latest_quiz and latest_quiz.get("label"):
        items.append(f"Belirlenen cilt tipinize ({latest_quiz['label']}) uygun ürün adımlarını planlayabilirsiniz.")
    return items


def _render_photo_tips() -> None:
    """Fotoğraf çekim ipuçlarını ve özelliğin isteğe bağlı olduğunu gösteren kartı çizer."""
    with st.container(border=True):
        st.markdown("### 📸 Çekim Rehberi (İsteğe Bağlı)")
        st.caption(
            "Fotoğraf yüklemek tamamen isteğe bağlıdır. Profil ve içerik analizi "
            "özelliklerini fotoğraf yüklemeden de kullanabilirsiniz."
        )
        for tip in PHOTO_TIPS:
            st.markdown(f"- {tip}")


def _navigate_or_notify(target_page: Path, module_name: str) -> None:
    """Hedef sayfa mevcutsa geçiş yapar, değilse bilgilendirici mesaj gösterir."""
    if target_page.exists():
        st.switch_page(str(target_page))
    else:
        st.info(
            f"{module_name} ekranı sonraki fazda eklenecektir. "
            "Şimdilik sol menüdeki mevcut modüllerden devam edebilirsiniz.",
            icon="ℹ️",
        )


def _render_analysis_result_card(
    analysis_data: dict[str, Any],
    profile: dict[str, Any] | None,
    latest_quiz: dict[str, Any] | None,
) -> None:
    """Analiz sonuçları kartını ve sonraki adım yönlendirme düğmelerini çizer."""
    with st.container(border=True):
        st.markdown("### ✨ Analiz Sonuçları")
        st.markdown("**Genel Gözlemler**")
        st.write(analysis_data.get("result", ""))

        if analysis_data.get("filtered"):
            st.caption(
                "Güvenlik ilkesi gereği yanıt yalnızca genel kozmetik bilgilendirme "
                "sınırları içinde sadeleştirilmiştir."
            )

        st.markdown("**Odaklanılabilecek Bakım Alanları**")
        for focus_item in build_care_focus_items(profile, latest_quiz):
            st.markdown(f"- {focus_item}")

        st.divider()
        col_left, col_right = st.columns(2)
        with col_left:
            if st.button(
                "🧴 İçerik Analizine Git",
                use_container_width=True,
                key="goto_content_analysis",
            ):
                _navigate_or_notify(CONTENT_ANALYSIS_PAGE, "Ürün İçerik Analizi")
        with col_right:
            if st.button(
                "🗓️ Rutin Oluştur",
                use_container_width=True,
                key="goto_routine_builder",
            ):
                _navigate_or_notify(ROUTINE_PAGE, "Kişisel Bakım Rutini")


def _render_history_section(user_id: int) -> None:
    """Kullanıcının geçmiş fotoğraf değerlendirmelerinin metin özetlerini listeler."""
    st.divider()
    st.markdown("### 🗂️ Geçmiş Değerlendirme Özetleri")
    st.caption("Gizliliğiniz için yalnızca metin özetleri saklanır; fotoğraflar tutulmaz.")

    try:
        history = list_photo_analyses(user_id, limit=10)
    except (sqlite3.Error, ValueError, OSError):
        st.warning("Geçmiş değerlendirmeler şu anda yüklenemedi.", icon="⚠️")
        return

    if not history:
        st.info("Henüz kaydedilmiş fotoğraf değerlendirme özeti bulunmuyor.", icon="📄")
        return

    for item in history:
        created_at = item.get("created_at", "")
        with st.container(border=True):
            st.caption(f"Tarih: {created_at}")
            st.write(item.get("result", ""))


def main() -> None:
    """Fotoğraf yükleme, açık rıza ve AI genel cilt değerlendirme sayfasını çalıştırır."""
    init_db()
    user = require_login()
    user_id = int(user["id"])

    page_header(
        "Fotoğraf ile Genel Cilt Değerlendirmesi",
        "İsteğe bağlı görsel kozmetik ön değerlendirme",
    )

    profile = get_profile(user_id)
    latest_quiz = get_latest_quiz(user_id)

    _render_photo_tips()

    st.markdown("### 🛡️ Zorunlu Açık Rıza")
    consent_given = st.checkbox(
        CONSENT_TEXT,
        value=False,
        key="photo_explicit_consent",
    )

    if not consent_given:
        st.info(
            "Fotoğraf yükleme alanını etkinleştirmek için yukarıdaki açık rıza "
            "onay kutusunu işaretlemeniz gerekir.",
            icon="🔒",
        )

    uploaded_file = st.file_uploader(
        "Yüz/cilt fotoğrafı seçin (JPG veya PNG, en fazla 5 MB)",
        type=["jpg", "jpeg", "png"],
        disabled=not consent_given,
        key="skin_photo_uploader",
    )

    if (
        consent_given
        and uploaded_file is not None
        and st.button("Görseli Değerlendir", type="primary", use_container_width=True)
    ):
        try:
            with st.spinner("Görsel güvenli işleniyor ve değerlendiriliyor..."):
                safe_image_bytes = prepare_safe_image(uploaded_file)
                profile_summary = build_profile_summary(profile, latest_quiz)
                analysis_data = analyze_skin_photo(
                    user_id,
                    safe_image_bytes,
                    profile_summary,
                )
            st.session_state["last_photo_analysis"] = analysis_data
            st.success("Değerlendirme tamamlandı. Görsel sunucuda saklanmadı.", icon="✅")
        except ImageValidationError as exc:
            st.warning(str(exc), icon="⚠️")
        except RateLimitExceeded as exc:
            st.warning(str(exc), icon="⏳")
        except AIUnavailable:
            st.info(
                "Yapay zekâ servisi şu anda kullanılamıyor (API anahtarı eksik "
                "veya servis geçici olarak erişilemez durumda). Lütfen daha sonra "
                "tekrar deneyin.",
                icon="🤖",
            )
        except (sqlite3.Error, ValueError, RuntimeError, OSError):
            st.error(
                "Değerlendirme sırasında beklenmeyen bir sorun oluştu. Lütfen tekrar deneyin.",
                icon="⚠️",
            )

    last_analysis = st.session_state.get("last_photo_analysis")
    if isinstance(last_analysis, dict) and last_analysis.get("result"):
        _render_analysis_result_card(last_analysis, profile, latest_quiz)

    _render_history_section(user_id)


if __name__ == "__main__":
    main()
