#!/usr/bin/env python3
"""Regenerate presentation figures from the authoritative final math run.

Reads only committed artifacts under ``math/results`` and
``math/data``. Writes SVG/PNG figures and a provenance manifest under
``presentation/public/figures``. Never modifies the research artifacts.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MATH = ROOT / "math"
RESULTS = MATH / "results"
FIGURES = ROOT / "presentation" / "public" / "figures"
ORIGINALS = FIGURES / "original"

BACKGROUND = "#FFFFFF"
PAPER = "#FAFAF7"
HEADING = "#20354B"
BODY = "#334155"
MUTED = "#64748B"
ACCENT = "#5E7FA6"
BORDER = "#DCE2E8"
POSITIVE = "#6B9060"
NEGATIVE = "#BD606A"
WARNING = "#D49A50"

MODEL_COLORS = {
    "FP16": "#5E7FA6",
    "Q8": "#809FBD",
    "Q6": "#87BFCD",
    "Q4": "#A2BB8B",
    "Q2": "#BD606A",
}
MODEL_ORDER = ["FP16", "Q8", "Q6", "Q4", "Q2"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def label(tag: str) -> str:
    suffix = tag.rsplit("-", 1)[-1].lower()
    if suffix.startswith("fp16"):
        return "FP16"
    return suffix.split("_")[0].upper()


def read_csv(name: str) -> list[dict[str, str]]:
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_environment() -> dict:
    payload = json.loads((RESULTS / "environment.json").read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or len(payload) != 1:
        raise RuntimeError("environment.json must contain exactly one run")
    return next(iter(payload.values()))


def setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": BACKGROUND,
            "axes.facecolor": BACKGROUND,
            "savefig.facecolor": BACKGROUND,
            "axes.edgecolor": HEADING,
            "axes.labelcolor": BODY,
            "text.color": BODY,
            "xtick.color": BODY,
            "ytick.color": BODY,
            "font.family": "sans-serif",
            "font.sans-serif": ["IBM Plex Sans", "DejaVu Sans"],
            "font.size": 13,
            "axes.titlesize": 17,
            "axes.labelsize": 14,
            "xtick.labelsize": 13,
            "ytick.labelsize": 13,
            "legend.fontsize": 12,
            "axes.titleweight": "normal",
            "svg.fonttype": "none",
            "svg.hashsalt": "ds5690-final",
        }
    )


def save(fig: plt.Figure, stem: str) -> list[Path]:
    FIGURES.mkdir(parents=True, exist_ok=True)
    svg = FIGURES / f"{stem}.svg"
    png = FIGURES / f"{stem}.png"
    fig.savefig(svg, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(png, dpi=240, bbox_inches="tight", pad_inches=0.12)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n", encoding="utf-8")
    plt.close(fig)
    return [svg, png]


def main() -> None:
    setup_style()
    FIGURES.mkdir(parents=True, exist_ok=True)
    ORIGINALS.mkdir(parents=True, exist_ok=True)

    summary_rows = read_csv("summary.csv")
    paired_rows = read_csv("paired_fp16.csv")
    score_rows = read_csv("scores.csv")
    environment = load_environment()
    sizes = {
        label(entry["tag"]): entry["size_bytes"] / 1_000_000_000
        for entry in environment["models"]
        if entry.get("tag") and entry.get("size_bytes")
    }
    summary = {label(row["model"]): row for row in summary_rows}
    paired = {label(row["model"]): row for row in paired_rows}
    digest_to_label = {
        entry["digest"]: label(entry["tag"])
        for entry in environment["models"]
        if entry.get("digest") and entry.get("tag")
    }

    outputs: list[Path] = []

    # 1. Overall accuracy.
    labels = MODEL_ORDER
    values = [float(summary[name]["accuracy_pct"]) for name in labels]
    fig, ax = plt.subplots(figsize=(9.6, 5.3))
    bars = ax.bar(labels, values, color=[MODEL_COLORS[name] for name in labels], width=0.62)
    for bar, name in zip(bars, labels):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2.5,
            f"{summary[name]['correct']}/{summary[name]['attempted']}",
            ha="center",
            va="bottom",
            fontsize=14,
            fontweight="bold",
            color=HEADING,
        )
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Correct turns (%)")
    ax.grid(axis="y", color=BORDER, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    outputs += save(fig, "accuracy_by_model")

    # 2. Turn 1 vs turn 2.
    fig, ax = plt.subplots(figsize=(9.6, 5.3))
    x = np.arange(len(labels))
    width = 0.34
    turn1 = np.array([float(summary[name]["turn1_pct"]) for name in labels])
    turn2 = np.array([float(summary[name]["turn2_pct"]) for name in labels])
    bars1 = ax.bar(x - width / 2, turn1, width, label="First turn", color=ACCENT)
    bars2 = ax.bar(x + width / 2, turn2, width, label="Follow-up", color=WARNING)
    for bars, values_turn in ((bars1, turn1), (bars2, turn2)):
        for bar, value in zip(bars, values_turn):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 2,
                f"{int(round(value / 10))}/10",
                ha="center",
                va="bottom",
                fontsize=11,
                color=HEADING,
            )
    ax.set_xticks(x, labels)
    for tick, name in zip(ax.get_xticklabels(), labels):
        tick.set_color(MODEL_COLORS[name])
        tick.set_fontweight("bold")
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Correct turns (%)")
    ax.grid(axis="y", color=BORDER, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    fig.tight_layout()
    outputs += save(fig, "turn_accuracy")

    # 3. Paired outcomes.
    fig, ax = plt.subplots(figsize=(9.6, 5.3))
    paired_labels = ["Q8", "Q6", "Q4", "Q2"]
    bottom = np.zeros(len(paired_labels))
    stacks = [
        ("both", "Both correct", POSITIVE),
        ("only_fp16", "Only FP16", ACCENT),
        ("only_variant", "Only variant", WARNING),
        ("neither", "Neither", NEGATIVE),
    ]
    for key, legend, color in stacks:
        values_stack = np.array([int(paired[name][key]) for name in paired_labels])
        bars = ax.bar(paired_labels, values_stack, bottom=bottom, label=legend, color=color, width=0.58)
        for bar, value, base in zip(bars, values_stack, bottom):
            if value:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    base + value / 2,
                    str(value),
                    ha="center",
                    va="center",
                    fontsize=12,
                    fontweight="bold",
                    color="white" if color in (POSITIVE, ACCENT, NEGATIVE) else HEADING,
                )
        bottom += values_stack
    ax.set_ylim(0, 21)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_ylabel("Turns")
    ax.grid(axis="y", color=BORDER, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4)
    fig.tight_layout()
    outputs += save(fig, "paired_fp16")

    # 4. Accuracy vs nominal size.
    fig, ax = plt.subplots(figsize=(9.6, 5.3))
    for name in labels:
        x_size = sizes[name]
        y_acc = float(summary[name]["accuracy_pct"])
        ax.scatter(x_size, y_acc, s=110, color=MODEL_COLORS[name], edgecolor="white", linewidth=1.4, zorder=3)
        ax.annotate(
            name,
            (x_size, y_acc),
            textcoords="offset points",
            xytext=(8, 7),
            fontsize=13,
            fontweight="bold",
            color=MODEL_COLORS[name],
        )
    ax.set_xlabel("Nominal model file size (GB)")
    ax.set_ylabel("Correct turns (%)")
    ax.set_ylim(0, 105)
    ax.set_xlim(1.0, 6.6)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(color=BORDER, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(
        0.99,
        0.02,
        "Nominal file size, not measured runtime VRAM",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=10,
        color=MUTED,
    )
    fig.tight_layout()
    outputs += save(fig, "accuracy_vs_size")

    # 5. Question-level heatmap.
    question_ids = list(range(111, 121))
    matrix = np.full((20, 5), np.nan)
    for row in score_rows:
        name = digest_to_label[row["model_digest"]]
        if name not in MODEL_ORDER:
            continue
        index = (int(row["question_id"]) - 111) * 2 + int(row["turn"]) - 1
        matrix[index, MODEL_ORDER.index(name)] = int(row["correct"])
    fig, ax = plt.subplots(figsize=(8.2, 11.0))
    cmap = ListedColormap([NEGATIVE, POSITIVE]).with_extremes(bad="#A8B0B8")
    ax.imshow(matrix, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(5), MODEL_ORDER)
    for tick, name in zip(ax.get_xticklabels(), MODEL_ORDER):
        tick.set_color(MODEL_COLORS[name])
        tick.set_fontweight("bold")
    ax.set_yticks(
        np.arange(20),
        [f"Q{qid} · T{turn}" for qid in question_ids for turn in (1, 2)],
    )
    ax.set_ylabel("Question · turn", fontsize=13)
    ax.tick_params(axis="x", labelsize=16, pad=8)
    ax.tick_params(axis="y", labelsize=13)
    ax.set_xticks(np.arange(-0.5, 5, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 20, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.3)
    ax.tick_params(which="minor", length=0)
    for question_index in range(1, 10):
        ax.axhline(question_index * 2 - 0.5, color=BACKGROUND, linewidth=3)
    for row_index in range(20):
        for column_index in range(5):
            value = matrix[row_index, column_index]
            ax.text(
                column_index,
                row_index,
                "—" if np.isnan(value) else str(int(value)),
                ha="center",
                va="center",
                fontsize=11.5,
                color="white" if value != 1 else HEADING,
            )
    ax.legend(
        handles=[
            Patch(color=POSITIVE, label="Correct"),
            Patch(color=NEGATIVE, label="Incorrect"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.045),
        ncol=2,
        frameon=False,
        fontsize=13,
    )
    fig.tight_layout()
    outputs += save(fig, "correctness_heatmap")

    # Copy original research PNGs for provenance/fallback.
    for source in sorted((MATH / "figures").glob("*.png")):
        shutil.copy2(source, ORIGINALS / source.name)

    source_files = [
        RESULTS / "summary.csv",
        RESULTS / "paired_fp16.csv",
        RESULTS / "scores.csv",
        RESULTS / "environment.json",
        MATH / "data" / "math_questions.json",
    ]
    manifest = {
        "run_id": environment["run_id"],
        "source_files": {str(path.relative_to(ROOT)): sha256(path) for path in source_files},
        "figures": {str(path.relative_to(ROOT)): sha256(path) for path in outputs},
        "originals": {
            str(path.relative_to(ROOT)): sha256(path)
            for path in sorted(ORIGINALS.glob("*.png"))
        },
    }
    (FIGURES / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(outputs)} presentation figures to {FIGURES}")
    print(f"copied {len(list(ORIGINALS.glob('*.png')))} original PNGs")
    print(f"run id: {environment['run_id']}")


if __name__ == "__main__":
    main()
