"""DERMAL güvenli görsel doğrulama ve EXIF temizleme yardımcıları."""

from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

# Güvenlik ve performans sınırları (01-guvenlik.md ve 02-performans-hiz.md)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_IMAGE_PIXELS = 25_000_000  # 25 megapiksel (decompression bomb koruması)
MAX_DIMENSION = 1024
JPEG_QUALITY = 85


class ImageValidationError(ValueError):
    """Kullanıcıya gösterilebilir güvenli görsel doğrulama hatası."""


def _read_uploaded_bytes(uploaded_file: Any) -> bytes:
    """Yüklenen dosyayı diske yazmadan yalnızca belleğe okur."""
    if uploaded_file is None:
        raise ImageValidationError("Lütfen bir JPG veya PNG fotoğraf seçin.")

    if hasattr(uploaded_file, "getvalue"):
        data = uploaded_file.getvalue()
    elif hasattr(uploaded_file, "read"):
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
        data = uploaded_file.read()
    else:
        raise ImageValidationError("Geçersiz dosya nesnesi.")

    if not isinstance(data, (bytes, bytearray)) or len(data) == 0:
        raise ImageValidationError("Yüklenen dosya boş görünüyor.")

    return bytes(data)


def _validate_file_metadata(uploaded_file: Any, raw_bytes: bytes) -> None:
    """Dosya uzantısı, MIME türü ve boyut sınırını doğrular."""
    file_name = str(getattr(uploaded_file, "name", "") or "").strip()
    extension = Path(file_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ImageValidationError(
            "Yalnızca JPG, JPEG veya PNG uzantılı görseller desteklenir."
        )

    mime_type = str(getattr(uploaded_file, "type", "") or "").strip().lower()
    if mime_type and mime_type not in ALLOWED_MIME_TYPES:
        raise ImageValidationError(
            "Desteklenmeyen dosya türü. Lütfen JPG veya PNG yükleyin."
        )

    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise ImageValidationError("Görsel boyutu en fazla 5 MB olabilir.")


def prepare_safe_image(uploaded_file: Any) -> bytes:
    """Görseli doğrular, EXIF/konum verisini siler ve bellekte JPEG baytları döndürür.

    Diske kesinlikle geçici veya kalıcı dosya yazılmaz.
    """
    raw_bytes = _read_uploaded_bytes(uploaded_file)
    _validate_file_metadata(uploaded_file, raw_bytes)

    try:
        # İlk açılışta yalnızca biçim ve bütünlük doğrulaması yapılır
        with Image.open(BytesIO(raw_bytes), formats=["PNG", "JPEG"]) as probe_img:
            probe_img.verify()

        # verify() sonrası piksel işleme için bellekten yeniden açılır
        with Image.open(BytesIO(raw_bytes), formats=["PNG", "JPEG"]) as img:
            width, height = img.size
            if width <= 0 or height <= 0 or (width * height) > MAX_IMAGE_PIXELS:
                raise ImageValidationError(
                    "Görsel çözünürlüğü izin verilen sınırı aşıyor."
                )

            # EXIF yönlendirmesini piksellere uygula, ardından ham piksellerden temiz görsel üret
            transposed = ImageOps.exif_transpose(img)
            rgb_img = transposed.convert("RGB")
            clean_img = Image.frombytes("RGB", rgb_img.size, rgb_img.tobytes())
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "Görsel okunamadı. Lütfen geçerli bir JPG veya PNG dosyası yükleyin."
        ) from exc

    clean_img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)

    output_buffer = BytesIO()
    clean_img.save(output_buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return output_buffer.getvalue()
