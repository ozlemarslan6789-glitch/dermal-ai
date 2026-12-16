"""DERMAL ana giriş ve açılış ekranı."""

import streamlit as st

from core.ui import disclaimer

# Üç adımlı değer önerisi kartlarının içerikleri
VALUE_STEPS = (
    (
        "1. Cilt Profili",
        (
            "Kısa sorularla cilt tipinizi ve önceliklerinizi genel hatlarıyla "
            "tanımanıza yardımcı olabilir."
        ),
    ),
    (
        "2. İçerik & Fotoğraf Analizi",
        (
            "Kozmetik ürün içeriklerini (INCI) ve isteğe bağlı fotoğraf üzerinden "
            "genel cilt özelliklerini inceleyebilir."
        ),
    ),
    (
        "3. Kişisel Rutin",
        (
            "Profilinize genellikle uyum sağlayabilecek sabah ve akşam bakım "
            "adımlarını düzenli şekilde sunabilir."
        ),
    ),
)


def render_home() -> None:
    """Açılış ekranını ve üç adımlı değer özetini çizer."""
    st.set_page_config(
        page_title="DERMAL – Cilt Bakımı Bilgilendirme Rehberi",
        page_icon="🌿",
        layout="centered",
    )

    # Sabit bilgilendirme ve sorumluluk reddi bandı
    disclaimer()

    # Sayfadaki tek ana başlık (hiyerarşi kuralı)
    st.title("🌿 DERMAL")
    st.subheader(
        "Kişiselleştirilmiş Cilt Bakımı ve Kozmetik İçerik Bilgilendirme Rehberi"
    )
    st.write(
        "DERMAL, kozmetik ürün içeriklerini daha kolay anlamanıza ve kendi cilt "
        "bakım rutininizi planlamanıza yardımcı olmak için tasarlanmış genel bir "
        "bilgilendirme uygulamasıdır."
    )

    st.divider()
    st.markdown("### Nasıl Çalışır?")

    # 3 adımlı değer özeti (mobilde otomatik alt alta dizilir)
    columns = st.columns(len(VALUE_STEPS))
    for column, (step_title, step_description) in zip(
        columns, VALUE_STEPS, strict=True
    ):
        with column, st.container(border=True):
            st.markdown(f"**{step_title}**")
            st.caption(step_description)


def main() -> None:
    """Uygulamayı güvenli hata yakalama katmanıyla çalıştırır."""
    try:
        render_home()
    except (RuntimeError, ValueError, OSError):
        st.error(
            "Sayfa yüklenirken beklenmeyen bir sorun oluştu. "
            "Lütfen sayfayı yenileyip tekrar deneyin."
        )


if __name__ == "__main__":
    main()
