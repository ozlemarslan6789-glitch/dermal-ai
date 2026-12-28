"""DERMAL ortak arayüz bileşenleri ve oturum koruma yardımcıları."""

from typing import Any

import streamlit as st

# Her sayfada gösterilmesi zorunlu sabit bilgilendirme metni
DISCLAIMER_TEXT = (
    "DERMAL genel bilgilendirme amaçlıdır; tıbbi teşhis ve tedavi önerisi değildir."
)


def disclaimer() -> str:
    """Sayfada sabit tıbbi sorumluluk reddi uyarı bandını gösterir."""
    st.info(DISCLAIMER_TEXT, icon="ℹ️")
    return DISCLAIMER_TEXT


def page_header(title: str, subtitle: str | None = None) -> None:
    """Sabit uyarı bandını ve sayfadaki tek ana başlık hiyerarşisini çizer."""
    disclaimer()
    st.title(title)
    if subtitle:
        st.subheader(subtitle)


def require_login() -> dict[str, Any]:
    """Aktif kullanıcı oturumunu doğrular; giriş yoksa uyarı gösterip akışı durdurur."""
    user = st.session_state.get("user")
    if not isinstance(user, dict) or "id" not in user:
        st.warning(
            "Bu sayfayı görüntülemek için lütfen ana sayfadan giriş yapın.",
            icon="🔒",
        )
        st.stop()
        return {}
    return user


def logout() -> None:
    """Aktif kullanıcı oturumunu ve geçici ekran durumunu güvenli biçimde temizler."""
    st.session_state.clear()
