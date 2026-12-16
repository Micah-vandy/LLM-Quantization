"""Summarize the graded math run and render the figures.

Reads only saved files: ``results/math/scores.csv``,
``results/math/raw_responses.jsonl``, ``results/math/environment.json`` and
``data/math_questions.json``. No model is re-run.

Outputs under ``results/math/``:

- ``summary.csv``: per-model attempted/missing/correct, overall, turn-1,
  turn-2 and both-turn accuracy, and the delta versus FP16;
- ``paired_fp16.csv``: per-variant paired turn outcomes against FP16;
- ``error_categories.csv``: incorrect-turn counts by category;
- ``run_stats.csv``: completion outcomes and token use;
- ``question_level.csv``: correctness counts by question and turn;
- ``turn2_conditional.csv``: turn-2 outcomes conditional on turn 1.

Figures under ``figures/math/``:

- ``accuracy_by_model.png``
- ``turn_accuracy.png``
- ``correctness_heatmap.png``
- ``paired_fp16.png``
- ``accuracy_vs_size.png``
"""

from __future__ import annotations

import argparse
import csv
import os
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

import run_benchmark as runner

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[1]
DEFAULT_DATA = REPO_ROOT / "data" / "math_questions.json"
DEFAULT_SCORES = REPO_ROOT / "results" / "math" / "scores.csv"
DEFAULT_ENVIRONMENT = REPO_ROOT / "results" / "math" / "environment.json"
DEFAULT_RAW = REPO_ROOT / "results" / "math" / "raw_responses.jsonl"
DEFAULT_RESULTS_DIR = REPO_ROOT / "results" / "math"
DEFAULT_FIGURES_DIR = REPO_ROOT / "figures" / "math"

ERROR_CATEGORIES = (
    "arithmetic",
    "algebra/logic",
    "context carryover",
    "incomplete answer",
    "ambiguous answer",
    "other",
)

SUMMARY_FIELDS = (
    "model",
    "attempted",
    "missing",
    "correct",
    "accuracy_pct",
    "turn1_pct",
    "turn2_pct",
    "both_turns_pct",
    "delta_fp16_pp",
)
PAIRED_FIELDS = ("model", "compared", "only_fp16", "both", "only_variant", "neither")
CATEGORY_FIELDS = ("model", "error_category", "count")
RUN_STATS_FIELDS = (
    "model",
    "attempted",
    "missing",
    "status_ok",
    "status_aborted",
    "done_stop",
    "done_length",
    "done_repeat_limit",
    "empty_answers",
    "output_limit",
    "context_limit",
    "completion_mean",
    "completion_median",
    "completion_max",
    "prompt_mean",
    "prompt_median",
    "prompt_max",
    "total_completion_tokens",
)
QUESTION_FIELDS = (
    "question_id",
    "turn",
    "correct_count",
    "models_correct",
    "models_incorrect",
)
CONDITIONAL_FIELDS = (
    "model",
    "turn1_correct_turn2_correct",
    "turn1_correct_turn2_incorrect",
    "turn1_incorrect_turn2_correct",
    "turn1_incorrect_turn2_incorrect",
)

COLORS = {
    "fp16": "#5e81ac",
    "q8": "#81a1c1",
    "q6": "#88c0d0",
    "q4": "#a3be8c",
    "q2": "#bf616a",
    "turn1": "#88c0d0",
    "turn2": "#b48ead",
    "both": "#a3be8c",
    "only_fp16": "#5e81ac",
    "only_variant": "#ebcb8b",
    "neither": "#bf616a",
    "missing": "#4c566a",
    "text": "#2e3440",
    "grid": "#d8dee9",
}


class AnalyzeError(RuntimeError):
    """Raised when the saved results are incomplete or inconsistent."""


def condition_label(tag: str) -> str:
    """Return a short display label such as FP16, Q8 or Q2."""
    suffix = tag.rsplit("-", 1)[-1]
    lowered = suffix.lower()
    if lowered.startswith("fp16"):
        return "FP16"
    if len(lowered) > 1 and lowered[0] == "q" and lowered[1].isdigit():
        return suffix.split("_")[0].upper()
    return suffix.upper()


def model_sort_key(tag: str) -> tuple[int, int, str]:
    bits = {"FP16": 16, "Q8": 8, "Q6": 6, "Q4": 4, "Q2": 2}
    label = condition_label(tag)
    known = label in bits
    return (0 if known else 1, -bits.get(label, 99), tag)


