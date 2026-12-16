"""Validate a completed math run against its saved artifacts.

This script does not call Ollama. It checks the invariants that matter for the
final experiment: complete 100-record coverage, unique keys, score joins,
reference-answer exclusion, token/status metadata, context limits and GPU
placement.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

import analyze
import run_benchmark as runner

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[1]
DEFAULT_CONFIG = BASE_DIR / "config.json"
DEFAULT_DATA = REPO_ROOT / "data" / "math_questions.json"
DEFAULT_RAW = REPO_ROOT / "results" / "math" / "raw_responses.jsonl"
DEFAULT_SCORES = REPO_ROOT / "results" / "math" / "scores.csv"
DEFAULT_SUMMARY = REPO_ROOT / "results" / "math" / "summary.csv"
DEFAULT_ENVIRONMENT = REPO_ROOT / "results" / "math" / "environment.json"
DEFAULT_OUT = REPO_ROOT / "results" / "math" / "validation.json"


def read_scores(path: Path, run_id: str) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle) if row.get("run_id") == run_id]
    return rows


def read_summary(path: Path) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["model"]: row for row in csv.DictReader(handle)}


def find_run(environment: dict[str, Any], run_id: str | None) -> str:
    if run_id is None:
        if len(environment) != 1:
            raise ValueError(
                "multiple runs found (" + ", ".join(sorted(environment)) + "); pass --run-id"
            )
        return next(iter(environment))
    if run_id not in environment:
        raise ValueError(f"run {run_id!r} is not in the environment file")
    return run_id


def check_messages(
    records: dict[tuple[str, int, int], dict[str, Any]],
    *,
    config: dict[str, Any],
    question_text: dict[tuple[int, int], str],
    errors: list[str],
) -> None:
    system = config["system"]
    for (model, question_id, turn), record in records.items():
        messages = record.get("messages_sent")
        if not isinstance(messages, list):
            errors.append(f"{model} {question_id}.{turn}: missing messages_sent")
            continue
        expected_turn_one = [
            {"role": "system", "content": system},
            {"role": "user", "content": question_text[(question_id, 1)]},
        ]
        if turn == 1:
            if messages != expected_turn_one:
                errors.append(f"{model} {question_id}.1: message history is not system + turn 1")
            continue
        first = records.get((model, question_id, 1))
        if first is None:
            errors.append(f"{model} {question_id}.2: missing turn-1 record")
            continue
        expected = [
            {"role": "system", "content": system},
            {"role": "user", "content": question_text[(question_id, 1)]},
            {"role": "assistant", "content": first.get("answer", "")},
            {"role": "user", "content": question_text[(question_id, 2)]},
        ]
        if messages != expected:
            errors.append(
                f"{model} {question_id}.2: history does not match system + question + actual answer + question"
            )


def validate(
    *,
    config: dict[str, Any],
    questions: list[dict[str, Any]],
    environment: dict[str, Any],
    run_id: str,
    raw_records: list[dict[str, Any]],
    score_rows: list[dict[str, str]],
    summary_rows: dict[str, dict[str, str]],
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    question_text = {
        (question["question_id"], turn["turn"]): turn["question"]
        for question in questions
        for turn in question["turns"]
    }
    expected_keys = set(question_text)
    models = list(config["models"])
    expected_records = len(models) * len(expected_keys)
    options = config["options"]
    num_ctx = int(options["num_ctx"])
    num_predict = int(options["num_predict"])

    keyed: dict[tuple[str, int, int], dict[str, Any]] = {}
    for record in raw_records:
        key = (record.get("model"), int(record.get("question_id", -1)), int(record.get("turn", -1)))
        if key in keyed:
            errors.append(f"duplicate raw key {key}")
        keyed[key] = record

    if len(raw_records) != expected_records:
        errors.append(
            f"raw log has {len(raw_records)} records for {run_id}, expected {expected_records}"
        )
    for model in models:
        model_keys = {key for key in keyed if key[0] == model}
        missing = expected_keys - {(qid, turn) for _, qid, turn in model_keys}
        extra = {(qid, turn) for _, qid, turn in model_keys} - expected_keys
        if missing:
            errors.append(f"{model}: {len(missing)} missing turns")
        if extra:
            errors.append(f"{model}: {len(extra)} unexpected turns")
        if len(model_keys) != len(expected_keys):
            errors.append(
                f"{model}: {len(model_keys)} records, expected {len(expected_keys)}"
            )

    check_messages(keyed, config=config, question_text=question_text, errors=errors)

    for (model, question_id, turn), record in keyed.items():
        if record.get("options") != options:
            errors.append(f"{model} {question_id}.{turn}: options differ from config")
        if record.get("run_id") != run_id:
            errors.append(f"{model} {question_id}.{turn}: wrong run id")
        status = record.get("status", "ok")
        if status not in ("ok", "aborted"):
            errors.append(f"{model} {question_id}.{turn}: unknown status {status!r}")
        counts = record.get("token_counts") or {}
        if status == "ok" and not (
            isinstance(counts.get("prompt"), int)
            and isinstance(counts.get("completion"), int)
        ):
            errors.append(f"{model} {question_id}.{turn}: missing token counts")
        completion = counts.get("completion")
        prompt = counts.get("prompt")
        if isinstance(completion, int) and num_predict and completion >= num_predict:
            warnings.append(
                f"{model} {question_id}.{turn}: completion hit num_predict ({completion})"
            )
        if (
            isinstance(completion, int)
            and isinstance(prompt, int)
            and prompt + completion >= num_ctx - 32
        ):
            warnings.append(
                f"{model} {question_id}.{turn}: prompt+completion near num_ctx "
                f"({prompt}+{completion} vs {num_ctx})"
            )

    if len(score_rows) != expected_records:
        errors.append(
            f"scores.csv has {len(score_rows)} rows for {run_id}, expected {expected_records}"
        )
    score_keys = set()
    for row in score_rows:
        key = (row["model_digest"], int(row["question_id"]), int(row["turn"]))
        if key in score_keys:
            errors.append(f"duplicate score key {key}")
        score_keys.add(key)
        if row.get("correct") not in ("0", "1"):
            errors.append(f"score {row.get('question_id')}.{row.get('turn')}: invalid correct")
    raw_keys = {
        (record.get("model_digest"), int(record.get("question_id")), int(record.get("turn")))
        for record in raw_records
    }
    if score_keys != raw_keys:
        errors.append("scores.csv keys do not match raw response keys")

    digest_to_tag = {
        entry.get("digest"): entry.get("tag")
        for entry in environment.get("models", [])
        if entry.get("digest") and entry.get("tag")
    }
    for record in raw_records:
        if record.get("model") != digest_to_tag.get(record.get("model_digest")):
            errors.append(
                f"digest/tag mismatch for {record.get('model')} {record.get('question_id')}.{record.get('turn')}"
            )

    runtime = environment.get("runtime") or {}
    for model in models:
        entry = runtime.get(model)
        if not isinstance(entry, dict):
            errors.append(f"{model}: no runtime/ps metadata")
            continue
        size = entry.get("size")
        size_vram = entry.get("size_vram")
        if not (isinstance(size, int) and isinstance(size_vram, int)):
            errors.append(f"{model}: runtime entry has no size/size_vram")
        elif size_vram < size:
            errors.append(f"{model}: not fully on GPU ({size_vram}/{size} bytes in VRAM)")
        if entry.get("context_length") != num_ctx:
            errors.append(
                f"{model}: runtime context {entry.get('context_length')} != {num_ctx}"
            )

    # Recompute summaries from scores and compare the committed table.
    metrics = analyze.analyze(
        [
            {
                "model_digest": row["model_digest"],
                "question_id": int(row["question_id"]),
                "turn": int(row["turn"]),
                "correct": int(row["correct"]),
                "error_category": row.get("error_category", ""),
                "grader_notes": row.get("grader_notes", ""),
            }
            for row in score_rows
        ],
        questions,
        environment,
        raw=raw_records,
    )
    for row in metrics["summary"]:
        committed = summary_rows.get(row["model"])
        if committed is None:
            errors.append(f"summary.csv missing {row['model']}")
            continue
        if int(committed["correct"]) != row["correct"]:
            errors.append(
                f"summary.csv {row['model']}: correct {committed['correct']} != {row['correct']}"
            )
        if abs(float(committed["accuracy_pct"]) - row["accuracy_pct"]) > 0.05:
            errors.append(f"summary.csv {row['model']}: accuracy mismatch")

    return {
        "run_id": run_id,
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "counts": {
            "raw_records": len(raw_records),
            "score_rows": len(score_rows),
            "models": len(models),
            "questions": len(questions),
            "expected_turns_per_model": len(expected_keys),
        },
        "summary": metrics["summary"],
        "run_stats": metrics["run_stats"],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a completed math run.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--scores", type=Path, default=DEFAULT_SCORES)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--environment", type=Path, default=DEFAULT_ENVIRONMENT)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        config = runner.load_config(args.config)
        questions = runner.load_questions(args.data)
        environments = runner.read_json(args.environment, "environment")
        if not isinstance(environments, dict):
            raise ValueError("environment must be an object")
        run_id = find_run(environments, args.run_id)
        environment = environments[run_id]
        responses = runner.load_responses(args.raw)
        raw_records = [record for record in responses.values() if record.get("run_id") == run_id]
        score_rows = read_scores(args.scores, run_id)
        summary_rows = read_summary(args.summary)
        result = validate(
            config=config,
            questions=questions,
            environment=environment,
            run_id=run_id,
            raw_records=raw_records,
            score_rows=score_rows,
            summary_rows=summary_rows,
        )
    except (ValueError, runner.BenchmarkError, analyze.AnalyzeError) as exc:
        print(f"validate_run: error: {exc}", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"run: {run_id} | {len(raw_records)} raw | {len(score_rows)} scores")
    if result["warnings"]:
        print(f"warnings: {len(result['warnings'])} (see {args.out})")
    if result["errors"]:
        print(f"FAILED: {len(result['errors'])} errors (see {args.out})", file=sys.stderr)
        for error in result["errors"][:10]:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
