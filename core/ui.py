"""DERMAL ortak arayüz bileşenleri, tema enjeksiyonu ve oturum koruma yardımcıları."""

import base64
from html import escape
from pathlib import Path
from typing import Any

import streamlit as st

# Her sayfada gösterilmesi zorunlu sabit bilgilendirme metni
DISCLAIMER_TEXT = (
    "DERMAL genel bilgilendirme amaçlıdır; tıbbi teşhis ve tedavi önerisi değildir."
)

# Proje kökündeki varlık (asset) yolları
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_THEME_CSS_PATH = _PROJECT_ROOT / "assets" / "dermal_theme.css"
_IMG_DIR = _PROJECT_ROOT / "assets" / "img"
_IMAGE_URI_CACHE: dict[str, str] = {}
_CSS_CACHE: str | None = None


def image_data_uri(filename: str) -> str:
    """assets/img altındaki görseli HTML içinde kullanılmak üzere base64 URI'ye çevirir."""
    if filename in _IMAGE_URI_CACHE:
        return _IMAGE_URI_CACHE[filename]

    file_path = _IMG_DIR / filename
    if not file_path.is_file():
        return ""

    suffix = file_path.suffix.lower()
    mime = "image/svg+xml" if suffix == ".svg" else "image/png"
    try:
        encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
    except OSError:
        return ""

    uri = f"data:{mime};base64,{encoded}"
    _IMAGE_URI_CACHE[filename] = uri
    return uri


def inject_theme() -> None:
    """HTML/CSS şablonundan gelen pembe-lila-mor DERMAL temasını sayfaya uygular."""
    global _CSS_CACHE
    if _CSS_CACHE is None:
        try:
            _CSS_CACHE = _THEME_CSS_PATH.read_text(encoding="utf-8")
        except OSError:
            _CSS_CACHE = ""

    if _CSS_CACHE:
        st.markdown(f"<style>{_CSS_CACHE}</style>", unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    """Yan menüde (sidebar) DERMAL logosu, kullanıcı rozeti ve bilgilendirme kartını çizer."""
    lotus_uri = image_data_uri("lotus.svg")
    logo_html = (
        f'<img src="{lotus_uri}" alt="DERMAL" />' if lotus_uri else "<span>🪷</span>"
    )
    st.sidebar.markdown(
        f"""
        <div class="dermal-sidebar-brand">
            {logo_html}
            <b>DERMAL</b>
            <small>Akıllı Cilt Bakım Asistanınız</small>
        </div>
        """,
        unsafe_allow_html=True,
    )

    user = st.session_state.get("user") if hasattr(st, "session_state") else None
    if isinstance(user, dict) and "id" in user:
        display_name = escape(str(user.get("display_name") or "Kullanıcı"))
        plan = str(user.get("plan") or "free")
        if plan != "premium":
            st.sidebar.markdown(
                """
                <div class="dermal-sidebar-premium">
                    <div class="crown">♛</div>
                    <b>Premium ile daha fazlasını keşfet!</b>
                    <p>Kişisel bakım deneyimini bir üst seviyeye taşı.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        plan_label = "⭐ Premium Üye" if plan == "premium" else "🌱 Ücretsiz Plan"
        st.sidebar.caption(f"👤 **{display_name}** · {plan_label}")


def disclaimer() -> str:
    """Sayfada sabit tıbbi sorumluluk reddi uyarı bandını gösterir."""
    st.info(DISCLAIMER_TEXT, icon="ℹ️")
    return DISCLAIMER_TEXT


def page_header(title: str, subtitle: str | None = None) -> None:
    """Temayı uygular, sabit uyarı bandını ve sayfadaki ana başlık hiyerarşisini çizer."""
    inject_theme()
    render_sidebar_brand()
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