def load_environment(path: Path, run_id: str | None) -> tuple[str, dict[str, Any]]:
    payload = runner.read_json(path, "environment")
    if not isinstance(payload, dict) or not payload:
        raise AnalyzeError("environment file must be a non-empty object")
    if run_id is None:
        if len(payload) != 1:
            raise AnalyzeError(
                "multiple runs found (" + ", ".join(sorted(payload)) + "); pass --run-id"
            )
        run_id = next(iter(payload))
    entry = payload.get(run_id)
    if not isinstance(entry, dict):
        raise AnalyzeError(f"run {run_id!r} is not in the environment file")
    models = entry.get("models")
    if not isinstance(models, list) or not models:
        raise AnalyzeError(f"run {run_id!r} has no model metadata")
    return run_id, entry


def load_scores(path: Path, run_id: str) -> list[dict[str, Any]]:
    try:
        handle = path.open(newline="", encoding="utf-8")
    except OSError as exc:
        raise AnalyzeError(f"cannot read scores at {path}: {exc}") from exc
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise AnalyzeError("scores.csv has no header")
        required = {
            "run_id",
            "model_digest",
            "question_id",
            "turn",
            "correct",
            "error_category",
            "grader_notes",
        }
        absent = required - set(reader.fieldnames)
        if absent:
            raise AnalyzeError("scores.csv is missing fields: " + ", ".join(sorted(absent)))
        rows = []
        for line_number, row in enumerate(reader, start=2):
            if row.get("run_id") != run_id:
                continue
            try:
                question_id = int(row["question_id"])
                turn = int(row["turn"])
                correct = int(row["correct"])
            except (TypeError, ValueError) as exc:
                raise AnalyzeError(
                    f"scores.csv line {line_number} has non-integer fields"
                ) from exc
            if turn not in (1, 2):
                raise AnalyzeError(f"scores.csv line {line_number}: turn must be 1 or 2")
            if correct not in (0, 1):
                raise AnalyzeError(
                    f"scores.csv line {line_number}: correct must be 0 or 1"
                )
            category = row.get("error_category") or ""
            if correct == 0 and category not in ERROR_CATEGORIES:
                raise AnalyzeError(
                    f"scores.csv line {line_number}: invalid error category {category!r}"
                )
            rows.append(
                {
                    "model_digest": row["model_digest"],
                    "question_id": question_id,
                    "turn": turn,
                    "correct": correct,
                    "error_category": category,
                    "grader_notes": row.get("grader_notes") or "",
                }
            )
    if not rows:
        raise AnalyzeError(f"no score rows for run {run_id!r}")
    return rows


def load_raw(path: Path, run_id: str) -> list[dict[str, Any]]:
    """Load the append-only response log for one run."""
    try:
        responses = runner.load_responses(path)
    except runner.BenchmarkError as exc:
        raise AnalyzeError(str(exc)) from exc
    records = [record for record in responses.values() if record.get("run_id") == run_id]
    if not records:
        raise AnalyzeError(f"no raw responses for run {run_id!r}")
    return records


def _mean(values: list[int | float]) -> float:
    return round(statistics.mean(values), 3) if values else 0.0


def _median(values: list[int | float]) -> float:
    return round(statistics.median(values), 3) if values else 0.0


def compute_run_stats(
    records: list[dict[str, Any]],
    *,
    model_tags: list[str],
    expected_keys: list[tuple[int, int]],
    options: dict[str, Any],
) -> list[dict[str, Any]]:
    """Summarize completion outcomes and token use for each model."""
    num_ctx = int(options.get("num_ctx", 0) or 0)
    num_predict = int(options.get("num_predict", 0) or 0)
    by_model: dict[str, list[dict[str, Any]]] = {tag: [] for tag in model_tags}
    for record in records:
        tag = record.get("model")
        if tag in by_model:
            by_model[tag].append(record)

    rows = []
    for tag in model_tags:
        items = by_model[tag]
        completions = []
        prompts = []
        status = Counter()
        done = Counter()
        empty = 0
        output_limit = 0
        context_limit = 0
        for record in items:
            status[record.get("status", "ok")] += 1
            reason = record.get("done_reason") or "unknown"
            done[reason] += 1
            answer = record.get("answer")
            if not isinstance(answer, str) or not answer.strip():
                empty += 1
            counts = record.get("token_counts") or {}
            prompt = counts.get("prompt")
            completion = counts.get("completion")
            if isinstance(prompt, (int, float)):
                prompts.append(prompt)
            if isinstance(completion, (int, float)):
                completions.append(completion)
                if num_predict and completion >= num_predict:
                    output_limit += 1
                if num_ctx and isinstance(prompt, (int, float)) and prompt + completion >= num_ctx - 32:
                    context_limit += 1
        rows.append(
            {
                "model": tag,
                "attempted": len(items),
                "missing": len(expected_keys) - len(items),
                "status_ok": status.get("ok", 0),
                "status_aborted": status.get("aborted", 0),
                "done_stop": done.get("stop", 0),
                "done_length": done.get("length", 0),
                "done_repeat_limit": done.get("repeat_limit", 0),
                "empty_answers": empty,
                "output_limit": output_limit,
                "context_limit": context_limit,
                "completion_mean": _mean(completions),
                "completion_median": _median(completions),
                "completion_max": max(completions, default=0),
                "prompt_mean": _mean(prompts),
                "prompt_median": _median(prompts),
                "prompt_max": max(prompts, default=0),
                "total_completion_tokens": int(sum(completions)) if completions else 0,
            }
        )
    return rows


