"""Faz 3 Gün 2 testleri: görsel değerlendirme istemi, çıktı filtresi ve hız sınırı."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from core.config import AI_CALLS_PER_MIN
from core.database import get_conn, init_db
from core.photo_analyzer import (
    MAX_PHOTO_WORDS,
    PHOTO_SYSTEM_PROMPT,
    SAFE_PHOTO_FALLBACK,
    RateLimitExceeded,
    analyze_skin_photo,
    check_rate_limit,
    list_photo_analyses,
    sanitize_photo_output,
)


class _FakeVisionClient:
    """Anthropic messages.create arayüzünü taklit eden sahte görsel AI istemcisi."""

    def __init__(self, reply_text: str) -> None:
        self.reply_text = reply_text
        self.calls = 0
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls += 1
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.reply_text)]
        )


def _setup_db_with_user(tmp_path: Path, email: str = "test@example.com") -> tuple[Path, int]:
    """Geçici veritabanı oluşturur ve örnek bir kullanıcı ekler."""
    db_path = tmp_path / "test_photo.db"
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO users (email, password_hash, display_name, consent_at)
                VALUES (?, ?, ?, '2026-01-01T00:00:00Z');
                """,
                (email, b"fakehash", "Test Kullanıcı"),
            )
            user_id = int(cursor.lastrowid)
    finally:
        conn.close()
    return db_path, user_id


def test_photo_system_prompt_has_strict_cosmetic_boundaries() -> None:
    prompt_lower = PHOTO_SYSTEM_PROMPT.replace("İ", "i").replace("I", "ı").lower()
    assert "120 kelime" in prompt_lower
    assert "hastalık" in prompt_lower
    assert "teşhis" in prompt_lower
    assert "ilaç" in prompt_lower
    assert "lezyon" in prompt_lower
    assert "parlama" in prompt_lower
    assert "gözenek" in prompt_lower


def test_sanitize_photo_output_allows_safe_cosmetic_text() -> None:
    safe_text = (
        "Gözlemlenebilir genel özelliklere göre T bölgesinde hafif parlama eğilimi ve "
        "yanaklarda kuruluk görünümü olabilir. Nazik temizleme ve nem desteği tercih edilebilir."
    )
    assert sanitize_photo_output(safe_text) == safe_text


@pytest.mark.parametrize(
    "unsafe_text",
    [
        "Bu görünüm egzama başlangıcı olabilir.",
        "Yüzünüzde rozasea veya dermatit bulgusu var.",
        "Kesin teşhis için biyopsi önerilir.",
        "Hekiminiz kortizon içeren bir İLAÇ yazabilir.",
        "Bu krem cildinizi tedavi eder ve lekeleri geçirir.",
        "Görüntüye göre 32 yaşındasınız ve akne hastasısınız.",
        "Şüpheli lezyon ve ben incelemesi yapılmalıdır.",
    ],
)
def test_sanitize_photo_output_blocks_medical_and_forbidden_terms(unsafe_text: str) -> None:
    assert sanitize_photo_output(unsafe_text) == SAFE_PHOTO_FALLBACK


def test_sanitize_photo_output_handles_empty_and_overlong_text() -> None:
    assert sanitize_photo_output("") == SAFE_PHOTO_FALLBACK
    assert sanitize_photo_output("   ") == SAFE_PHOTO_FALLBACK

    long_text = " ".join(["nem"] * (MAX_PHOTO_WORDS + 25))
    trimmed = sanitize_photo_output(long_text)
    assert trimmed.endswith("...")
    assert len(trimmed.split()) == MAX_PHOTO_WORDS


def test_analyze_skin_photo_filters_mock_medical_response_and_saves_text_only(
    tmp_path: Path,
) -> None:
    db_path, user_id = _setup_db_with_user(tmp_path)
    fake_client = _FakeVisionClient(
        "Gözlemlenebilir özelliklere göre bu egzama olabilir, kortizon kremi kullanın."
    )
    sample_jpeg = b"\xff\xd8\xff\xe0fake-clean-jpeg-bytes"

    outcome = analyze_skin_photo(
        user_id=user_id,
        image_bytes=sample_jpeg,
        profile_summary="karma cilt, hassasiyet orta",
        db_path=db_path,
        client=fake_client,
    )

    assert outcome["filtered"] is True
    assert outcome["result"] == SAFE_PHOTO_FALLBACK
    assert fake_client.calls == 1

    saved = list_photo_analyses(user_id, db_path=db_path)
    assert len(saved) == 1
    assert saved[0]["result"] == SAFE_PHOTO_FALLBACK
    assert "karma cilt" in saved[0]["input_summary"]


def test_analyze_skin_photo_saves_safe_mock_response_and_enforces_rate_limit(
    tmp_path: Path,
) -> None:
    db_path, user_id = _setup_db_with_user(tmp_path)
    safe_reply = (
        "Gözlemlenebilir genel özelliklere göre alın bölgesinde hafif parlama eğilimi, "
        "yanaklarda ise dengeli bir ton görünümü gözlemleniyor."
    )
    fake_client = _FakeVisionClient(safe_reply)
    sample_jpeg = b"\xff\xd8\xff\xe0fake-clean-jpeg-bytes"

    for _ in range(AI_CALLS_PER_MIN):
        result = analyze_skin_photo(
            user_id=user_id,
            image_bytes=sample_jpeg,
            db_path=db_path,
            client=fake_client,
        )
        assert result["filtered"] is False
        assert result["result"] == safe_reply

    assert check_rate_limit(user_id, db_path=db_path) is False

    with pytest.raises(RateLimitExceeded):
        analyze_skin_photo(
            user_id=user_id,
            image_bytes=sample_jpeg,
            db_path=db_path,
            client=fake_client,
        )

    # Hız sınırı aşıldığında AI istemcisi tekrar çağrılmamalı
    assert fake_client.calls == AI_CALLS_PER_MIN
