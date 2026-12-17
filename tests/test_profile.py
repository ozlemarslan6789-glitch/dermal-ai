"""Faz 2 Gün 2 cilt profili ve test sonucu saklama testleri."""

from pathlib import Path

import pytest

from core.auth import register
from core.database import init_db
from core.profile import (
    AGE_RANGES,
    BUDGETS,
    COMMON_ALLERGIES,
    CONCERNS,
    MAX_CUSTOM_ALLERGY_LEN,
    SENSITIVITY_LEVELS,
    get_latest_quiz,
    get_profile,
    save_profile,
    save_quiz_result,
)
from core.skin_quiz import calculate_skin_type


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Her test için temiz ve izole bir geçici SQLite veritabanı hazırlar."""
    db_file = tmp_path / "profile_test.db"
    monkeypatch.setenv("DERMAL_DB_PATH", str(db_file))
    init_db(db_file)
    return db_file


def _create_user(email: str, name: str) -> int:
    """Testler için doğrulanmış bir kullanıcı oluşturup kimliğini döndürür."""
    res = register(email, "GuvenliParola123!", name, consent=True)
    assert res.ok is True
    assert res.user is not None
    return int(res.user["id"])


def test_whitelists_contain_expected_values() -> None:
    """F2-G2-1 beyaz listeleri beklenen değerleri içermelidir."""
    assert len(AGE_RANGES) >= 4
    assert SENSITIVITY_LEVELS == ("düşük", "orta", "yüksek")
    assert COMMON_ALLERGIES == (
        "parfüm",
        "alkol denat.",
        "mentol",
        "esansiyel yağlar",
        "sülfat",
    )
    assert CONCERNS == (
        "nem desteği",
        "ton eşitsizliği",
        "akne eğilimi",
        "ince çizgi",
        "gözenek görünümü",
    )
    assert BUDGETS == ("düşük", "orta", "yüksek")


def test_save_and_get_profile_roundtrip_and_update(isolated_db: Path) -> None:
    """Profil kaydedilebilmeli, okunabilmeli ve aynı kullanıcı için güncellenebilmelidir."""
    uid = _create_user("ayse@ornek.com", "Ayşe")
    assert get_profile(uid) is None

    saved = save_profile(
        uid,
        {
            "age_range": "25-34",
            "sensitivity": "orta",
            "allergies": ["parfüm", "mentol"],
            "custom_allergy": "  lavanta yağı  ",
            "concerns": ["nem desteği", "ton eşitsizliği"],
            "budget": "orta",
        },
    )
    assert saved["user_id"] == uid
    assert saved["age_range"] == "25-34"
    assert saved["sensitivity"] == "orta"
    assert saved["allergies"] == ["parfüm", "mentol"]
    assert saved["custom_allergy"] == "lavanta yağı"
    assert saved["all_allergies"] == ["parfüm", "mentol", "lavanta yağı"]
    assert saved["concerns"] == ["nem desteği", "ton eşitsizliği"]
    assert saved["budget"] == "orta"

    # Güncelleme
    updated = save_profile(
        uid,
        {
            "age_range": "35-44",
            "sensitivity": "yüksek",
            "allergies": ["sülfat"],
            "custom_allergy": "",
            "concerns": ["ince çizgi"],
            "budget": "yüksek",
        },
    )
    assert updated["age_range"] == "35-44"
    assert updated["sensitivity"] == "yüksek"
    assert updated["allergies"] == ["sülfat"]
    assert updated["custom_allergy"] == ""
    assert updated["concerns"] == ["ince çizgi"]
    assert updated["budget"] == "yüksek"


def test_profile_whitelist_validation_rejects_invalid_values(isolated_db: Path) -> None:
    """Beyaz liste dışındaki seçimler sunucu tarafında reddedilmelidir."""
    uid = _create_user("can@ornek.com", "Can")

    with pytest.raises(ValueError):
        save_profile(uid, {"age_range": "999+"})

    with pytest.raises(ValueError):
        save_profile(uid, {"sensitivity": "çok aşırı"})

    with pytest.raises(ValueError):
        save_profile(uid, {"budget": "sınırsız"})

    with pytest.raises(ValueError):
        save_profile(uid, {"allergies": ["bilinmeyen_alerjen"]})

    with pytest.raises(ValueError):
        save_profile(uid, {"concerns": ["tıbbi tedavi"]})


def test_custom_allergy_is_cleaned_and_truncated(isolated_db: Path) -> None:
    """Ek alerji serbest metni temizlenmeli ve en fazla 60 karakterle sınırlandırılmalıdır."""
    uid = _create_user("elif@ornek.com", "Elif")
    long_text = "  \x00" + ("a" * 85) + "  "

    saved = save_profile(uid, {"custom_allergy": long_text})
    assert len(saved["custom_allergy"]) == MAX_CUSTOM_ALLERGY_LEN
    assert "\x00" not in saved["custom_allergy"]


def test_users_profiles_and_quizzes_are_isolated(isolated_db: Path) -> None:
    """İki farklı kullanıcının profili ve test sonucu birbirine karışmamalıdır."""
    uid1 = _create_user("birinci@ornek.com", "Birinci Kullanıcı")
    uid2 = _create_user("ikinci@ornek.com", "İkinci Kullanıcı")

    save_profile(
        uid1,
        {"age_range": "18-24", "sensitivity": "düşük", "budget": "düşük"},
    )
    save_profile(
        uid2,
        {"age_range": "45-54", "sensitivity": "yüksek", "budget": "yüksek"},
    )

    p1 = get_profile(uid1)
    p2 = get_profile(uid2)
    assert p1 is not None and p2 is not None
    assert p1["age_range"] == "18-24"
    assert p2["age_range"] == "45-54"
    assert p1["budget"] != p2["budget"]

    answers_1 = {f"q{i}": 0 for i in range(1, 11)}
    answers_2 = {f"q{i}": 1 for i in range(1, 11)}
    res1 = calculate_skin_type(answers_1)
    res2 = calculate_skin_type(answers_2)

    save_quiz_result(uid1, answers_1, res1)
    save_quiz_result(uid2, answers_2, res2)

    q1 = get_latest_quiz(uid1)
    q2 = get_latest_quiz(uid2)
    assert q1 is not None and q2 is not None
    assert q1["user_id"] == uid1
    assert q2["user_id"] == uid2
    assert q1["skin_type"] == res1["skin_type"]
    assert q2["skin_type"] == res2["skin_type"]


def test_save_and_get_latest_quiz_returns_most_recent(isolated_db: Path) -> None:
    """Birden fazla test sonucu kaydedildiğinde en son eklenen döndürülmelidir."""
    uid = _create_user("zeynep@ornek.com", "Zeynep")
    assert get_latest_quiz(uid) is None

    first_answers = {f"q{i}": 0 for i in range(1, 11)}
    first_result = calculate_skin_type(first_answers)
    save_quiz_result(uid, first_answers, first_result)

    second_answers = {f"q{i}": 1 for i in range(1, 11)}
    second_result = calculate_skin_type(second_answers)
    save_quiz_result(uid, second_answers, second_result)

    latest = get_latest_quiz(uid)
    assert latest is not None
    assert latest["skin_type"] == second_result["skin_type"]
    assert latest["answers"] == second_answers
    assert latest["scores"] == second_result["scores"]
    assert len(latest["tips"]) == 3


def test_invalid_user_id_and_quiz_result_rejected(isolated_db: Path) -> None:
    """Geçersiz user_id veya geçersiz test sonucu reddedilmelidir."""
    with pytest.raises(ValueError):
        get_profile(0)

    with pytest.raises(ValueError):
        get_profile(True)  # type: ignore[arg-type]

    uid = _create_user("mert@ornek.com", "Mert")
    with pytest.raises(ValueError):
        save_quiz_result(uid, {}, {"skin_type": "gecersiz", "scores": {}})
