"""Faz 2 Gün 3: Cilt Profili sayfası ve ana panel özet kartı testleri."""

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import app
from core import ui
from core.auth import login, register
from core.database import init_db
from core.profile import get_latest_quiz, save_profile, save_quiz_result
from core.skin_quiz import QUESTIONS, calculate_skin_type


def _create_test_user(email: str, name: str) -> dict[str, object]:
    """Test veritabanında kayıtlı örnek kullanıcı oluşturup oturum bilgisini döndürür."""
    reg = register(email, "Guvenli123!", name, consent=True)
    assert reg.ok
    auth = login(email, "Guvenli123!")
    assert auth.ok and auth.user is not None
    return auth.user


def _load_profile_page():
    """Sayısal ön ekli pages/1_Cilt_Profili.py modülünü dinamik olarak yükler."""
    page_path = Path("pages/1_Cilt_Profili.py")
    spec = importlib.util.spec_from_file_location("cilt_profili_page", page_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_profile_page_requires_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Oturum açmamış kullanıcıda Cilt Profili sayfası st.stop ile durmalıdır."""
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "page_auth.db"))
    page = _load_profile_page()

    fake_state: dict[str, object] = {}
    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui.st, "session_state", fake_state),
        patch.object(ui.st, "warning") as mock_warning,
        patch.object(ui.st, "stop", side_effect=RuntimeError("stopped")) as mock_stop,
    ):
        mock_st.session_state = fake_state
        with pytest.raises(RuntimeError, match="stopped"):
            page.render_page()

    mock_warning.assert_called_once()
    mock_stop.assert_called_once()


def test_profile_page_quiz_missing_answers_warns_and_preserves_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Eksik soru bırakıldığında uyarı verilmeli ve cevaplar korunmalıdır."""
    db_path = tmp_path / "quiz_missing.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    init_db(db_path)
    page = _load_profile_page()

    fake_state: dict[str, object] = {
        "user": {"id": 1, "email": "a@b.com", "display_name": "Ada", "plan": "free"},
        "quiz_q1": 1,
        "quiz_q2": 2,
    }
    radio_returns = [1, 2] + [None] * (len(QUESTIONS) - 2)

    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
    ):
        mock_st.session_state = fake_state
        mock_ui_st.session_state = fake_state
        mock_st.tabs.return_value = [MagicMock(), MagicMock()]
        mock_st.multiselect.return_value = []
        mock_st.text_input.return_value = ""
        mock_st.selectbox.return_value = None
        mock_st.radio.side_effect = radio_returns
        # 1. form (profil) -> False, 2. form (test) -> True
        mock_st.form_submit_button.side_effect = [False, True]

        page.render_page()

    mock_st.warning.assert_called_once()
    warning_msg = mock_st.warning.call_args[0][0]
    assert "3, 4, 5, 6, 7, 8, 9, 10" in warning_msg
    assert fake_state["quiz_q1"] == 1
    assert fake_state["quiz_q2"] == 2
    assert get_latest_quiz(1, db_path=db_path) is None


def test_profile_page_quiz_completion_saves_and_reruns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Tüm 10 soru yanıtlandığında sonuç DB'ye kaydedilmeli ve rerun çağrılmalıdır."""
    db_path = tmp_path / "quiz_complete.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    init_db(db_path)
    user = _create_test_user("b@c.com", "Bora")
    user_id = int(user["id"])
    page = _load_profile_page()

    fake_state: dict[str, object] = {"user": user}
    radio_returns = [0] * len(QUESTIONS)

    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
    ):
        mock_st.session_state = fake_state
        mock_ui_st.session_state = fake_state
        mock_st.tabs.return_value = [MagicMock(), MagicMock()]
        mock_st.multiselect.return_value = []
        mock_st.text_input.return_value = ""
        mock_st.selectbox.return_value = None
        mock_st.radio.side_effect = radio_returns
        mock_st.form_submit_button.side_effect = [False, True]
        mock_st.button.return_value = False

        page.render_page()

    saved = get_latest_quiz(user_id, db_path=db_path)
    assert saved is not None
    assert saved["skin_type"] == "normal"
    assert "quiz_just_completed" in fake_state
    mock_st.rerun.assert_called_once()


def test_home_profile_summary_card_shows_saved_profile_and_quiz(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ana panel özet kartı kayıtlı cilt tipini ve profil tercihlerini göstermelidir."""
    db_path = tmp_path / "home_summary.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    init_db(db_path)
    user = _create_test_user("c@d.com", "Can")
    user_id = int(user["id"])

    save_profile(
        user_id,
        {
            "age_range": "25-34",
            "sensitivity": "orta",
            "allergies": ["parfüm"],
            "concerns": ["nem desteği"],
            "budget": "orta",
        },
        db_path=db_path,
    )
    answers = {q["id"]: 0 for q in QUESTIONS}
    result = calculate_skin_type(answers)
    save_quiz_result(user_id, answers, result, db_path=db_path)

    with patch.object(app, "st") as mock_st:
        app._render_profile_summary_card(user_id)

    markdown_calls = [call.args[0] for call in mock_st.markdown.call_args_list]
    assert any("Büyük olasılıkla" in text for text in markdown_calls)
    mock_st.page_link.assert_called_once()
