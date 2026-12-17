"""Faz 2 Gün 1: 10 soruluk cilt tipi test motoru birim testleri."""

import pytest

from core.skin_quiz import QUESTIONS, SKIN_TYPE_INFO, calculate_skin_type


def _base_answers(default_choice: int = 0) -> dict[str, int]:
    """Tüm sorular için varsayılan seçenek indeksini döndürür."""
    return {question["id"]: default_choice for question in QUESTIONS}


def test_questions_structure_and_score_bounds() -> None:
    """QUESTIONS sabiti 10 soru, 3-4 seçenek ve 0-2 arası puan içermelidir."""
    assert len(QUESTIONS) == 10
    expected_ids = [f"q{i}" for i in range(1, 11)]
    assert [q["id"] for q in QUESTIONS] == expected_ids

    for question in QUESTIONS:
        options = question["options"]
        assert 3 <= len(options) <= 4
        for option in options:
            scores = option["scores"]
            assert set(scores.keys()) == {"kuru", "yagli", "hassas"}
            for value in scores.values():
                assert isinstance(value, int)
                assert 0 <= value <= 2


def test_skin_type_info_has_non_medical_descriptions_and_tips() -> None:
    """Her cilt tipi için 3 bakım ipucu bulunmalı ve yasaklı tıbbi dil olmamalıdır."""
    assert set(SKIN_TYPE_INFO.keys()) == {"normal", "kuru", "yagli", "karma", "hassas"}
    forbidden_words = ("tedavi eder", "geçirir", "iyileştirir", "hastalık", "ilaç")

    for info in SKIN_TYPE_INFO.values():
        assert isinstance(info["label"], str) and info["label"]
        assert isinstance(info["description"], str) and info["description"]
        assert len(info["tips"]) == 3
        combined = f"{info['description']} {' '.join(info['tips'])}".lower()
        for word in forbidden_words:
            assert word not in combined


def test_calculate_skin_type_normal() -> None:
    """Düşük kuru ve yağlı puanlarda sonuç normal dönmelidir."""
    answers = _base_answers(0)
    answers["q3"] = 1  # q3'te dengeli/normal seçenek 1. indekstedir
    result = calculate_skin_type(answers)

    assert result["skin_type"] == "normal"
    assert result["sensitive"] is False
    assert result["scores"] == {"kuru": 0, "yagli": 0, "hassas": 0}
    assert result["label"] == "Normal Cilt"
    assert len(result["tips"]) == 3
    assert result["sensitivity_info"] is None


def test_calculate_skin_type_kuru() -> None:
    """Kuru puanı baskın olduğunda sonuç kuru dönmelidir."""
    answers = {
        "q1": 1,
        "q2": 1,
        "q3": 0,
        "q4": 0,
        "q5": 0,
        "q6": 2,
        "q7": 1,
        "q8": 1,
        "q9": 1,
        "q10": 1,
    }
    result = calculate_skin_type(answers)

    assert result["skin_type"] == "kuru"
    assert result["sensitive"] is False
    assert result["scores"]["kuru"] == 16
    assert result["scores"]["yagli"] == 0
    assert result["label"] == "Kuru Cilt"


def test_calculate_skin_type_yagli() -> None:
    """Yağlı puanı baskın olduğunda sonuç yagli dönmelidir."""
    answers = {
        "q1": 0,
        "q2": 3,
        "q3": 3,
        "q4": 1,
        "q5": 1,
        "q6": 0,
        "q7": 3,
        "q8": 2,
        "q9": 0,
        "q10": 0,
    }
    result = calculate_skin_type(answers)

    assert result["skin_type"] == "yagli"
    assert result["sensitive"] is False
    assert result["scores"]["yagli"] == 12
    assert result["scores"]["kuru"] == 0
    assert result["label"] == "Yağlı Cilt"


def test_calculate_skin_type_karma() -> None:
    """Kuru ve yağlı puanları 8+ ve fark <= 2 olduğunda sonuç karma dönmelidir."""
    answers = {
        "q1": 2,
        "q2": 2,
        "q3": 2,
        "q4": 0,
        "q5": 0,
        "q6": 1,
        "q7": 2,
        "q8": 1,
        "q9": 2,
        "q10": 2,
    }
    result = calculate_skin_type(answers)

    assert result["scores"]["kuru"] == 11
    assert result["scores"]["yagli"] == 12
    assert result["skin_type"] == "karma"
    assert result["sensitive"] is False


def test_calculate_skin_type_with_sensitivity_flag() -> None:
    """Hassas puanı 8 ve üzerindeyken sensitive=True ve ek hassasiyet bilgisi dönmelidir."""
    answers = _base_answers(0)
    for qid in ("q1", "q4", "q5", "q6", "q8", "q10"):
        answers[qid] = 3

    result = calculate_skin_type(answers)

    assert result["scores"]["hassas"] == 12
    assert result["sensitive"] is True
    assert "(Hassasiyet Eğilimli)" in result["label"]
    assert result["sensitivity_info"] == SKIN_TYPE_INFO["hassas"]


@pytest.mark.parametrize(
    "bad_answers",
    [
        [],
        {"q1": 0},
        {**_base_answers(0), "q1": 99},
        {**_base_answers(0), "q1": -1},
        {**_base_answers(0), "q1": True},
    ],
)
def test_calculate_skin_type_rejects_invalid_inputs(bad_answers: object) -> None:
    """Eksik soru, aralık dışı indeks veya geçersiz tip ValueError fırlatmalıdır."""
    with pytest.raises(ValueError):
        calculate_skin_type(bad_answers)  # type: ignore[arg-type]