def compute_question_level(
    per_model: dict[str, dict[tuple[int, int], int]],
    *,
    model_tags: list[str],
    question_ids: list[int],
) -> list[dict[str, Any]]:
    rows = []
    for question_id in question_ids:
        for turn in (1, 2):
            correct = [tag for tag in model_tags if per_model[tag].get((question_id, turn)) == 1]
            incorrect = [tag for tag in model_tags if per_model[tag].get((question_id, turn)) == 0]
            rows.append(
                {
                    "question_id": question_id,
                    "turn": turn,
                    "correct_count": len(correct),
                    "models_correct": " ".join(correct),
                    "models_incorrect": " ".join(incorrect),
                }
            )
    return rows


def compute_turn2_conditional(
    per_model: dict[str, dict[tuple[int, int], int]],
    *,
    model_tags: list[str],
    question_ids: list[int],
) -> list[dict[str, Any]]:
    rows = []
    for tag in model_tags:
        counts = Counter()
        for question_id in question_ids:
            first = per_model[tag].get((question_id, 1))
            second = per_model[tag].get((question_id, 2))
            if first is None or second is None:
                continue
            if first == 1 and second == 1:
                counts["turn1_correct_turn2_correct"] += 1
            elif first == 1:
                counts["turn1_correct_turn2_incorrect"] += 1
            elif second == 1:
                counts["turn1_incorrect_turn2_correct"] += 1
            else:
                counts["turn1_incorrect_turn2_incorrect"] += 1
        rows.append({"model": tag, **{field: counts[field] for field in CONDITIONAL_FIELDS[1:]}})
    return rows


