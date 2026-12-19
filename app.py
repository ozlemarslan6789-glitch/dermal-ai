"""DERMAL açılış, güvenlik/rıza bilgilendirmesi ve kayıt/giriş ekranı."""

from typing import Any

import streamlit as st

from core.auth import login, register
from core.database import init_db
from core.profile import get_latest_quiz, get_profile
from core.routine import get_user_routines
from core.security import MAX_EMAIL_LEN, MAX_NAME_LEN, MAX_PASSWORD_BYTES
from core.ui import logout, page_header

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

# Giriş yapan kullanıcıya gösterilecek modül yönlendirme özeti
MODULE_GUIDE = (
    ("🧪 Cilt Profili", "Cilt tipinizi ve hassasiyet önceliklerinizi belirleyin."),
    (
        "📷 Fotoğraf Analizi",
        "İsteğe bağlı fotoğrafla genel cilt özelliklerini inceleyin.",
    ),
    (
        "🧴 Ürün İçerik Analizi",
        "INCI etiketlerini ayrıştırın ve kişiselleştirilmiş önerileri görün.",
    ),
    ("🗓️ Bakım Rutini", "Sabah ve akşam bakım adımlarınızı planlayın."),
    (
        "📈 Değer & İlerleme",
        "Zaman içindeki rutin uyumunuzu ve notlarınızı takip edin.",
    ),
    (
        "💬 Sohbet Asistanı",
        "Genel cilt bakımı sorularınız için korumalı asistana danışın.",
    ),
)


def _render_value_steps() -> None:
    """Üç adımlı uygulama değer özetini kartlar halinde çizer."""
    st.markdown("### Nasıl Çalışır?")
    columns = st.columns(len(VALUE_STEPS))
    for column, (step_title, step_description) in zip(
        columns, VALUE_STEPS, strict=True
    ):
        with column, st.container(border=True):
            st.markdown(f"**{step_title}**")
            st.caption(step_description)


def _render_security_notice() -> None:
    """Kayıt ve giriş öncesinde güvenlik, veri gizliliği ve 18+ bilgilendirme kartını çizer."""
    with st.container(border=True):
        st.markdown("### 🛡️ Güvenlik ve Veri Bilgilendirmesi")
        st.markdown(
            "- **Tıbbi Sınır:** DERMAL yalnızca genel kozmetik ve cilt bakımı "
            "bilgilendirmesi sunar; hastalık teşhisi, ilaç veya tedavi önerisi yapmaz.\n"
            "- **Veri Güvenliği:** Hesap bilgileriniz yerel veritabanında tutulur; "
            "parolanız düz metin olarak kaydedilmez, `bcrypt` ile şifrelenerek saklanır.\n"
            "- **Yaş Beyanı:** Uygulama **18 yaş ve üzeri** kullanıcılar için "
            "tasarlanmıştır."
        )


def _render_auth_tabs() -> None:
    """Giriş Yap ve Kayıt Ol sekmelerindeki st.form formlarını yönetir."""
    login_tab, register_tab = st.tabs(["Giriş Yap", "Kayıt Ol"])

    with login_tab, st.form("login_form", clear_on_submit=False):
        login_email = st.text_input(
            "E-posta Adresi",
            max_chars=MAX_EMAIL_LEN,
            placeholder="ornek@eposta.com",
        )
        login_password = st.text_input(
            "Parola",
            type="password",
            max_chars=MAX_PASSWORD_BYTES,
        )
        # Ekran genelindeki tek birincil eylem düğmesi
        login_submitted = st.form_submit_button(
            "Giriş Yap",
            type="primary",
            use_container_width=True,
        )

    if login_submitted:
        with st.spinner("Giriş bilgileri doğrulanıyor..."):
            result = login(login_email, login_password)
        if result.ok and result.user is not None:
            st.session_state["user"] = result.user
            st.rerun()
        else:
            st.error(result.message)

    with register_tab, st.form("register_form", clear_on_submit=False):
        register_name = st.text_input(
            "Adınız",
            max_chars=MAX_NAME_LEN,
            placeholder="Örn. Ayşe Yılmaz",
        )
        register_email = st.text_input(
            "E-posta Adresiniz",
            max_chars=MAX_EMAIL_LEN,
            placeholder="ornek@eposta.com",
        )
        register_password = st.text_input(
            "Parola (en az 8 karakter)",
            type="password",
            max_chars=MAX_PASSWORD_BYTES,
        )
        consent_checked = st.checkbox(
            "18 yaşından büyüğüm; Güvenlik ve Veri Bilgilendirmesi metnini okudum, "
            "uygulamanın tıbbi teşhis/tedavi sunmadığını anladım ve verilerimin "
            "yerel olarak işlenmesine açık rıza veriyorum."
        )
        register_submitted = st.form_submit_button(
            "Hesap Oluştur",
            use_container_width=True,
        )

    if register_submitted:
        with st.spinner("Hesabınız oluşturuluyor..."):
            result = register(
                email=register_email,
                password=register_password,
                name=register_name,
                consent=consent_checked,
            )
        if result.ok:
            st.success(
                f"{result.message} 'Giriş Yap' sekmesinden oturum açabilirsiniz."
            )
        else:
            st.error(result.message)


