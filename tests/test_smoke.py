"""Faz 0 ve Faz 1 Gün 3 arayüz, güvenlik adımı ve oturum koruması testleri."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import app
from core import ui


def test_disclaimer_banner() -> None:
    """Sabit uyarı bandı doğru metinle st.info çağrısı yapmalıdır."""
    with patch.object(ui.st, "info") as mock_info:
        result = ui.disclaimer()

    assert result == ui.DISCLAIMER_TEXT
    assert "genel bilgilendirme" in result
    assert "tıbbi teşhis ve tedavi önerisi değildir" in result
    mock_info.assert_called_once_with(ui.DISCLAIMER_TEXT, icon="ℹ️")


def test_require_login_stops_when_unauthenticated() -> None:
    """Oturum açmamış kullanıcıda require_login uyarı verip st.stop çağırmalıdır."""
    fake_state: dict[str, object] = {}
    with (
        patch.object(ui.st, "session_state", fake_state),
        patch.object(ui.st, "warning") as mock_warning,
        patch.object(ui.st, "stop") as mock_stop,
    ):
        result = ui.require_login()

    assert result == {}
    mock_warning.assert_called_once()
    mock_stop.assert_called_once()


def test_require_login_returns_user_and_logout_clears_state() -> None:
    """Oturum açıkken require_login kullanıcıyı döndürmeli, logout oturumu silmelidir."""
    active_user = {
        "id": 1,
        "email": "test@ornek.com",
        "display_name": "Test",
        "plan": "free",
    }
    fake_state: dict[str, object] = {"user": active_user, "gecici": "veri"}
    with (
        patch.object(ui.st, "session_state", fake_state),
        patch.object(ui.st, "stop") as mock_stop,
    ):
        returned = ui.require_login()
        assert returned == active_user
        mock_stop.assert_not_called()

        ui.logout()
        assert fake_state == {}


def test_logged_out_home_renders_security_notice_and_auth_forms(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Giriş yapılmamış ekranda tek başlık, 3 adım, güvenlik kartı ve formlar çizilmelidir."""
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "ui_smoke.db"))
    assert len(app.VALUE_STEPS) == 3

    combined_text = " ".join(
        f"{title} {desc}" for title, desc in app.VALUE_STEPS
    ).lower()
    for forbidden in ("tedavi eder", "geçirir", "iyileştirir"):
        assert forbidden not in combined_text

    fake_state: dict[str, object] = {}
    with (
        patch.object(app, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
    ):
        mock_st.session_state = fake_state
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.tabs.return_value = [MagicMock(), MagicMock()]
        mock_st.form_submit_button.side_effect = [False, False]

        app.main()

    mock_ui_st.info.assert_called_once_with(ui.DISCLAIMER_TEXT, icon="ℹ️")
    assert mock_ui_st.title.call_count == 1
    mock_st.tabs.assert_called_once_with(["Giriş Yap", "Kayıt Ol"])
    assert mock_st.form.call_count == 2


def test_authenticated_home_allows_logout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Giriş yapmış kullanıcı karşılama ekranını görmeli ve çıkışta oturum kapanmalıdır."""
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "ui_authed.db"))
    fake_state: dict[str, object] = {
        "user": {
            "id": 7,
            "email": "ayse@ornek.com",
            "display_name": "Ayşe",
            "plan": "free",
        }
    }
    with (
        patch.object(app, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
    ):
        mock_st.session_state = fake_state
        mock_ui_st.session_state = fake_state
        mock_st.columns.return_value = [MagicMock(), MagicMock()]
        mock_st.button.return_value = True

        app.main()

    assert fake_state == {}
    mock_st.rerun.assert_called_once()


def test_main_hides_technical_error_details() -> None:
    """Beklenmeyen hata durumunda uygulama çökmemeli ve teknik detay sızmamalıdır."""
    with (
        patch.object(
            app, "render_home", side_effect=RuntimeError("gizli_teknik_detay")
        ),
        patch.object(app.st, "error") as mock_error,
    ):
        app.main()

    mock_error.assert_called_once()
    shown_message = mock_error.call_args[0][0]
    assert "gizli_teknik_detay" not in shown_message


def test_ui_blocks_unconsented_registration_and_opens_session_on_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Rıza kutusu işaretlenmeden form kaydı engellenmeli, girişte oturum açılmalıdır."""
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "ui_flow.db"))

    # 1. Rıza kutusu False iken Kayıt Ol formu gönderildiğinde hata gösterilmeli
    fake_state: dict[str, object] = {}
    with (
        patch.object(app, "st") as mock_st,
        patch.object(ui, "st"),
    ):
        mock_st.session_state = fake_state
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.tabs.return_value = [MagicMock(), MagicMock()]
        mock_st.text_input.side_effect = [
            "",
            "",
            "Ayşe Yılmaz",
            "ayse@ornek.com",
            "Guvenli123!",
        ]
        mock_st.checkbox.return_value = False
        mock_st.form_submit_button.side_effect = [False, True]

        app.main()

    mock_st.error.assert_called_once()
    assert "user" not in fake_state

    # 2. Rıza verilerek kayıt olan kullanıcı Giriş Yap formuyla oturum açabilmeli
    app.register("ayse@ornek.com", "Guvenli123!", "Ayşe Yılmaz", consent=True)
    with (
        patch.object(app, "st") as mock_st,
        patch.object(ui, "st"),
    ):
        mock_st.session_state = fake_state
        mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_st.tabs.return_value = [MagicMock(), MagicMock()]
        mock_st.text_input.side_effect = [
            "ayse@ornek.com",
            "Guvenli123!",
            "",
            "",
            "",
        ]
        mock_st.checkbox.return_value = False
        mock_st.form_submit_button.side_effect = [True, False]

        app.main()

    assert "user" in fake_state
    mock_st.rerun.assert_called_once()
