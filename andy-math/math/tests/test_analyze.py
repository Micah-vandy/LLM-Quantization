"""Tests for summary metrics, paired counts and figure rendering."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

import analyze

FP16 = "test:3b-instruct-fp16"
Q4 = "test:3b-instruct-q4_K_M"
FP16_DIGEST = "f" * 64
Q4_DIGEST = "q" * 64

QUESTIONS = [
    {"question_id": 111, "turns": [{"turn": 1}, {"turn": 2}]},
    {"question_id": 112, "turns": [{"turn": 1}, {"turn": 2}]},
]
ENVIRONMENT = {
    "models": [
        {"tag": FP16, "digest": FP16_DIGEST, "size_bytes": 6_000_000_000},
        {"tag": Q4, "digest": Q4_DIGEST, "size_bytes": 2_000_000_000},
    ]
}


def score(digest: str, question_id: int, turn: int, correct: int, category: str = "") -> dict:
    return {
        "model_digest": digest,
        "question_id": question_id,
        "turn": turn,
        "correct": correct,
        "error_category": category,
        "grader_notes": "",
    }


def scores() -> list[dict]:
    rows = [
        score(FP16_DIGEST, 111, 1, 1),
        score(FP16_DIGEST, 111, 2, 1),
        score(FP16_DIGEST, 112, 1, 1),
        score(FP16_DIGEST, 112, 2, 1),
        score(Q4_DIGEST, 111, 1, 1),
        score(Q4_DIGEST, 111, 2, 0, "arithmetic"),
        score(Q4_DIGEST, 112, 1, 1),
        score(Q4_DIGEST, 112, 2, 0, "algebra/logic"),
    ]
    return rows


def test_summary_and_paired_metrics() -> None:
    metrics = analyze.analyze(scores(), QUESTIONS, ENVIRONMENT)
    summary = {row["model"]: row for row in metrics["summary"]}

    fp16 = summary[FP16]
    assert fp16["correct"] == 4
    assert fp16["accuracy_pct"] == 100.0
    assert fp16["both_turns_pct"] == 100.0
    assert fp16["delta_fp16_pp"] == 0.0

    q4 = summary[Q4]
    assert q4["attempted"] == 4
    assert q4["missing"] == 0
    assert q4["correct"] == 2
    assert q4["accuracy_pct"] == 50.0
    assert q4["turn1_pct"] == 100.0
    assert q4["turn2_pct"] == 0.0
    assert q4["both_turns_pct"] == 0.0
    assert q4["delta_fp16_pp"] == -50.0

    assert metrics["model_tags"] == [FP16, Q4]
    paired = metrics["paired"]
    assert len(paired) == 1
    assert paired[0] == {
        "model": Q4,
        "compared": 4,
        "only_fp16": 2,
        "both": 2,
        "only_variant": 0,
        "neither": 0,
    }
    assert metrics["categories"] == [
        {"model": Q4, "error_category": "arithmetic", "count": 1},
        {"model": Q4, "error_category": "algebra/logic", "count": 1},
    ]


def test_missing_rows_are_counted_not_scored() -> None:
    rows = [row for row in scores() if not (row["model_digest"] == Q4_DIGEST and row["question_id"] == 112 and row["turn"] == 2)]
    metrics = analyze.analyze(rows, QUESTIONS, ENVIRONMENT)
    q4 = next(row for row in metrics["summary"] if row["model"] == Q4)

    assert q4["attempted"] == 3
    assert q4["missing"] == 1
    assert q4["correct"] == 2
    assert q4["accuracy_pct"] == 50.0
    assert q4["turn2_pct"] == 0.0
    paired = metrics["paired"][0]
    assert paired["compared"] == 3
    assert paired["both"] == 2
    assert paired["only_fp16"] == 1


def test_rejects_unknown_digest() -> None:
    rows = scores() + [score("x" * 64, 111, 1, 1)]
    with pytest.raises(analyze.AnalyzeError, match="not in the environment"):
        analyze.analyze(rows, QUESTIONS, ENVIRONMENT)


def test_rejects_duplicate_score() -> None:
    rows = scores() + [score(Q4_DIGEST, 111, 1, 0, "arithmetic")]
    with pytest.raises(analyze.AnalyzeError, match="duplicate score"):
        analyze.analyze(rows, QUESTIONS, ENVIRONMENT)


def test_rejects_unknown_question() -> None:
    rows = scores() + [score(Q4_DIGEST, 999, 1, 1)]
    with pytest.raises(analyze.AnalyzeError, match="not in the question set"):
        analyze.analyze(rows, QUESTIONS, ENVIRONMENT)


def test_run_stats_question_level_and_conditional() -> None:
    raw = [
        {
            "model": FP16,
            "question_id": 111,
            "turn": 1,
            "status": "ok",
            "done_reason": "stop",
            "answer": "a",
            "token_counts": {"prompt": 100, "completion": 200},
        },
        {
            "model": FP16,
            "question_id": 111,
            "turn": 2,
            "status": "ok",
            "done_reason": "length",
            "answer": "b",
            "token_counts": {"prompt": 400, "completion": 4096},
        },
        {
            "model": FP16,
            "question_id": 112,
            "turn": 1,
            "status": "ok",
            "done_reason": "stop",
            "answer": "c",
            "token_counts": {"prompt": 100, "completion": 200},
        },
        {
            "model": FP16,
            "question_id": 112,
            "turn": 2,
            "status": "aborted",
            "done_reason": "repeat_limit",
            "answer": "",
            "token_counts": {"prompt": 400, "completion": 0},
        },
    ]
    stats = analyze.compute_run_stats(
        raw,
        model_tags=[FP16],
        expected_keys=[(111, 1), (111, 2), (112, 1), (112, 2)],
        options={"num_ctx": 8192, "num_predict": 4096},
    )[0]
    assert stats["attempted"] == 4
    assert stats["status_aborted"] == 1
    assert stats["done_length"] == 1
    assert stats["output_limit"] == 1
    assert stats["empty_answers"] == 1
    assert stats["completion_max"] == 4096
    assert stats["total_completion_tokens"] == 4496

    metrics = analyze.analyze(scores(), QUESTIONS, ENVIRONMENT, raw=raw)
    q111 = next(row for row in metrics["question_level"] if row["question_id"] == 111 and row["turn"] == 1)
    assert q111["correct_count"] == 2
    assert q111["models_correct"] == f"{FP16} {Q4}"
    conditional = {row["model"]: row for row in metrics["conditional"]}
    assert conditional[FP16]["turn1_correct_turn2_correct"] == 2
    assert conditional[FP16]["turn1_incorrect_turn2_incorrect"] == 0


def test_formatted_summary_and_csv(tmp_path: Path) -> None:
    metrics = analyze.analyze(scores(), QUESTIONS, ENVIRONMENT)
    rows = analyze.formatted_summary(metrics["summary"])
    out = tmp_path / "summary.csv"
    analyze.write_csv_atomic(out, analyze.SUMMARY_FIELDS, rows)

    with out.open(newline="") as handle:
        read = list(csv.DictReader(handle))
    assert list(read[0]) == list(analyze.SUMMARY_FIELDS)
    q4 = next(row for row in read if row["model"] == Q4)
    assert q4["accuracy_pct"] == "50.0"
    assert q4["delta_fp16_pp"] == "-50.0"


def test_render_figures(tmp_path: Path) -> None:
    metrics = analyze.analyze(scores(), QUESTIONS, ENVIRONMENT)
    figures_dir = tmp_path / "figures"
    paths = analyze.render_figures(metrics=metrics, figures_dir=figures_dir)

    names = {path.name for path in paths}
    assert names == {
        "accuracy_by_model.png",
        "turn_accuracy.png",
        "correctness_heatmap.png",
        "paired_fp16.png",
        "accuracy_vs_size.png",
    }
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 1000


def test_load_scores_filters_run(tmp_path: Path) -> None:
    path = tmp_path / "scores.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "run_id",
                "model_digest",
                "question_id",
                "turn",
                "correct",
                "reference_version",
                "error_category",
                "grader_notes",
            ),
        )
        writer.writeheader()
        writer.writerow(
            {
                "run_id": "run-a",
                "model_digest": Q4_DIGEST,
                "question_id": 111,
                "turn": 1,
                "correct": 0,
                "reference_version": "1",
                "error_category": "arithmetic",
                "grader_notes": "x",
            }
        )
        writer.writerow(
            {
                "run_id": "run-b",
                "model_digest": Q4_DIGEST,
                "question_id": 111,
                "turn": 1,
                "correct": 1,
                "reference_version": "1",
                "error_category": "",
                "grader_notes": "",
            }
        )

    rows = analyze.load_scores(path, "run-a")
    assert len(rows) == 1
    assert rows[0]["correct"] == 0
    assert rows[0]["error_category"] == "arithmetic"


def test_load_environment_requires_run_id_when_ambiguous(tmp_path: Path) -> None:
    path = tmp_path / "environment.json"
    path.write_text(
        json.dumps(
            {
                "run-a": {"models": [{"tag": FP16, "digest": FP16_DIGEST}]},
                "run-b": {"models": [{"tag": Q4, "digest": Q4_DIGEST}]},
            }
        )
    )
    with pytest.raises(analyze.AnalyzeError, match="pass --run-id"):
        analyze.load_environment(path, None)
    run_id, entry = analyze.load_environment(path, "run-b")
    assert run_id == "run-b"
    assert entry["models"][0]["tag"] == Q4


def test_condition_labels() -> None:
    assert analyze.condition_label("qwen2.5:3b-instruct-fp16") == "FP16"
    assert analyze.condition_label("qwen2.5:3b-instruct-q8_0") == "Q8"
    assert analyze.condition_label("qwen2.5:3b-instruct-q6_K") == "Q6"
    assert analyze.condition_label("qwen2.5:3b-instruct-q4_K_M") == "Q4"
    assert analyze.condition_label("qwen2.5:3b-instruct-q2_K") == "Q2"
