"""DERMAL yapay zekâ istemci sarmalayıcısı (tek giriş noktası)."""

import base64
from collections.abc import Callable
from typing import Any

from core.config import AI_MAX_TOKENS, AI_MODEL, AI_TIMEOUT, get_ai_api_key


class AIUnavailable(RuntimeError):
    """Teknik detayları gizleyen genel yapay zekâ erişim hatası."""


def _build_client() -> Any:
    """Ortamdan API anahtarını okuyarak Anthropic istemcisi oluşturur."""
    api_key = get_ai_api_key()
    if not api_key:
        raise AIUnavailable("Yapay zekâ servisi şu anda kullanılamıyor.")
    import anthropic  # İlk açılış hızını korumak için yalnızca gerektiğinde yüklenir

    return anthropic.Anthropic(
        api_key=api_key,
        timeout=float(AI_TIMEOUT),
        max_retries=0,
    )


def _extract_response_text(response: Any) -> str:
    """Anthropic yanıtındaki metin bloklarını güvenli biçimde birleştirir."""
    content = getattr(response, "content", None)
    if not isinstance(content, list):
        raise AIUnavailable("Yapay zekâ servisinden geçerli yanıt alınamadı.")

    parts: list[str] = []
    for block in content:
        block_type = getattr(block, "type", None)
        block_text = getattr(block, "text", None)
        if block_type == "text" and isinstance(block_text, str) and block_text.strip():
            parts.append(block_text.strip())

    combined = "\n".join(parts).strip()
    if not combined:
        raise AIUnavailable("Yapay zekâ servisinden boş yanıt döndü.")
    return combined


def _call_with_retry(request_fn: Callable[[], Any]) -> str:
    """İsteği en fazla 1 kez yeniden dener; teknik hata ayrıntılarını gizler."""
    import anthropic

    for attempt in range(2):
        try:
            response = request_fn()
            return _extract_response_text(response)
        except AIUnavailable:
            raise
        except (anthropic.APIError, OSError, TimeoutError, ValueError):
            if attempt == 1:
                raise AIUnavailable(
                    "Yapay zekâ servisine şu anda ulaşılamıyor. Lütfen biraz sonra tekrar deneyin."
                ) from None
    raise AIUnavailable("Yapay zekâ servisine şu anda ulaşılamıyor.")


def ask_text(
    system_prompt: str,
    user_prompt: str,
    *,
    max_tokens: int = AI_MAX_TOKENS,
    model: str | None = None,
    client: Any | None = None,
) -> str:
    """Metin tabanlı yapay zekâ çağrısı yapar."""
    active_client = client if client is not None else _build_client()
    model_name = model or AI_MODEL

    def _do_request() -> Any:
        return active_client.messages.create(
            model=model_name,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            timeout=float(AI_TIMEOUT),
        )

    return _call_with_retry(_do_request)


def ask_vision(
    system_prompt: str,
    image_bytes: bytes,
    user_note: str = "",
    *,
    max_tokens: int = 300,
    model: str | None = None,
    client: Any | None = None,
) -> str:
    """Temizlenmiş JPEG baytları ile görsel yapay zekâ değerlendirmesi yapar."""
    if not isinstance(image_bytes, (bytes, bytearray)) or len(image_bytes) == 0:
        raise AIUnavailable("Değerlendirilecek geçerli görsel verisi bulunamadı.")

    active_client = client if client is not None else _build_client()
    model_name = model or AI_MODEL
    encoded_image = base64.b64encode(bytes(image_bytes)).decode("ascii")
    prompt_text = user_note.strip() or "Görseli genel kozmetik cilt özellikleri açısından değerlendir."

    def _do_request() -> Any:
        return active_client.messages.create(
            model=model_name,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": encoded_image,
                            },
                        },
                        {"type": "text", "text": prompt_text},
                    ],
                }
            ],
            timeout=float(AI_TIMEOUT),
        )

    return _call_with_retry(_do_request)
