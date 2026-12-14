"""Tests for the blinded grading export and score join."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

import grade

MODEL_A = "test:model-a"
MODEL_B = "test:model-b"
DIGEST_A = "a" * 64
DIGEST_B = "b" * 64
RUN_ID = "run-1"

DATA = {
    "dataset": "test set",
    "answer_key_version": "test-1",
    "questions": [
        {
            "question_id": 111,
            "turns": [
                {
                    "turn": 1,
                    "question": "Q111-1",
                    "answer": "3",
                    "accepted_forms": ["3"],
                    "notes": "",
                },
                {
                    "turn": 2,
                    "question": "Q111-2",
                    "answer": "5π",
                    "accepted_forms": ["5π"],
                    "notes": "",
                },
            ],
        },
        {
            "question_id": 112,
            "turns": [
                {
                    "turn": 1,
                    "question": "Q112-1",
                    "answer": "12000",
                    "accepted_forms": ["12000"],
                    "notes": "",
                },
                {
                    "turn": 2,
                    "question": "Q112-2",
                    "answer": "2000",
                    "accepted_forms": ["2000"],
                    "notes": "",
                },
            ],
        },
    ],
}


def write_inputs(tmp_path: Path) -> tuple[Path, Path]:
    data_path = tmp_path / "data.json"
    data_path.write_text(json.dumps(DATA), encoding="utf-8")

    records = []
    for model, digest in ((MODEL_A, DIGEST_A), (MODEL_B, DIGEST_B)):
        for question in DATA["questions"]:
            for turn in question["turns"]:
                records.append(
                    {
                        "run_id": RUN_ID,
                        "model": model,
                        "model_digest": digest,
                        "question_id": question["question_id"],
                        "turn": turn["turn"],
                        "answer": f"reply {question['question_id']} {turn['turn']}",
                        "status": "ok",
                        "done_reason": "stop",
                    }
                )
    raw_path = tmp_path / "raw.jsonl"
    raw_path.write_text(
        "\n".join(json.dumps(record) for record in records) + "\n",
        encoding="utf-8",
    )
    return data_path, raw_path


def export(tmp_path: Path, **overrides) -> tuple[dict, Path, Path, Path]:
    data_path, raw_path = write_inputs(tmp_path)
    sheet_path = tmp_path / "sheet.json"
    map_path = tmp_path / "map.json"
    arguments = {
        "raw_path": raw_path,
        "data_path": data_path,
        "sheet_path": sheet_path,
        "map_path": map_path,
        "run_id": RUN_ID,
        "seed": 7,
        "force": False,
    }
    arguments.update(overrides)
    sheet = grade.export_sheet(**arguments)
    return sheet, sheet_path, map_path, raw_path


def graded_sheet(sheet_path: Path, *, correct: int = 1, category=None) -> None:
    sheet = json.loads(sheet_path.read_text())
    for row in sheet["responses"]:
        row["correct"] = correct
        row["error_category"] = category
        row["grader_notes"] = "checked"
    sheet_path.write_text(json.dumps(sheet), encoding="utf-8")


def test_export_blinds_and_covers_every_response(tmp_path: Path) -> None:
    sheet, sheet_path, map_path, _ = export(tmp_path)

    assert len(sheet["responses"]) == 8
    assert len({row["blind_id"] for row in sheet["responses"]}) == 8
    dumped = json.dumps(sheet)
    assert MODEL_A not in dumped
    assert MODEL_B not in dumped
    assert all(row["correct"] is None for row in sheet["responses"])
    assert sheet["error_categories"] == list(grade.ERROR_CATEGORIES)

    mapping = json.loads(map_path.read_text())["blind_to_response"]
    assert len(mapping) == 8
    assert {entry["model"] for entry in mapping.values()} == {MODEL_A, MODEL_B}
    assert all(row["blind_id"] in mapping for row in sheet["responses"])


def test_export_refuses_to_overwrite_without_force(tmp_path: Path) -> None:
    _, sheet_path, map_path, raw_path = export(tmp_path)
    data_path = tmp_path / "data.json"

    with pytest.raises(grade.GradeError, match="already exists"):
        grade.export_sheet(
            raw_path=raw_path,
            data_path=data_path,
            sheet_path=sheet_path,
            map_path=map_path,
            run_id=RUN_ID,
            seed=7,
            force=False,
        )

    sheet = grade.export_sheet(
        raw_path=raw_path,
        data_path=data_path,
        sheet_path=sheet_path,
        map_path=map_path,
        run_id=RUN_ID,
        seed=7,
        force=True,
    )
    assert len(sheet["responses"]) == 8


def test_join_writes_scores_csv(tmp_path: Path) -> None:
    _, sheet_path, map_path, raw_path = export(tmp_path)
    graded_sheet(sheet_path)
    data_path = tmp_path / "data.json"
    out_path = tmp_path / "scores.csv"

    result = grade.join_scores(
        raw_path=raw_path,
        data_path=data_path,
        sheet_path=sheet_path,
        map_path=map_path,
        out_path=out_path,
    )

    assert result["summary"][MODEL_A] == {"rows": 4, "correct": 4}
    assert result["summary"][MODEL_B] == {"rows": 4, "correct": 4}
    with out_path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 8
    assert list(rows[0]) == list(grade.SCORE_FIELDS)
    assert all(row["reference_version"] == "test-1" for row in rows)
    assert all(row["correct"] == "1" for row in rows)


def test_join_rejects_ungraded_rows(tmp_path: Path) -> None:
    _, sheet_path, map_path, raw_path = export(tmp_path)

    with pytest.raises(grade.GradeError, match="still ungraded"):
        grade.join_scores(
            raw_path=raw_path,
            data_path=tmp_path / "data.json",
            sheet_path=sheet_path,
            map_path=map_path,
            out_path=tmp_path / "scores.csv",
        )


def test_join_rejects_unknown_error_category(tmp_path: Path) -> None:
    _, sheet_path, map_path, raw_path = export(tmp_path)
    graded_sheet(sheet_path, correct=0, category="nonsense")

    with pytest.raises(grade.GradeError, match="error_category must be one of"):
        grade.join_scores(
            raw_path=raw_path,
            data_path=tmp_path / "data.json",
            sheet_path=sheet_path,
            map_path=map_path,
            out_path=tmp_path / "scores.csv",
        )


def test_join_rejects_changed_answer_key(tmp_path: Path) -> None:
    _, sheet_path, map_path, raw_path = export(tmp_path)
    graded_sheet(sheet_path)
    data_path = tmp_path / "data.json"
    payload = json.loads(data_path.read_text())
    payload["answer_key_version"] = "test-2"
    data_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(grade.GradeError, match="answer key version"):
        grade.join_scores(
            raw_path=raw_path,
            data_path=data_path,
            sheet_path=sheet_path,
            map_path=map_path,
            out_path=tmp_path / "scores.csv",
        )


def test_export_requires_run_id_when_multiple_runs(tmp_path: Path) -> None:
    data_path, raw_path = write_inputs(tmp_path)
    extra = {
        "run_id": "run-2",
        "model": MODEL_A,
        "model_digest": DIGEST_A,
        "question_id": 111,
        "turn": 1,
        "answer": "other",
        "status": "ok",
    }
    with raw_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(extra) + "\n")

    with pytest.raises(grade.GradeError, match="pass --run-id"):
        grade.export_sheet(
            raw_path=raw_path,
            data_path=data_path,
            sheet_path=tmp_path / "sheet.json",
            map_path=tmp_path / "map.json",
            run_id=None,
            seed=7,
            force=False,
        )
