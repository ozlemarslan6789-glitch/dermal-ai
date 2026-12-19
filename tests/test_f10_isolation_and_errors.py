"""Faz 10 Gün 1 (F10-G1-4): Hata sızıntısı ve çok kullanıcılı izolasyon testleri."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.ai_client import AIUnavailable
from core.assistant import chat_reply
from core.auth import login, register
from core.database import get_conn, init_db
from core.photo_analyzer import analyze_skin_photo
from core.profile import save_profile

ALL_PAGES = [
    "pages/1_Cilt_Profili.py",
    "pages/2_Fotograf_Analizi.py",
    "pages/3_Icerik_Analizi.py",
    "pages/4_Bakim_Rutini.py",
    "pages/5_Deger_Analizi.py",
    "pages/6_Sohbet_Asistani.py",
    "pages/7_Profil_Ayarlar.py",
    "pages/8_Premium_Uyelik.py",
]

FORBIDDEN_LEAK_TERMS = (
    "Traceback",
    "sqlite3.",
    "bozuk-anahtar-test-123",
    "anthropic.",
    "AuthenticationError",
    "File \"",
)


def _setup_two_users(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[dict, dict]:
    """İzole veritabanında iki farklı kullanıcı ve bozuk API anahtarı hazırlar."""
    db_path = tmp_path / "f10_audit.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "bozuk-anahtar-test-123")
    init_db(db_path)

    reg1 = register("birinci@ornek.com", "Guvenli123!", "Kullanici Bir", consent=True)
    reg2 = register("ikinci@ornek.com", "Guvenli123!", "Kullanici Iki", consent=True)
    assert reg1.ok and reg2.ok

    auth1 = login("birinci@ornek.com", "Guvenli123!")
    auth2 = login("ikinci@ornek.com", "Guvenli123!")
    assert auth1.ok and auth1.user is not None
    assert auth2.ok and auth2.user is not None

    # Yalnızca 1. kullanıcıya özel profil ve analiz kaydı ekle
    save_profile(
        int(auth1.user["id"]),
        {"skin_type": "kuru", "sensitivity": "yüksek", "concerns": ["nem desteği"]},
        db_path=db_path,
    )
    conn = get_conn(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO analyses (user_id, kind, input_summary, score, result)
                VALUES (?, 'inci', 'GIZLI_KULLANICI_1_URUNU', 88, '{}');
                """,
                (int(auth1.user["id"]),),
            )
    finally:
        conn.close()

    return auth1.user, auth2.user


def test_all_eight_pages_no_stack_trace_and_user_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bozuk API anahtarı ve iki farklı kullanıcıyla tüm 8 sayfa hatasız ve izole çalışmalıdır."""
    user1, user2 = _setup_two_users(tmp_path, monkeypatch)

    ROOT_DIR = Path(__file__).resolve().parent.parent
    for active_user in (user1, user2):
        for page_path in ALL_PAGES:
            at = AppTest.from_file(ROOT_DIR / page_path, default_timeout=10)
            at.session_state["user"] = active_user
            at.run()

            assert len(at.exception) == 0, f"{page_path} sayfada istisna oluştu: {at.exception}"

            rendered_texts = [
                *[m.value for m in at.markdown],
                *[m.value for m in at.info],
                *[m.value for m in at.warning],
                *[m.value for m in at.error],
            ]
            joined = "\n".join(str(t) for t in rendered_texts)
            for term in FORBIDDEN_LEAK_TERMS:
                assert term not in joined, f"{page_path} içinde teknik sızıntı: {term}"

            if int(active_user["id"]) == int(user2["id"]):
                assert "GIZLI_KULLANICI_1_URUNU" not in joined
                assert "birinci@ornek.com" not in joined


def test_broken_api_key_does_not_leak_errors_in_ai_flows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bozuk API anahtarıyla sohbet ve fotoğraf analizi çökmemeli ve anahtar sızdırmamalıdır."""
    user1, _ = _setup_two_users(tmp_path, monkeypatch)
    uid = int(user1["id"])

    chat_res = chat_reply(uid, "Cildim için nemlendirici sırası nedir?")
    assert chat_res["status"] in ("offline", "ok")
    assert "bozuk-anahtar-test-123" not in str(chat_res.get("reply", ""))
    assert "Traceback" not in str(chat_res.get("reply", ""))

    # Geçersiz/bozuk anahtarla sahte PNG baytları gönderildiğinde güvenli hata/offline yanıtı
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(200, 180, 170)).save(buf, format="PNG")
    with pytest.raises(AIUnavailable) as exc_info:
        analyze_skin_photo(uid, buf.getvalue())
    assert "bozuk-anahtar-test-123" not in str(exc_info.value)
    assert "Traceback" not in str(exc_info.value)
