"""DERMAL profil bilgileri, parola güncelleme, veri dışa aktarma ve hesap silme ekranı."""

import json
from typing import Any

import streamlit as st

from core.account import (
    change_password,
    delete_user_account,
    export_user_data,
    get_plan_limits,
    get_user_summary,
    update_display_name,
)
from core.database import init_db
from core.security import MAX_NAME_LEN, MAX_PASSWORD_BYTES, MIN_PASSWORD_CHARS
from core.ui import logout, page_header, require_login


def _render_plan_badge(plan: str) -> None:
    """Aktif üyelik planını ikon, renk ve metin içeren rozet olarak gösterir."""
    limits = get_plan_limits(plan)
    label = str(limits.get("label", "Ücretsiz Başlangıç"))
    if limits.get("plan") == "premium":
        st.success(f"👑 Aktif Üyelik: **{label}**")
    else:
        st.info(f"🌱 Aktif Üyelik: **{label}**")


def _render_account_info_section(user_id: int, summary: dict[str, Any]) -> None:
    """Bölüm 1: Salt okunur e-posta, üyelik rozeti ve görünen ad güncelleme formu."""
    st.markdown("### 1. Hesap Bilgileri")
    with st.container(border=True):
        _render_plan_badge(str(summary.get("plan", "free")))

        st.text_input(
            "E-posta adresi",
            value=str(summary.get("email", "")),
            disabled=True,
            help="E-posta adresiniz hesap kimliğinizdir ve değiştirilemez.",
        )

        with st.form("update_display_name_form"):
            new_name = st.text_input(
                "Görünen ad",
                value=str(summary.get("display_name", "")),
                max_chars=MAX_NAME_LEN,
                help=f"En fazla {MAX_NAME_LEN} karakter.",
            )
            submitted = st.form_submit_button("Görünen Adı Güncelle", use_container_width=True)

        if submitted:
            with st.spinner("Görünen ad güncelleniyor..."):
                result = update_display_name(user_id, new_name)
            if result.ok:
                if isinstance(st.session_state.get("user"), dict) and result.data:
                    st.session_state["user"]["display_name"] = result.data["display_name"]
                st.success(result.message)
            else:
                st.error(result.message)


def _render_security_section(user_id: int) -> None:
    """Bölüm 2: Mevcut parola doğrulamalı yeni parola belirleme formu."""
    st.markdown("### 2. Güvenlik ve Parola")
    with st.container(border=True):
        with st.form("change_password_form", clear_on_submit=True):
            current_password = st.text_input(
                "Mevcut parola",
                type="password",
            )
            new_password = st.text_input(
                "Yeni parola",
                type="password",
                help=(
                    f"En az {MIN_PASSWORD_CHARS} karakter ve UTF-8 olarak "
                    f"en fazla {MAX_PASSWORD_BYTES} bayt olmalıdır."
                ),
            )
            confirm_password = st.text_input(
                "Yeni parola (tekrar)",
                type="password",
            )
            submitted = st.form_submit_button("Parolayı Güncelle", use_container_width=True)

        if submitted:
            if new_password != confirm_password:
                st.error("Yeni parolalar birbiriyle eşleşmiyor.")
                return

            with st.spinner("Parola güncelleniyor..."):
                result = change_password(user_id, current_password, new_password)
            if result.ok:
                st.success(result.message)
            else:
                st.error(result.message)


def _render_privacy_and_delete_section(user_id: int) -> None:
    """Bölüm 3: KVKK veri dışa aktarma ve çift onaylı kalıcı hesap silme alanı."""
    st.markdown("### 3. Veri Gizliliği ve Hesap Silme")

    with st.container(border=True):
        st.markdown("#### Verilerimi İndir")
        st.caption(
            "Hesabınıza ait profil, cilt testi, analiz, rutin, ilerleme ve sohbet "
            "kayıtlarını JSON biçiminde indirebilirsiniz. Parola özetiniz dışa "
            "aktarıma dahil edilmez."
        )
        exported = export_user_data(user_id)
        json_payload = json.dumps(exported, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 Verilerimi JSON Olarak İndir",
            data=json_payload.encode("utf-8"),
            file_name=f"dermal_verilerim_{user_id}.json",
            mime="application/json",
            use_container_width=True,
        )

    st.markdown("")
    with st.container(border=True):
        st.error(
            "⚠️ **Tehlikeli Bölge:** Hesabınızı sildiğinizde tüm profil, test, analiz, "
            "rutin ve sohbet kayıtlarınız kalıcı olarak silinir. Bu işlem geri alınamaz."
        )
        confirm_delete = st.checkbox(
            "Hesabımı ve tüm verilerimi kalıcı olarak silmek istediğimi onaylıyorum.",
            key="confirm_account_delete",
        )
        delete_password = st.text_input(
            "Onay için parolanızı girin",
            type="password",
            key="delete_account_password",
        )
        if st.button(
            "🗑️ Hesabımı Kalıcı Olarak Sil",
            use_container_width=True,
            key="delete_account_btn",
        ):
            if not confirm_delete:
                st.warning("Devam etmek için lütfen kalıcı silme onay kutusunu işaretleyin.")
                return

            with st.spinner("Hesabınız siliniyor..."):
                result = delete_user_account(user_id, delete_password)
            if result.ok:
                logout()
                st.success(result.message)
                st.rerun()
            else:
                st.error(result.message)


def render_page() -> None:
    """Profil ve Hesap Ayarları sayfasının ana akışını çizer."""
    st.set_page_config(
        page_title="DERMAL – Profil ve Hesap Ayarları",
        page_icon="⚙️",
        layout="centered",
    )
    init_db()
    user = require_login()
    page_header(
        "Profil ve Hesap Ayarları",
        "Hesap bilgilerini, güvenlik tercihlerini ve verilerini yönet",
    )

    user_id = int(user["id"])
    summary = get_user_summary(user_id)
    if summary is None:
        logout()
        st.warning("Oturum bilgisi bulunamadı. Lütfen yeniden giriş yapın.")
        st.stop()
        return

    _render_account_info_section(user_id, summary)
    _render_security_section(user_id)
    _render_privacy_and_delete_section(user_id)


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
