"""Export a blinded grading sheet and join graded scores back to models.

Workflow:

1. ``export`` reads the append-only responses and the frozen answer key, then
   writes ``results/math/grading_sheet.json`` (shuffled, no model tags) plus
   ``results/math/grading_map.json`` (blind id -> model metadata). Refuses to
   overwrite an existing sheet without ``--force``.
2. The grader fills ``correct`` (0 or 1), ``error_category`` and ``grader_notes``
   for every response in the sheet.
3. ``join`` validates the sheet, maps blind ids back to ``(run_id, model,
   model_digest, question_id, turn)`` and writes ``results/math/scores.csv``.

The script does not grade; it only prepares and joins the tables.
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import tempfile
from pathlib import Path
from typing import Any

import run_benchmark as runner

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[1]
DEFAULT_DATA = REPO_ROOT / "data" / "math_questions.json"
DEFAULT_RAW = REPO_ROOT / "results" / "math" / "raw_responses.jsonl"
DEFAULT_SHEET = REPO_ROOT / "results" / "math" / "grading_sheet.json"
DEFAULT_MAP = REPO_ROOT / "results" / "math" / "grading_map.json"
DEFAULT_SCORES = REPO_ROOT / "results" / "math" / "scores.csv"

DEFAULT_SEED = 20261212
ERROR_CATEGORIES = (
    "arithmetic",
    "algebra/logic",
    "context carryover",
    "incomplete answer",
    "ambiguous answer",
    "other",
)
SCORE_FIELDS = (
    "run_id",
    "model_digest",
    "question_id",
    "turn",
    "correct",
    "reference_version",
    "error_category",
    "grader_notes",
)


class GradeError(RuntimeError):
    """Raised when the grading sheet or score table is invalid."""


def load_answer_key(path: Path) -> dict[str, Any]:
    payload = runner.read_json(path, "answer key")
    if not isinstance(payload, dict) or not isinstance(payload.get("questions"), list):
        raise GradeError("answer key must be an object with a 'questions' list")
    version = payload.get("answer_key_version")
    if not isinstance(version, str) or not version:
        raise GradeError("answer key is missing a non-empty answer_key_version")
    runner.load_questions(path)

    for question in payload["questions"]:
        for turn in question["turns"]:
            if not isinstance(turn.get("answer"), str) or not turn["answer"].strip():
                raise GradeError(
                    f"question {question['question_id']} turn {turn['turn']} "
                    "has no answer"
                )
            forms = turn.get("accepted_forms")
            if not isinstance(forms, list) or not forms or not all(
                isinstance(form, str) and form.strip() for form in forms
            ):
                raise GradeError(
                    f"question {question['question_id']} turn {turn['turn']} "
                    "has no accepted forms"
                )
    return payload


def answer_lookup(payload: dict[str, Any]) -> dict[tuple[int, int], dict[str, Any]]:
    lookup: dict[tuple[int, int], dict[str, Any]] = {}
    for question in payload["questions"]:
        for turn in question["turns"]:
            lookup[(question["question_id"], turn["turn"])] = {
                "question": turn["question"],
                "answer": turn["answer"],
                "accepted_forms": turn["accepted_forms"],
                "notes": turn.get("notes", ""),
            }
    return lookup


def select_run(
    responses: dict[tuple[str, str, int, int], dict[str, Any]],
    run_id: str | None,
) -> tuple[str, list[dict[str, Any]]]:
    run_ids = sorted({record["run_id"] for record in responses.values()})
    if not run_ids:
        raise GradeError("no responses found")
    if run_id is None:
        if len(run_ids) != 1:
            raise GradeError(
                "multiple runs found (" + ", ".join(run_ids) + "); pass --run-id"
            )
        run_id = run_ids[0]
    elif run_id not in run_ids:
        raise GradeError(f"run {run_id!r} not found in the response log")

    records = [record for record in responses.values() if record["run_id"] == run_id]
    if not records:
        raise GradeError(f"run {run_id!r} has no responses")
    return run_id, records


def validate_completeness(
    records: list[dict[str, Any]], lookup: dict[tuple[int, int], dict[str, Any]]
) -> None:
    expected = set(lookup)
    groups: dict[tuple[str, str], set[tuple[int, int]]] = {}
    for record in records:
        group = (record["model"], record["model_digest"])
        groups.setdefault(group, set()).add((record["question_id"], record["turn"]))
    for (model, digest), keys in sorted(groups.items()):
        missing = expected - keys
        extra = keys - expected
        if missing or extra:
            raise GradeError(
                f"{model} ({digest[:12]}) does not cover the answer key: "
                f"{len(missing)} missing, {len(extra)} extra"
            )


def export_sheet(
    *,
    raw_path: Path,
    data_path: Path,
    sheet_path: Path,
    map_path: Path,
    run_id: str | None,
    seed: int,
    force: bool,
) -> dict[str, Any]:
    if (sheet_path.exists() or map_path.exists()) and not force:
        raise GradeError(
            f"{sheet_path} or {map_path} already exists; pass --force to replace"
        )

    payload = load_answer_key(data_path)
    lookup = answer_lookup(payload)
    responses = runner.load_responses(raw_path)
    selected_run, records = select_run(responses, run_id)
    validate_completeness(records, lookup)

    random.Random(seed).shuffle(records)
    sheet_rows = []
    mapping: dict[str, dict[str, Any]] = {}
    for index, record in enumerate(records, start=1):
        blind_id = f"B{index:03d}"
        key = lookup[(record["question_id"], record["turn"])]
        sheet_rows.append(
            {
                "blind_id": blind_id,
                "question_id": record["question_id"],
                "turn": record["turn"],
                "status": record.get("status", "ok"),
                "done_reason": record.get("done_reason"),
                "question": key["question"],
                "response": record["answer"],
                "answer": key["answer"],
                "accepted_forms": key["accepted_forms"],
                "notes": key["notes"],
                "correct": None,
                "error_category": None,
                "grader_notes": "",
            }
        )
        mapping[blind_id] = {
            "run_id": record["run_id"],
            "model": record["model"],
            "model_digest": record["model_digest"],
            "question_id": record["question_id"],
            "turn": record["turn"],
        }

    sheet = {
        "run_id": selected_run,
        "answer_key_version": payload["answer_key_version"],
        "created_at": runner.utc_now(),
        "seed": seed,
        "instructions": (
            "For every response set correct to 0 or 1. If correct is 0, set "
            "error_category to one of the listed categories. Use grader_notes "
            "for ambiguity, equivalent forms and anything a reader needs to "
            "audit the decision. Leave correct null until graded."
        ),
        "error_categories": list(ERROR_CATEGORIES),
        "responses": sheet_rows,
    }
    map_document = {
        "run_id": selected_run,
        "answer_key_version": payload["answer_key_version"],
        "created_at": runner.utc_now(),
        "seed": seed,
        "blind_to_response": mapping,
    }
    runner.write_json_atomic(sheet_path, sheet)
    runner.write_json_atomic(map_path, map_document)
    return sheet


def write_csv_atomic(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=SCORE_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def join_scores(
    *,
    raw_path: Path,
    data_path: Path,
    sheet_path: Path,
    map_path: Path,
    out_path: Path,
) -> dict[str, Any]:
    payload = load_answer_key(data_path)
    key_version = payload["answer_key_version"]
    sheet = runner.read_json(sheet_path, "grading sheet")
    map_document = runner.read_json(map_path, "blinding map")
    if not isinstance(sheet, dict) or not isinstance(map_document, dict):
        raise GradeError("grading sheet and map must be JSON objects")
    if sheet.get("answer_key_version") != key_version:
        raise GradeError(
            f"sheet was graded against answer key version "
            f"{sheet.get('answer_key_version')!r}, current is {key_version!r}"
        )
    if map_document.get("answer_key_version") != key_version:
        raise GradeError("blinding map answer key version does not match")
    run_id = sheet.get("run_id")
    if not isinstance(run_id, str) or map_document.get("run_id") != run_id:
        raise GradeError("grading sheet and blinding map run ids do not match")

    rows = sheet.get("responses")
    mapping = map_document.get("blind_to_response")
    if not isinstance(rows, list) or not isinstance(mapping, dict):
        raise GradeError("sheet responses or map entries are malformed")
    if len(rows) != len(mapping):
        raise GradeError("grading sheet and blinding map have different sizes")

    responses = runner.load_responses(raw_path)
    run_responses = {
        key: record for key, record in responses.items() if record["run_id"] == run_id
    }

    joined: list[dict[str, Any]] = []
    seen: set[str] = set()
    ungraded: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            raise GradeError("each sheet response must be an object")
        blind_id = row.get("blind_id")
        if not isinstance(blind_id, str) or blind_id in seen:
            raise GradeError(f"invalid or duplicate blind id {blind_id!r}")
        seen.add(blind_id)
        target = mapping.get(blind_id)
        if not isinstance(target, dict):
            raise GradeError(f"blind id {blind_id} is not in the blinding map")

        correct = row.get("correct")
        if correct is None:
            ungraded.append(blind_id)
            continue
        if type(correct) is not int or correct not in (0, 1):
            raise GradeError(f"{blind_id}: correct must be 0 or 1")
        category = row.get("error_category")
        if correct == 0:
            if category not in ERROR_CATEGORIES:
                raise GradeError(
                    f"{blind_id}: error_category must be one of "
                    f"{', '.join(ERROR_CATEGORIES)}"
                )
        elif category not in (None, ""):
            raise GradeError(f"{blind_id}: correct responses have no error category")
        notes = row.get("grader_notes") or ""
        if not isinstance(notes, str):
            raise GradeError(f"{blind_id}: grader_notes must be a string")

        key = (
            target.get("run_id"),
            target.get("model_digest"),
            target.get("question_id"),
            target.get("turn"),
        )
        if key != (
            run_id,
            target.get("model_digest"),
            row.get("question_id"),
            row.get("turn"),
        ):
            raise GradeError(f"{blind_id}: sheet and map question/turn mismatch")
        record = run_responses.get(key)
        if record is None:
            raise GradeError(f"{blind_id}: no matching raw response for {key}")

        joined.append(
            {
                **target,
                "correct": correct,
                "reference_version": key_version,
                "error_category": category or "",
                "grader_notes": notes,
            }
        )

    if ungraded:
        preview = ", ".join(ungraded[:10])
        raise GradeError(
            f"{len(ungraded)} responses are still ungraded: {preview}"
            + (" ..." if len(ungraded) > 10 else "")
        )
    if len(joined) != len(run_responses):
        raise GradeError(
            f"score table has {len(joined)} rows but the run has "
            f"{len(run_responses)} raw responses"
        )
    expected_keys = {
        (record["run_id"], record["model_digest"], record["question_id"], record["turn"])
        for record in run_responses.values()
    }
    joined_keys = {
        (row["run_id"], row["model_digest"], row["question_id"], row["turn"])
        for row in joined
    }
    if joined_keys != expected_keys:
        missing = expected_keys - joined_keys
        raise GradeError(f"{len(missing)} raw responses have no score row")

    joined.sort(key=lambda row: (row["model"], row["question_id"], row["turn"]))
    write_csv_atomic(
        out_path,
        [
            {
                "run_id": row["run_id"],
                "model_digest": row["model_digest"],
                "question_id": row["question_id"],
                "turn": row["turn"],
                "correct": row["correct"],
                "reference_version": row["reference_version"],
                "error_category": row["error_category"],
                "grader_notes": row["grader_notes"],
            }
            for row in joined
        ],
    )

    summary: dict[str, dict[str, int]] = {}
    for row in joined:
        counts = summary.setdefault(row["model"], {"rows": 0, "correct": 0})
        counts["rows"] += 1
        counts["correct"] += row["correct"]
    return {"run_id": run_id, "summary": summary, "out_path": out_path}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export a blinded grading sheet and join graded scores."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    export = subparsers.add_parser(
        "export", help="write a blinded grading sheet and mapping"
    )
    export.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    export.add_argument("--data", type=Path, default=DEFAULT_DATA)
    export.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    export.add_argument("--map", type=Path, default=DEFAULT_MAP)
    export.add_argument("--run-id", default=None)
    export.add_argument("--seed", type=int, default=DEFAULT_SEED)
    export.add_argument(
        "--force", action="store_true", help="replace an existing sheet and map"
    )

    join = subparsers.add_parser(
        "join", help="validate the sheet and write scores.csv"
    )
    join.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    join.add_argument("--data", type=Path, default=DEFAULT_DATA)
    join.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    join.add_argument("--map", type=Path, default=DEFAULT_MAP)
    join.add_argument("--out", type=Path, default=DEFAULT_SCORES)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.command == "export":
            sheet = export_sheet(
                raw_path=args.raw,
                data_path=args.data,
                sheet_path=args.sheet,
                map_path=args.map,
                run_id=args.run_id,
                seed=args.seed,
                force=args.force,
            )
            print(
                f"grade: exported {len(sheet['responses'])} responses from run "
                f"{sheet['run_id']} to {args.sheet} (map: {args.map})"
            )
            return 0

        result = join_scores(
            raw_path=args.raw,
            data_path=args.data,
            sheet_path=args.sheet,
            map_path=args.map,
            out_path=args.out,
        )
        print(f"grade: wrote {result['out_path']} for run {result['run_id']}")
        for model, counts in result["summary"].items():
            accuracy = 100 * counts["correct"] / counts["rows"] if counts["rows"] else 0
            print(
                f"  {model}: {counts['correct']}/{counts['rows']} "
                f"({accuracy:.1f}%)"
            )
        return 0
    except (GradeError, runner.BenchmarkError) as exc:
        print(f"grade: error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("grade: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