def analyze(
    scores: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    environment: dict[str, Any],
    raw: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute summary rows, paired counts, error categories and run statistics."""
    model_entries = environment["models"]
    digest_to_tag = {}
    for entry in model_entries:
        tag = entry.get("tag")
        digest = entry.get("digest")
        if not tag or not digest:
            raise AnalyzeError("environment model entry is missing tag or digest")
        digest_to_tag[digest] = tag
    model_tags = sorted(digest_to_tag.values(), key=model_sort_key)
    if len(set(model_tags)) != len(model_tags):
        raise AnalyzeError("environment contains duplicate model tags")
    size_by_tag = {
        entry.get("tag"): entry.get("size_bytes")
        for entry in model_entries
        if entry.get("tag")
    }

    question_ids = [question["question_id"] for question in questions]
    expected_keys = [(question_id, turn) for question_id in question_ids for turn in (1, 2)]
    expected_set = set(expected_keys)

    per_model: dict[str, dict[tuple[int, int], int]] = {
        tag: {} for tag in model_tags
    }
    score_rows: dict[tuple[str, int, int], dict[str, Any]] = {}
    for row in scores:
        tag = digest_to_tag.get(row["model_digest"])
        if tag is None:
            raise AnalyzeError(
                f"score digest {row['model_digest'][:12]} is not in the environment"
            )
        key = (row["question_id"], row["turn"])
        if key not in expected_set:
            raise AnalyzeError(f"score key {key} is not in the question set")
        if key in per_model[tag]:
            raise AnalyzeError(f"duplicate score for {tag} {key}")
        per_model[tag][key] = row["correct"]
        score_rows[(tag, *key)] = row

    fp16_tags = [tag for tag in model_tags if condition_label(tag) == "FP16"]
    if len(fp16_tags) != 1:
        raise AnalyzeError("exactly one FP16 baseline model is required")
    fp16_tag = fp16_tags[0]
    fp16_scores = per_model[fp16_tag]

    summary = []
    for tag in model_tags:
        values = per_model[tag]
        attempted = len(values)
        missing = len(expected_keys) - attempted
        correct = sum(values.values())
        turn1_correct = sum(1 for key, value in values.items() if key[1] == 1 and value)
        turn2_correct = sum(1 for key, value in values.items() if key[1] == 2 and value)
        both_turns = sum(
            1
            for question_id in question_ids
            if values.get((question_id, 1)) == 1 and values.get((question_id, 2)) == 1
        )
        summary.append(
            {
                "model": tag,
                "attempted": attempted,
                "missing": missing,
                "correct": correct,
                "accuracy_pct": 100.0 * correct / len(expected_keys),
                "turn1_pct": 100.0 * turn1_correct / len(question_ids),
                "turn2_pct": 100.0 * turn2_correct / len(question_ids),
                "both_turns_pct": 100.0 * both_turns / len(question_ids),
                "delta_fp16_pp": 0.0,
            }
        )

    baseline_accuracy = next(
        row["accuracy_pct"] for row in summary if row["model"] == fp16_tag
    )
    for row in summary:
        row["delta_fp16_pp"] = row["accuracy_pct"] - baseline_accuracy

    paired = []
    for tag in model_tags:
        if tag == fp16_tag:
            continue
        counts = Counter()
        compared = 0
        for key in expected_keys:
            fp16_value = fp16_scores.get(key)
            variant_value = per_model[tag].get(key)
            if fp16_value is None or variant_value is None:
                continue
            compared += 1
            if fp16_value == 1 and variant_value == 1:
                counts["both"] += 1
            elif fp16_value == 1:
                counts["only_fp16"] += 1
            elif variant_value == 1:
                counts["only_variant"] += 1
            else:
                counts["neither"] += 1
        paired.append(
            {
                "model": tag,
                "compared": compared,
                "only_fp16": counts["only_fp16"],
                "both": counts["both"],
                "only_variant": counts["only_variant"],
                "neither": counts["neither"],
            }
        )

    category_counts: Counter[tuple[str, str]] = Counter()
    for tag in model_tags:
        for key, value in per_model[tag].items():
            if value == 0:
                row = score_rows[(tag, *key)]
                category_counts[(tag, row["error_category"])] += 1
    category_rows = [
        {"model": tag, "error_category": category, "count": count}
        for (tag, category), count in sorted(
            category_counts.items(),
            key=lambda item: (
                model_sort_key(item[0][0]),
                ERROR_CATEGORIES.index(item[0][1]),
            ),
        )
    ]

    return {
        "model_tags": model_tags,
        "question_ids": question_ids,
        "expected_keys": expected_keys,
        "per_model": per_model,
        "summary": summary,
        "paired": paired,
        "categories": category_rows,
        "run_stats": compute_run_stats(
            raw or [],
            model_tags=model_tags,
            expected_keys=expected_keys,
            options=((environment.get("config") or {}).get("values") or {}).get("options", {}),
        ),
        "question_level": compute_question_level(
            per_model, model_tags=model_tags, question_ids=question_ids
        ),
        "conditional": compute_turn2_conditional(
            per_model, model_tags=model_tags, question_ids=question_ids
        ),
        "model_sizes": [size_by_tag.get(tag) for tag in model_tags],
    }


def write_csv_atomic(
    path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def formatted_summary(summary: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for row in summary:
        rows.append(
            {
                "model": row["model"],
                "attempted": row["attempted"],
                "missing": row["missing"],
                "correct": row["correct"],
                "accuracy_pct": f"{row['accuracy_pct']:.1f}",
                "turn1_pct": f"{row['turn1_pct']:.1f}",
                "turn2_pct": f"{row['turn2_pct']:.1f}",
                "both_turns_pct": f"{row['both_turns_pct']:.1f}",
                "delta_fp16_pp": f"{row['delta_fp16_pp']:.1f}",
            }
        )
    return rows


def render_figures(
    *,
    metrics: dict[str, Any],
    figures_dir: Path,
) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    model_tags = metrics["model_tags"]
    labels = [condition_label(tag) for tag in model_tags]
    summary = metrics["summary"]
    per_model = metrics["per_model"]
    expected_keys = metrics["expected_keys"]
    question_count = len(metrics["question_ids"])
    total_turns = len(expected_keys)
    palette = [
        COLORS["fp16"],
        COLORS["q8"],
        COLORS["q6"],
        COLORS["q4"],
        COLORS["q2"],
    ]
    bar_colors = palette[: len(model_tags)]

    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": COLORS["text"],
            "text.color": COLORS["text"],
            "axes.labelcolor": COLORS["text"],
            "xtick.color": COLORS["text"],
            "ytick.color": COLORS["text"],
            "font.size": 10,
            "axes.titleweight": "bold",
        }
    )

    paths: list[Path] = []

    # 1. Overall accuracy.
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    values = [row["accuracy_pct"] for row in summary]
    bars = ax.bar(labels, values, color=bar_colors, edgecolor="white", linewidth=1)
    for bar, row in zip(bars, summary):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2,
            f"{row['correct']}/{total_turns}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_ylim(0, 108)
    ax.set_ylabel("Correct turns (%)")
    ax.set_title("Math accuracy by quantization (20 turns)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    path = figures_dir / "accuracy_by_model.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    paths.append(path)

    # 2. Turn 1 versus turn 2.
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    x = np.arange(len(model_tags))
    width = 0.38
    turn1 = np.array([row["turn1_pct"] for row in summary])
    turn2 = np.array([row["turn2_pct"] for row in summary])
    bars1 = ax.bar(x - width / 2, turn1, width, label="Turn 1", color=COLORS["turn1"])
    bars2 = ax.bar(x + width / 2, turn2, width, label="Turn 2", color=COLORS["turn2"])
    for bar, row in zip(bars1, summary):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2,
            f"{round(row['turn1_pct'] * question_count / 100)}/{question_count}",
            ha="center",
            fontsize=8,
        )
    for bar, row in zip(bars2, summary):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2,
            f"{round(row['turn2_pct'] * question_count / 100)}/{question_count}",
            ha="center",
            fontsize=8,
        )
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Correct turns (%)")
    ax.set_title("First-turn versus follow-up accuracy")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    path = figures_dir / "turn_accuracy.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    paths.append(path)

    # 3. Per-turn correctness heatmap.
    matrix = np.full((len(expected_keys), len(model_tags)), np.nan)
    for row_index, key in enumerate(expected_keys):
        for column_index, tag in enumerate(model_tags):
            value = per_model[tag].get(key)
            if value is not None:
                matrix[row_index, column_index] = value
    cmap = ListedColormap([COLORS["neither"], COLORS["both"]]).with_extremes(
        bad=COLORS["missing"]
    )
    fig, ax = plt.subplots(figsize=(7.4, 8.2))
    ax.imshow(matrix, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(len(model_tags)), labels)
    ax.set_yticks(
        np.arange(len(expected_keys)),
        [f"{question_id}.{turn}" for question_id, turn in expected_keys],
    )
    ax.set_xticks(np.arange(-0.5, len(model_tags), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(expected_keys), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.4)
    ax.tick_params(which="minor", length=0)
    for row_index in range(len(expected_keys)):
        for column_index in range(len(model_tags)):
            value = matrix[row_index, column_index]
            if np.isnan(value):
                text = "-"
                color = "white"
            else:
                text = "1" if value == 1 else "0"
                color = "white" if value == 0 else COLORS["text"]
            ax.text(
                column_index,
                row_index,
                text,
                ha="center",
                va="center",
                fontsize=8,
                color=color,
            )
    ax.set_title("Per-turn correctness (question.turn)")
    ax.set_xlabel("Model condition")
    ax.legend(
        handles=[
            Patch(color=COLORS["both"], label="Correct"),
            Patch(color=COLORS["neither"], label="Incorrect"),
            Patch(color=COLORS["missing"], label="Missing"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.07),
        ncol=3,
        frameon=False,
    )
    fig.tight_layout()
    path = figures_dir / "correctness_heatmap.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    paths.append(path)

    # 4. Paired outcomes versus FP16.
    paired = metrics["paired"]
    fig, ax = plt.subplots(figsize=(7.8, 4.4))
    paired_labels = [condition_label(row["model"]) for row in paired]
    categories = (
        ("both", "Both correct", COLORS["both"]),
        ("only_fp16", "Only FP16", COLORS["only_fp16"]),
        ("only_variant", "Only variant", COLORS["only_variant"]),
        ("neither", "Neither", COLORS["neither"]),
    )
    bottom = np.zeros(len(paired))
    for key, label, color in categories:
        values = np.array([row[key] for row in paired], dtype=float)
        bars = ax.bar(paired_labels, values, bottom=bottom, label=label, color=color)
        for bar, value, base in zip(bars, values, bottom):
            if value:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    base + value / 2,
                    f"{int(value)}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white" if key in ("both", "only_fp16", "neither") else COLORS["text"],
                )
        bottom += values
    ax.set_ylim(0, max(bottom, default=1) + 1)
    ax.set_yticks(np.arange(0, 21, 5))
    ax.set_ylabel("Turns")
    ax.set_title("FP16 versus variant: paired turn outcomes")
    ax.legend(
        frameon=False,
        ncol=4,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    path = figures_dir / "paired_fp16.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)

    # 5. Accuracy versus nominal model file size.
    sizes = metrics.get("model_sizes") or []
    points = [
        (size / 1_000_000_000, row["accuracy_pct"], label, color)
        for size, row, label, color in zip(sizes, summary, labels, bar_colors)
        if isinstance(size, (int, float)) and size > 0
    ]
    if points:
        fig, ax = plt.subplots(figsize=(7.2, 4.4))
        for size_gb, accuracy, label, color in points:
            ax.scatter(size_gb, accuracy, s=70, color=color, edgecolor="white", linewidth=1)
            ax.annotate(
                label,
                (size_gb, accuracy),
                textcoords="offset points",
                xytext=(6, 6),
                fontsize=9,
                color=COLORS["text"],
            )
        ax.set_xlabel("Nominal model file size (GB)")
        ax.set_ylabel("Correct turns (%)")
        ax.set_title("Accuracy versus nominal model file size")
        ax.set_ylim(0, 108)
        ax.grid(color=COLORS["grid"], linewidth=0.8, alpha=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.text(
            0.99,
            0.02,
            "Nominal file size, not measured runtime VRAM",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8,
            color=COLORS["text"],
        )
        fig.tight_layout()
        path = figures_dir / "accuracy_vs_size.png"
        fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)

    return paths


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Summarize graded math scores and render figures."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--scores", type=Path, default=DEFAULT_SCORES)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--environment", type=Path, default=DEFAULT_ENVIRONMENT)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--run-id", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        run_id, environment = load_environment(args.environment, args.run_id)
        scores = load_scores(args.scores, run_id)
        raw = load_raw(args.raw, run_id)
        questions = runner.load_questions(args.data)
        metrics = analyze(scores, questions, environment, raw=raw)
        args.results_dir.mkdir(parents=True, exist_ok=True)
        write_csv_atomic(
            args.results_dir / "summary.csv",
            SUMMARY_FIELDS,
            formatted_summary(metrics["summary"]),
        )
        write_csv_atomic(args.results_dir / "paired_fp16.csv", PAIRED_FIELDS, metrics["paired"])
        write_csv_atomic(
            args.results_dir / "error_categories.csv",
            CATEGORY_FIELDS,
            metrics["categories"],
        )
        write_csv_atomic(
            args.results_dir / "run_stats.csv",
            RUN_STATS_FIELDS,
            metrics["run_stats"],
        )
        write_csv_atomic(
            args.results_dir / "question_level.csv",
            QUESTION_FIELDS,
            metrics["question_level"],
        )
        write_csv_atomic(
            args.results_dir / "turn2_conditional.csv",
            CONDITIONAL_FIELDS,
            metrics["conditional"],
        )
        figures = render_figures(metrics=metrics, figures_dir=args.figures_dir)
    except (AnalyzeError, runner.BenchmarkError) as exc:
        print(f"analyze: error: {exc}", file=sys.stderr)
        return 1

    print(f"run: {run_id} | {len(metrics['model_tags'])} models")
    print(
        f"{'model':<34} {'correct':>7} {'acc%':>7} {'turn1':>7} "
        f"{'turn2':>7} {'both':>7} {'delta':>7}"
    )
    for row in metrics["summary"]:
        print(
            f"{row['model']:<34} {row['correct']:>3}/{row['attempted']:<3} "
            f"{row['accuracy_pct']:>7.1f} {row['turn1_pct']:>7.1f} "
            f"{row['turn2_pct']:>7.1f} {row['both_turns_pct']:>7.1f} "
            f"{row['delta_fp16_pp']:>7.1f}"
        )
    print(
        f"wrote summary.csv, paired_fp16.csv, error_categories.csv, run_stats.csv, "
        f"question_level.csv, turn2_conditional.csv to {args.results_dir}"
    )
    print(f"wrote {len(figures)} figures to {args.figures_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