def _render_profile_summary_card(user_id: int) -> None:
    """Ana panelde kullanıcının kayıtlı cilt profili ve test özetini gösterir."""
    profile = get_profile(user_id)
    latest_quiz = get_latest_quiz(user_id)

    with st.container(border=True):
        st.markdown("### 🧪 Cilt Profili Özeti")
        if latest_quiz is not None:
            badge_icon = "🟠" if latest_quiz.get("sensitive") else "🟢"
            st.markdown(
                f"**Aktif Cilt Tipi:** {badge_icon} Büyük olasılıkla {latest_quiz['label']}"
            )
        else:
            st.caption(
                "Cilt tipi testi henüz çözülmedi. 10 soruluk testi çözerek "
                "cilt tipinizi belirleyebilirsiniz."
            )

        if profile is not None:
            age_text = profile.get("age_range") or "Belirtilmedi"
            sens_text = profile.get("sensitivity") or "Belirtilmedi"
            budget_text = profile.get("budget") or "Belirtilmedi"
            concerns_list = profile.get("concerns") or []
            concerns_text = (
                ", ".join(concerns_list) if concerns_list else "Belirtilmedi"
            )
            allergies_list = profile.get("all_allergies") or []
            allergies_text = (
                ", ".join(allergies_list) if allergies_list else "Belirtilmedi"
            )
            st.caption(
                f"Yaş: {age_text} · Hassasiyet: {sens_text} · Bütçe: {budget_text}"
            )
            st.caption(f"Hedefler: {concerns_text} · Kaçınılanlar: {allergies_text}")
        else:
            st.caption("Kişisel cilt profili tercihleri henüz kaydedilmedi.")

        st.page_link(
            "pages/1_Cilt_Profili.py",
            label="Cilt Profili ve Testi Aç",
            icon="🧪",
            use_container_width=True,
        )


def _render_routine_summary_card(user_id: int) -> None:
    """Ana panelde kullanıcının kayıtlı sabah ve akşam bakım rutini özetini gösterir."""
    routines = get_user_routines(user_id)
    morning_steps = routines.get("sabah") or []
    evening_steps = routines.get("akşam") or []

    with st.container(border=True):
        st.markdown("### 🗓️ Aktif Bakım Rutini")
        if morning_steps or evening_steps:
            if morning_steps:
                morning_titles = " → ".join(
                    str(step.get("title", "")) for step in morning_steps if step.get("title")
                )
                st.markdown(f"**☀️ Sabah ({len(morning_steps)} adım):** {morning_titles}")
            if evening_steps:
                evening_titles = " → ".join(
                    str(step.get("title", "")) for step in evening_steps if step.get("title")
                )
                st.markdown(f"**🌙 Akşam ({len(evening_steps)} adım):** {evening_titles}")
        else:
            st.caption(
                "Henüz kayıtlı bir sabah veya akşam bakım rutininiz yok. "
                "Profilinize göre tek tıkla rutin oluşturabilirsiniz."
            )

        st.page_link(
            "pages/4_Bakim_Rutini.py",
            label="Bakım Rutinini Aç",
            icon="🗓️",
            use_container_width=True,
        )


def _render_authenticated_home(user: dict[str, Any]) -> None:
    """Giriş yapmış kullanıcıya karşılama kartını, profil özetini ve modül rehberini çizer."""
    plan_badge = (
        "⭐ Premium Plan" if user.get("plan") == "premium" else "🌱 Ücretsiz Plan"
    )

    with st.container(border=True):
        st.markdown(f"### Hoş geldin, {user.get('display_name', 'Kullanıcı')}!")
        st.caption(f"Hesap: {user.get('email', '')} · Üyelik: {plan_badge}")
        st.write(
            "Sol menüdeki adımları izleyerek cilt profilinizi oluşturabilir, "
            "ürün içeriklerini inceleyebilir ve kişisel bakım rutininizi planlayabilirsiniz."
        )
        if st.button("🚪 Çıkış Yap", use_container_width=False):
            logout()
            st.rerun()

    _render_profile_summary_card(int(user["id"]))
    _render_routine_summary_card(int(user["id"]))

    st.divider()
    st.markdown("### Modül Rehberi")
    left_col, right_col = st.columns(2)
    for index, (mod_title, mod_desc) in enumerate(MODULE_GUIDE):
        target_col = left_col if index % 2 == 0 else right_col
        with target_col, st.container(border=True):
            st.markdown(f"**{mod_title}**")
            st.caption(mod_desc)


def render_home() -> None:
    """Açılış ekranını, güvenlik adımını veya oturum sonrası karşılama ekranını çizer."""
    st.set_page_config(
        page_title="DERMAL – Cilt Bakımı Bilgilendirme Rehberi",
        page_icon="🌿",
        layout="centered",
    )
    init_db()

    page_header(
        "🌿 DERMAL",
        "Kişiselleştirilmiş Cilt Bakımı ve Kozmetik İçerik Bilgilendirme Rehberi",
    )
    st.write(
        "DERMAL, kozmetik ürün içeriklerini daha kolay anlamanıza ve kendi cilt "
        "bakım rutininizi planlamanıza yardımcı olmak için tasarlanmış genel bir "
        "bilgilendirme uygulamasıdır."
    )

    current_user = st.session_state.get("user")
    if isinstance(current_user, dict) and "id" in current_user:
        _render_authenticated_home(current_user)
        return

    st.divider()
    _render_value_steps()
    st.divider()
    _render_security_notice()
    _render_auth_tabs()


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
