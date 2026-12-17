"""Faz 3 Gün 3 testleri: Fotoğraf Analizi ekranı rıza adımı, hata dayanıklılığı ve yönlendirme."""

import importlib.util
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from core import ui
from core.ai_client import AIUnavailable
from core.database import get_conn, init_db


def _load_photo_page():
    """Sayısal ön ekli pages/2_Fotograf_Analizi.py modülünü dinamik olarak yükler."""
    page_path = Path("pages/2_Fotograf_Analizi.py")
    spec = importlib.util.spec_from_file_location("fotograf_analizi_page", page_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _setup_db(tmp_path: Path) -> Path:
    """Geçici veritabanı oluşturur ve örnek bir kullanıcı ekler."""
    db_path = tmp_path / "photo_page.db"
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO users (email, password_hash, display_name, consent_at)
                VALUES (?, ?, ?, '2026-01-01T00:00:00Z');
                """,
                ("photo@example.com", b"fakehash", "Foto Test"),
            )
    finally:
        conn.close()
    return db_path


def _make_sample_jpeg() -> BytesIO:
    """Bellekte küçük bir geçerli JPEG dosyası oluşturur."""
    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(180, 140, 120)).save(buf, format="JPEG")
    buf.seek(0)
    buf.name = "face.jpg"
    buf.type = "image/jpeg"
    return buf


def test_photo_page_requires_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DERMAL_DB_PATH", str(tmp_path / "auth.db"))
    page = _load_photo_page()

    fake_state: dict[str, object] = {}
    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui.st, "session_state", fake_state),
        patch.object(ui.st, "warning") as mock_warning,
        patch.object(ui.st, "stop", side_effect=RuntimeError("stopped")) as mock_stop,
    ):
        mock_st.session_state = fake_state
        with pytest.raises(RuntimeError, match="stopped"):
            page.main()

    mock_warning.assert_called_once()
    mock_stop.assert_called_once()


@pytest.mark.parametrize("consent_value", [False, True])
def test_photo_page_file_uploader_depends_on_consent(
    consent_value: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _setup_db(tmp_path)
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    page = _load_photo_page()

    fake_state: dict[str, object] = {
        "user": {"id": 1, "email": "photo@example.com", "display_name": "Foto Test"}
    }
    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
    ):
        mock_st.session_state = fake_state
        mock_ui_st.session_state = fake_state
        mock_st.checkbox.return_value = consent_value
        mock_st.file_uploader.return_value = None

        page.main()

    mock_st.file_uploader.assert_called_once()
    assert mock_st.file_uploader.call_args.kwargs["disabled"] is (not consent_value)
    mock_ui_st.info.assert_called_once()


def test_photo_page_handles_missing_api_key_gracefully(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _setup_db(tmp_path)
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    monkeypatch.delenv("AI_API_KEY", raising=False)
    page = _load_photo_page()

    fake_state: dict[str, object] = {
        "user": {"id": 1, "email": "photo@example.com", "display_name": "Foto Test"}
    }
    sample_file = _make_sample_jpeg()

    with (
        patch.object(page, "st") as mock_st,
        patch.object(ui, "st") as mock_ui_st,
        patch.object(page, "analyze_skin_photo", side_effect=AIUnavailable("no key")),
    ):
        mock_st.session_state = fake_state
        mock_ui_st.session_state = fake_state
        mock_st.checkbox.return_value = True
        mock_st.file_uploader.return_value = sample_file
        mock_st.button.return_value = True
        mock_st.spinner.return_value = MagicMock()

        page.main()

    assert any(
        "yapay zekâ servisi" in call.args[0].lower()
        for call in mock_st.info.call_args_list
    )
    assert list(tmp_path.glob("*.jpg")) == []
