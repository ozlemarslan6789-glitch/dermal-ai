"""DERMAL üyelik planları, yapay zekâ kota takibi ve demo plan geçiş ekranı."""

from typing import Any

import streamlit as st

from core.account import (
    get_ai_usage_summary,
    get_plan_limits,
    get_user_summary,
    update_user_plan,
)
from core.database import init_db
from core.ui import logout, page_header, require_login


def _render_active_plan_badge(plan: str, label: str) -> None:
    """Aktif üyelik planını renk, ikon ve metin içeren rozet olarak gösterir."""
    if plan == "premium":
        st.success(f"👑 Aktif Plan: **{label}**")
    else:
        st.info(f"🌱 Aktif Plan: **{label}**")


def _render_usage_section(usage: dict[str, Any]) -> None:
    """Yapay zekâ sohbet ve fotoğraf analizi kullanım sayaçlarını gösterir."""
    st.markdown("### Güncel Kullanım ve Kota Durumu")
    with st.container(border=True):
        current_plan = str(usage.get("plan", "free"))
        label = str(usage.get("label", "Ücretsiz Başlangıç"))
        _render_active_plan_badge(current_plan, label)

        chat_used = int(usage.get("chat_used_today", 0))
        chat_limit = int(usage.get("chat_limit", 3))
        photo_used = int(usage.get("photo_used_week", 0))
        photo_limit = usage.get("photo_limit")

        col_chat, col_photo = st.columns(2)
        with col_chat:
            st.markdown("**AI Sohbet Asistanı (Günlük)**")
            st.write(f"Bugün kullanılan: **{chat_used} / {chat_limit}**")
            chat_ratio = min(chat_used / max(chat_limit, 1), 1.0)
            st.progress(chat_ratio)

        with col_photo:
            st.markdown("**Fotoğraf Analizi (Haftalık)**")
            if photo_limit is None:
                st.write(f"Bu hafta kullanılan: **{photo_used} / Sınırsız**")
                st.caption("Premium planda haftalık fotoğraf analizi sınırı yoktur.")
            else:
                limit_val = int(photo_limit)
                st.write(f"Bu hafta kullanılan: **{photo_used} / {limit_val}**")
                photo_ratio = min(photo_used / max(limit_val, 1), 1.0)
                st.progress(photo_ratio)

        st.caption(
            "Not: Bu ekrandaki plan geçişi demo/simülasyon amaçlıdır; "
            "gerçek bir ödeme işlemi yapılmaz."
        )


def _switch_plan(user_id: int, target_plan: str) -> None:
    """Kullanıcının planını günceller, oturumu tazeler ve ekranı yeniler."""
    with st.spinner("Üyelik planınız güncelleniyor..."):
        result = update_user_plan(user_id, target_plan)
    if result.ok:
        if isinstance(st.session_state.get("user"), dict):
            st.session_state["user"]["plan"] = target_plan
        st.success(result.message)
        st.rerun()
    else:
        st.error(result.message)


def _render_plan_cards(user_id: int, current_plan: str) -> None:
    """Ücretsiz Başlangıç ve DERMAL Premium karşılaştırma kartlarını çizer."""
    st.markdown("### Planları Karşılaştır")
    free_limits = get_plan_limits("free")
    premium_limits = get_plan_limits("premium")

    col_free, col_premium = st.columns(2)

    with col_free:
        with st.container(border=True):
            st.markdown(f"#### 🌱 {free_limits['label']}")
            if current_plan == "free":
                st.info("✅ Mevcut Planınız")
            else:
                st.caption("Temel başlangıç özellikleri")

            st.markdown(
                f"""
- **Günlük AI Sohbet:** {free_limits['daily_chat_limit']} mesaj
- **Haftalık Fotoğraf Analizi:** {free_limits['weekly_photo_limit']} analiz
- **Cilt Testi & INCI Analizi:** Sınırsız
- **Bakım Rutini:** {free_limits['routine_tier']}
- **Gelişmiş Değer Dışa Aktarımı:** Yok
- **Yanıt Önceliği:** Standart
                """.strip()
            )
            st.markdown("")
            if current_plan == "free":
                st.button(
                    "Aktif Planınız",
                    key="btn_free_active",
                    disabled=True,
                    use_container_width=True,
                )
            else:
                if st.button(
                    "Ücretsiz Plana Geç (Demo)",
                    key="btn_switch_to_free",
                    use_container_width=True,
                ):
                    _switch_plan(user_id, "free")

    with col_premium:
        with st.container(border=True):
            st.markdown(f"#### 👑 {premium_limits['label']}")
            if current_plan == "premium":
                st.success("✅ Mevcut Planınız")
            else:
                st.caption("Genişletilmiş yapay zekâ ve dışa aktarım kotaları")

            st.markdown(
                f"""
- **Günlük AI Sohbet:** {premium_limits['daily_chat_limit']} mesaj
- **Haftalık Fotoğraf Analizi:** Sınırsız
- **Cilt Testi & INCI Analizi:** Sınırsız
- **Bakım Rutini:** {premium_limits['routine_tier']}
- **Gelişmiş Değer Dışa Aktarımı:** Var
- **Yanıt Önceliği:** Öncelikli
                """.strip()
            )
            st.markdown("")
            if current_plan == "premium":
                st.button(
                    "Aktif Planınız",
                    key="btn_premium_active",
                    disabled=True,
                    use_container_width=True,
                )
            else:
                if st.button(
                    "DERMAL Premium'a Geç (Demo)",
                    key="btn_switch_to_premium",
                    type="primary",
                    use_container_width=True,
                ):
                    _switch_plan(user_id, "premium")


