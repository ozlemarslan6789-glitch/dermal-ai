"""DERMAL güvenli, bağlamsal ve çevrimdışı yedekli cilt bakımı sohbet asistanı ekranı."""

import sqlite3
from typing import Any

import streamlit as st

from core.assistant import (
    build_safe_context,
    chat_reply,
    clear_chat_history,
    get_chat_history,
)
from core.database import init_db
from core.security import MAX_CHAT_LEN
from core.ui import page_header, require_login

# Hazır örnek sorular (tek tıkla sohbet başlatma)
SAMPLE_QUESTIONS: tuple[str, ...] = (
    "Niacinamide ve C vitamini birlikte kullanılır mı?",
    "Sabah rutinimde sıralama nasıl olmalı?",
    "Alerjilerime göre nelere dikkat etmeliyim?",
)

VISIBLE_HISTORY_LIMIT = 20


def _render_scope_banner() -> None:
    """Asistanın kapsam sınırlarını ve güvenlik kurallarını üst bantta hatırlatır."""
    with st.container(border=True):
        st.markdown("**🛡️ Kapsam ve Güvenlik Hatırlatması**")
        st.caption(
            "Bu asistan yalnızca genel cilt bakımı, ürün içerikleri ve rutin sıralaması "
            "hakkında bilgi verir. Teşhis koymaz, ilaç veya tedavi önermez. "
            "Kanama, iltihap, şiddetli ağrı veya hızla değişen ben gibi durumlarda "
            "yapay zekâ çağrılmadan doğrudan dermatoloji uzmanına yönlendirilirsiniz."
        )


def _render_sample_questions(user_id: int) -> str | None:
    """Üç hazır örnek soru düğmesini çizer ve tıklanan soruyu döndürür."""
    st.markdown("**💡 Hızlı Başlangıç Soruları**")
    cols = st.columns(len(SAMPLE_QUESTIONS))
    selected: str | None = None
    for idx, (col, question) in enumerate(zip(cols, SAMPLE_QUESTIONS, strict=True)):
        with col:
            if st.button(
                question,
                key=f"sample_chat_q_{idx}",
                use_container_width=True,
            ):
                selected = question
    return selected


def _process_question(user_id: int, question: str) -> None:
    """Soruyu güvenli sohbet motoruna iletir ve sonucu kullanıcıya yansıtır."""
    with st.spinner("Yanıt hazırlanıyor..."):
        result: dict[str, Any] = chat_reply(user_id, question)

    status = str(result.get("status") or "")
    if status == "rate_limited":
        st.warning(str(result.get("reply") or ""), icon="⏳")
        return
    if status == "empty":
        st.info(str(result.get("reply") or ""), icon="💬")
        return

    if status == "red_flag":
        st.session_state["chat_notice"] = (
            "warning",
            (
                "Acil veya tıbbi değerlendirme gerektirebilecek bir ifade algılandığı için "
                "yapay zekâ çağrılmadan dermatoloji yönlendirmesi yapıldı."
            ),
        )
    elif status == "offline":
        st.session_state["chat_notice"] = (
            "info",
            "Yapay zekâ servisine ulaşılamadığı için çevrimdışı özet modunda yanıt verildi.",
        )
    elif status == "injection":
        st.session_state["chat_notice"] = (
            "warning",
            "Güvenlik kuralları gereği yalnızca genel cilt bakımı sorularını yanıtlayabilirim.",
        )
    else:
        st.session_state.pop("chat_notice", None)

    st.rerun()


def _render_chat_history(history: list[dict[str, Any]]) -> None:
    """Son 20 sohbet mesajını st.chat_message baloncuklarıyla çizer."""
    if not history:
        st.info(
            "Henüz bir sohbet mesajı yok. Yukarıdaki hazır sorulardan birine "
            "tıklayabilir veya aşağıdaki kutuya kendi sorunu yazabilirsin.",
            icon="💬",
        )
        return

    for msg in history:
        role = "user" if msg.get("role") == "user" else "assistant"
        with st.chat_message(role):
            st.markdown(str(msg.get("content") or ""))


def render_chat_page() -> None:
    """Sohbet asistanı sayfasının ana arayüzünü çizer."""
    init_db()
    user = require_login()
    user_id = int(user["id"])

    page_header(
        "Cilt Bakımı Sohbet Asistanı",
        "İçerikler ve günlük bakım rutinin hakkında soru sor",
    )

    _render_scope_banner()

    # Anonim profil bağlamı özeti (PII içermez)
    try:
        safe_context = build_safe_context(user_id)
        with st.expander("📋 Asistana Aktarılan Anonim Profil Özeti (Kişisel Veri Yok)"):
            st.text(safe_context)
    except (sqlite3.Error, ValueError, OSError):
        pass

    notice = st.session_state.pop("chat_notice", None)
    if isinstance(notice, tuple) and len(notice) == 2:
        level, msg = notice
        if level == "warning":
            st.warning(msg, icon="⚠️")
        elif level == "success":
            st.success(msg, icon="✅")
        else:
            st.info(msg, icon="ℹ️")

    selected_sample = _render_sample_questions(user_id)

    col_info, col_clear = st.columns([3, 1])
    with col_info:
        st.caption(
            f"Son {VISIBLE_HISTORY_LIMIT} mesaj gösterilir; veritabanında en fazla 200 satır saklanır."
        )
    with col_clear:
        if st.button(
            "🗑️ Sohbet Geçmişini Temizle",
            key="clear_chat_history_btn",
            use_container_width=True,
        ):
            clear_chat_history(user_id)
            st.session_state["chat_notice"] = ("success", "Sohbet geçmişi temizlendi.")
            st.rerun()

    st.divider()

    history = get_chat_history(user_id, limit=VISIBLE_HISTORY_LIMIT)
    _render_chat_history(history)

    # İçerik Analizi sayfasından gelen hazır soru varsa otomatik işle
    prefill = st.session_state.pop("chat_prefill", None)
    if isinstance(prefill, str) and prefill.strip():
        _process_question(user_id, prefill.strip())
        return

    if selected_sample:
        _process_question(user_id, selected_sample)
        return

    user_prompt = st.chat_input(
        "Sorunu yaz (en fazla 500 karakter)...",
        max_chars=MAX_CHAT_LEN,
    )
    if user_prompt:
        _process_question(user_id, user_prompt)


def main() -> None:
    """Sayfayı güvenli hata yakalama katmanıyla çalıştırır."""
    try:
        render_chat_page()
    except (sqlite3.Error, RuntimeError, ValueError, OSError):
        st.error(
            "Sohbet asistanı yüklenirken beklenmeyen bir sorun oluştu. "
            "Lütfen sayfayı yenileyip tekrar deneyin."
        )


if __name__ == "__main__":
    main()
