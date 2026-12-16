"""DERMAL ortak arayüz bileşenleri."""

import streamlit as st

# Her sayfada gösterilmesi zorunlu sabit bilgilendirme metni
DISCLAIMER_TEXT = (
    "DERMAL genel bilgilendirme amaçlıdır; tıbbi teşhis ve tedavi önerisi değildir."
)


def disclaimer() -> str:
    """Sayfada sabit tıbbi sorumluluk reddi uyarı bandını gösterir."""
    st.info(DISCLAIMER_TEXT, icon="ℹ️")
    return DISCLAIMER_TEXT
