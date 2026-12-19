"""Faz 9 Gün 3: Premium Üyelik ekranı ve plan geçişi testleri."""

import importlib.util
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from core import ui
from core.account import get_ai_usage_summary
from core.auth import login, register
from core.database import init_db


def _load_premium_page():
    """Sayısal ön ekli pages/8_Premium_Uyelik.py modülünü dinamik olarak yükler."""
    page_path = Path("pages/8_Premium_Uyelik.py")
    spec = importlib.util.spec_from_file_location("premium_uyelik_page", page_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _create_test_user(email: str, name: str) -> dict[str, object]:
    """Test veritabanında kayıtlı örnek kullanıcı oluşturup oturum bilgisini döndürür."""
    reg = register(email, "Guvenli123!", name, consent=True)
    assert reg.ok
    auth = login(email, "Guvenli123!")
    assert auth.ok and auth.user is not None
    return auth.user


def test_premium_page_requires_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Oturum açmamış kullanıcıda Premium Üyelik sayfası st.stop ile durmalıdır."""
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "premium_auth.db"))
    page = _load_premium_page()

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


def test_premium_page_renders_and_switches_plan_limits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Plan değiştirildiğinde oturum, veritabanı ve yapay zekâ kota limitleri anında güncellenir."""
    db_path = tmp_path / "premium_switch.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    init_db(db_path)
    user = _create_test_user("zeynep@example.com", "Zeynep")
    user_id = int(user["id"])  # type: ignore[arg-type]

    page = _load_premium_page()
    fake_state: dict[str, object] = {"user": dict(user)}

    mock_st = MagicMock()
    mock_st.session_state = fake_state
    mock_st.columns.side_effect = lambda n: [nullcontext() for _ in range(n)]
    mock_st.container.return_value = nullcontext()
    mock_st.expander.return_value = nullcontext()
    mock_st.spinner.return_value = nullcontext()
    mock_st.button.return_value = False

    with (
        patch.object(page, "st", mock_st),
        patch.object(ui.st, "session_state", fake_state),
        patch.object(ui.st, "info") as mock_disclaimer_info,
        patch.object(ui.st, "title"),
        patch.object(ui.st, "subheader"),
    ):
        page.render_page()

    # Sabit uyarı bandı (disclaimer) çağrılmış olmalı
    mock_disclaimer_info.assert_called_once()

    # Başlangıçta free plan kotası (0 / 3) görünmeli
    written_texts = [str(call.args[0]) for call in mock_st.write.call_args_list if call.args]
    assert any("Bugün kullanılan: **0 / 3**" in t for t in written_texts)

    # Planı premium'a geçir
    with (
        patch.object(page, "st", mock_st),
        patch.object(ui.st, "session_state", fake_state),
    ):
        page._switch_plan(user_id, "premium")

    assert fake_state["user"]["plan"] == "premium"  # type: ignore[index]
    usage_prem = get_ai_usage_summary(user_id, db_path=db_path)
    assert usage_prem["plan"] == "premium"
    assert usage_prem["chat_limit"] == 50
    assert usage_prem["photo_limit"] is None

    # Tekrar free plana dön
    with (
        patch.object(page, "st", mock_st),
        patch.object(ui.st, "session_state", fake_state),
    ):
        page._switch_plan(user_id, "free")

    assert fake_state["user"]["plan"] == "free"  # type: ignore[index]
    usage_free = get_ai_usage_summary(user_id, db_path=db_path)
    assert usage_free["plan"] == "free"
    assert usage_free["chat_limit"] == 3
    assert usage_free["photo_limit"] == 1
