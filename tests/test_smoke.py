"""Faz 0 açılış iskeleti duman (smoke) testleri."""

from unittest.mock import MagicMock, patch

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


def test_home_page_renders_single_title_and_three_steps() -> None:
    """Açılış ekranı tek st.title, sabit uyarı bandı ve 3 adımı çizmelidir."""
    assert len(app.VALUE_STEPS) == 3

    # Yasaklı kesin tedavi ifadeleri yer almamalı
    combined_text = " ".join(
        f"{title} {desc}" for title, desc in app.VALUE_STEPS
    ).lower()
    for forbidden in ("tedavi eder", "geçirir", "iyileştirir"):
        assert forbidden not in combined_text

    mock_columns = [MagicMock(), MagicMock(), MagicMock()]
    with (
        patch.object(app, "st") as mock_st,
        patch.object(app, "disclaimer") as mock_disclaimer,
    ):
        mock_st.columns.return_value = mock_columns
        app.main()

    mock_disclaimer.assert_called_once()
    assert mock_st.title.call_count == 1
    mock_st.columns.assert_called_once_with(3)


def test_main_hides_technical_error_details() -> None:
    """Beklenmeyen hata durumunda uygulama çökmemeli ve teknik detay sızmamalıdır."""
    with (
        patch.object(app, "render_home", side_effect=RuntimeError("gizli_teknik_detay")),
        patch.object(app.st, "error") as mock_error,
    ):
        app.main()

    mock_error.assert_called_once()
    shown_message = mock_error.call_args[0][0]
    assert "gizli_teknik_detay" not in shown_message