def _render_quota_table() -> None:
    """Planlar arası özellik ve kota özet tablosunu gösterir."""
    st.markdown("### Özellik ve Kota Özeti")
    st.markdown(
        """
| Özellik | Ücretsiz Başlangıç | DERMAL Premium |
| :--- | :--- | :--- |
| Günlük AI Sohbet Mesajı | 3 mesaj | 50 mesaj |
| Haftalık Fotoğraf Analizi | 1 analiz | Sınırsız |
| Cilt Tipi Testi | Sınırsız | Sınırsız |
| INCI İçerik Analizi | Sınırsız | Sınırsız |
| Bakım Rutini | Temel sabah/akşam rutini | Gelişmiş haftalık rutin & dışa aktarım |
| Öncelikli Yanıt | Standart | Öncelikli |
        """.strip()
    )


def _render_faq_section() -> None:
    """Sıkça sorulan sorular (4 kısa madde) bölümünü çizer."""
    st.markdown("### Sıkça Sorulan Sorular")
    with st.expander("1. DERMAL tıbbi teşhis veya tedavi hizmeti sunar mı?"):
        st.write(
            "Hayır. DERMAL yalnızca genel cilt bakımı ve kozmetik içerik bilgilendirmesi "
            "sunar; tıbbi teşhis, hastalık adı, ilaç veya tedavi önerisi yapmaz."
        )
    with st.expander("2. Premium geçişi gerçek bir ödeme gerektirir mi?"):
        st.write(
            "Hayır. Bu uygulamadaki Premium üyelik geçişi demo/simülasyon amaçlıdır. "
            "Herhangi bir kart bilgisi veya ödeme alınmadan tek tıkla test edebilirsiniz."
        )
    with st.expander("3. Planımı istediğim zaman değiştirebilir veya iptal edebilir miyim?"):
        st.write(
            "Evet. İstediğiniz zaman tek tıkla Ücretsiz Başlangıç planına geri "
            "dönebilirsiniz; geçmiş analiz ve profil verileriniz silinmez."
        )
    with st.expander("4. Verilerimi nasıl indirebilir veya hesabımı silebilir miyim?"):
        st.write(
            "Profil ve Hesap Ayarları sayfasından tüm verilerinizi JSON biçiminde "
            "indirebilir ya da onay vererek hesabınızı ve tüm kayıtlarınızı kalıcı olarak silebilirsiniz."
        )


def render_page() -> None:
    """Premium Üyelik sayfasının ana akışını çizer."""
    st.set_page_config(
        page_title="DERMAL – Premium Üyelik",
        page_icon="👑",
        layout="centered",
    )
    init_db()
    user = require_login()
    page_header(
        "Premium Üyelik",
        "İhtiyacına uygun planı incele ve özellik sınırlarını karşılaştır",
    )

    user_id = int(user["id"])
    summary = get_user_summary(user_id)
    if summary is None:
        logout()
        st.warning("Oturum bilgisi bulunamadı. Lütfen yeniden giriş yapın.")
        st.stop()
        return

    usage = get_ai_usage_summary(user_id)
    _render_usage_section(usage)
    _render_plan_cards(user_id, str(usage.get("plan", "free")))
    _render_quota_table()
    _render_faq_section()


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
