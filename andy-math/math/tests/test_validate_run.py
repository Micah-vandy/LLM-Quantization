"""Tests for the saved-run validator."""

from __future__ import annotations

import validate_run

MODEL = "test:model-fp16"
DIGEST = "a" * 64
RUN_ID = "run-1"
CONFIG = {
    "models": [MODEL],
    "system": "Solve the mathematical problem and clearly state your final answer.",
    "options": {
        "temperature": 0,
        "seed": 42,
        "num_ctx": 8192,
        "num_predict": 4096,
        "num_gpu": 99,
    },
}
QUESTIONS = [
    {
        "question_id": 111,
        "turns": [
            {"turn": 1, "question": "Q111-1", "answer": "A111-1", "accepted_forms": ["A111-1"], "notes": ""},
            {"turn": 2, "question": "Q111-2", "answer": "A111-2", "accepted_forms": ["A111-2"], "notes": ""},
        ],
    },
    {
        "question_id": 112,
        "turns": [
            {"turn": 1, "question": "Q112-1", "answer": "A112-1", "accepted_forms": ["A112-1"], "notes": ""},
            {"turn": 2, "question": "Q112-2", "answer": "A112-2", "accepted_forms": ["A112-2"], "notes": ""},
        ],
    },
]
ENVIRONMENT = {
    "config": {"values": CONFIG},
    "models": [{"tag": MODEL, "digest": DIGEST, "size_bytes": 100}],
    "runtime": {
        MODEL: {
            "name": MODEL,
            "size": 100,
            "size_vram": 100,
            "context_length": 8192,
        }
    },
}


def raw_records() -> list[dict]:
    records = []
    for question in QUESTIONS:
        qid = question["question_id"]
        first_answer = f"answer-{qid}-1"
        records.append(
            {
                "run_id": RUN_ID,
                "model": MODEL,
                "model_digest": DIGEST,
                "question_id": qid,
                "turn": 1,
                "messages_sent": [
                    {"role": "system", "content": CONFIG["system"]},
                    {"role": "user", "content": question["turns"][0]["question"]},
                ],
                "answer": first_answer,
                "options": CONFIG["options"],
                "status": "ok",
                "done_reason": "stop",
                "token_counts": {"prompt": 100, "completion": 20},
            }
        )
        records.append(
            {
                "run_id": RUN_ID,
                "model": MODEL,
                "model_digest": DIGEST,
                "question_id": qid,
                "turn": 2,
                "messages_sent": [
                    {"role": "system", "content": CONFIG["system"]},
                    {"role": "user", "content": question["turns"][0]["question"]},
                    {"role": "assistant", "content": first_answer},
                    {"role": "user", "content": question["turns"][1]["question"]},
                ],
                "answer": f"answer-{qid}-2",
                "options": CONFIG["options"],
                "status": "ok",
                "done_reason": "stop",
                "token_counts": {"prompt": 200, "completion": 30},
            }
        )
    return records


def scores() -> list[dict[str, str]]:
    return [
        {
            "run_id": RUN_ID,
            "model_digest": DIGEST,
            "question_id": str(record["question_id"]),
            "turn": str(record["turn"]),
            "correct": "1",
            "error_category": "",
            "grader_notes": "",
        }
        for record in raw_records()
    ]


def test_valid_run_passes() -> None:
    result = validate_run.validate(
        config=CONFIG,
        questions=QUESTIONS,
        environment=ENVIRONMENT,
        run_id=RUN_ID,
        raw_records=raw_records(),
        score_rows=scores(),
        summary_rows={MODEL: {"correct": "4", "accuracy_pct": "100.0"}},
    )
    assert result["ok"] is True
    assert result["errors"] == []
    assert result["counts"]["raw_records"] == 4


def test_wrong_history_is_detected() -> None:
    records = raw_records()
    records[1]["messages_sent"][2]["content"] = "fabricated history"
    result = validate_run.validate(
        config=CONFIG,
        questions=QUESTIONS,
        environment=ENVIRONMENT,
        run_id=RUN_ID,
        raw_records=records,
        score_rows=scores(),
        summary_rows={MODEL: {"correct": "4", "accuracy_pct": "100.0"}},
    )
    assert result["ok"] is False
    assert any("history" in error for error in result["errors"])


def test_gpu_split_is_detected() -> None:
    environment = {
        **ENVIRONMENT,
        "runtime": {
            MODEL: {
                "name": MODEL,
                "size": 100,
                "size_vram": 50,
                "context_length": 8192,
            }
        },
    }
    result = validate_run.validate(
        config=CONFIG,
        questions=QUESTIONS,
        environment=environment,
        run_id=RUN_ID,
        raw_records=raw_records(),
        score_rows=scores(),
        summary_rows={MODEL: {"correct": "4", "accuracy_pct": "100.0"}},
    )
    assert result["ok"] is False
    assert any("not fully on GPU" in error for error in result["errors"])
