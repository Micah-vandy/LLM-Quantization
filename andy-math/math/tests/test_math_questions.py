"""Shape and sanity checks for the static questions + answer key."""

from __future__ import annotations

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "math_questions.json"
EXPECTED_IDS = list(range(111, 121))


def load_data() -> dict:
    with DATA_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def test_question_ids_and_order() -> None:
    questions = load_data()["questions"]
    assert [question["question_id"] for question in questions] == EXPECTED_IDS


def test_two_turns_per_question() -> None:
    for question in load_data()["questions"]:
        assert [turn["turn"] for turn in question["turns"]] == [1, 2]


def test_questions_and_answers_are_non_empty() -> None:
    for question in load_data()["questions"]:
        for turn in question["turns"]:
            assert turn["question"].strip()
            assert turn["answer"].strip()
            assert turn["accepted_forms"]
            assert all(form.strip() for form in turn["accepted_forms"])


def test_source_is_pinned() -> None:
    source = load_data()["source"]
    assert source["commit"] == "b494d0c6b4e7935f1764f8439e75da3e66beccc7"
    assert len(source["upstream_sha256"]) == 64
    assert source["upstream_bytes"] == 48929


def test_answer_key_has_a_version() -> None:
    assert load_data()["answer_key_version"] == "1"


def test_usage_warns_against_sending_answers() -> None:
    usage = load_data()["usage"]
    assert "never" in usage["runtime"].lower()
    assert "question" in usage["runtime"].lower()
