"""Faz 3 Gün 1 testleri: güvenli görsel işleme, EXIF temizleme ve AI istemcisi."""

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import anthropic
import pytest
from PIL import Image

from core.ai_client import AIUnavailable, ask_text, ask_vision
from core.image_utils import MAX_IMAGE_BYTES, ImageValidationError, prepare_safe_image


class _FakeUpload:
    """Streamlit UploadedFile arayüzünü taklit eden bellek içi test dosyası."""

    def __init__(self, name: str, data: bytes, mime_type: str = "") -> None:
        self.name = name
        self._data = data
        self.type = mime_type

    def getvalue(self) -> bytes:
        return self._data


def _make_jpeg_with_exif(width: int = 1600, height: int = 1200) -> bytes:
    """EXIF verisi (kamera/konum etiketi) içeren örnek JPEG baytları üretir."""
    img = Image.new("RGB", (width, height), color=(210, 180, 160))
    exif = Image.Exif()
    exif[0x010F] = "TestCameraMaker"  # Make
    exif[0x0110] = "TestCameraModel"  # Model
    exif[0x0131] = "SecretGPSApp"  # Software
    buf = BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


def _make_png_bytes(width: int = 400, height: int = 300) -> bytes:
    """Örnek PNG görsel baytları üretir."""
    img = Image.new("RGBA", (width, height), color=(180, 150, 140, 255))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_rejects_invalid_extensions_pdf_and_txt() -> None:
    pdf_file = _FakeUpload("rapor.pdf", b"%PDF-1.4 fake", "application/pdf")
    txt_file = _FakeUpload("not.txt", b"merhaba", "text/plain")

    with pytest.raises(ImageValidationError):
        prepare_safe_image(pdf_file)

    with pytest.raises(ImageValidationError):
        prepare_safe_image(txt_file)


def test_rejects_file_larger_than_5mb() -> None:
    oversized = b"x" * (MAX_IMAGE_BYTES + 1024 * 1024)  # ~6 MB
    big_file = _FakeUpload("buyuk.jpg", oversized, "image/jpeg")

    with pytest.raises(ImageValidationError, match="5 MB"):
        prepare_safe_image(big_file)


def test_rejects_corrupted_jpg_bytes() -> None:
    fake_jpg = _FakeUpload("bozuk.jpg", b"not-a-real-jpeg-content", "image/jpeg")

    with pytest.raises(ImageValidationError):
        prepare_safe_image(fake_jpg)


def test_strips_exif_resizes_and_writes_nothing_to_disk() -> None:
    project_root = Path(__file__).resolve().parents[1]
    before_images = set(project_root.rglob("*.jpg")) | set(project_root.rglob("*.jpeg"))

    raw_with_exif = _make_jpeg_with_exif(width=2000, height=1500)
    assert b"TestCameraMaker" in raw_with_exif

    upload = _FakeUpload("yuz.jpg", raw_with_exif, "image/jpeg")
    safe_bytes = prepare_safe_image(upload)

    assert b"TestCameraMaker" not in safe_bytes
    assert b"SecretGPSApp" not in safe_bytes

    with Image.open(BytesIO(safe_bytes)) as result_img:
        assert result_img.format == "JPEG"
        assert max(result_img.size) <= 1024
        assert len(result_img.getexif()) == 0
        assert "exif" not in result_img.info

    after_images = set(project_root.rglob("*.jpg")) | set(project_root.rglob("*.jpeg"))
    assert before_images == after_images


def test_accepts_png_and_converts_to_clean_jpeg() -> None:
    upload = _FakeUpload("cilt.png", _make_png_bytes(600, 400), "image/png")
    safe_bytes = prepare_safe_image(upload)

    with Image.open(BytesIO(safe_bytes)) as result_img:
        assert result_img.format == "JPEG"
        assert result_img.size == (600, 400)


def test_ai_client_retries_once_and_masks_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AI_API_KEY", raising=False)
    with pytest.raises(AIUnavailable):
        ask_text("sistem", "merhaba")

    attempts = {"count": 0}
    dummy_request = SimpleNamespace(url="https://api.anthropic.com/v1/messages")

    class _FlakyMessages:
        def create(self, **kwargs: object) -> object:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise anthropic.APIConnectionError(request=dummy_request)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Temiz yanıt")])

    flaky_client = SimpleNamespace(messages=_FlakyMessages())
    result = ask_vision("sistem", b"fake-jpeg-bytes", "not", client=flaky_client)
    assert result == "Temiz yanıt"
    assert attempts["count"] == 2

    class _AlwaysFailingMessages:
        def create(self, **kwargs: object) -> object:
            raise anthropic.APITimeoutError(request=dummy_request)

    failing_client = SimpleNamespace(messages=_AlwaysFailingMessages())
    with pytest.raises(AIUnavailable) as exc_info:
        ask_text("sistem", "merhaba", client=failing_client)
    assert "api.anthropic.com" not in str(exc_info.value)
