"""Build the understated math-accuracy presentation handoff.

The deck is intentionally not the final team presentation. It contains the
Person 1 section plus question-level analysis and an appendix. All charts and
tables are generated from the committed results and question files.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = HERE / "assets"
RESULTS = ROOT / "results"
QUESTIONS_PATH = ROOT / "data" / "math_questions.json"
DECK = HERE / "math_accuracy_section.pptx"

PAPER = "#FBFBFA"
WHITE = "#FFFFFF"
INK = "#30353D"
MUTED = "#69727D"
GRID = "#D9DEE3"
BLUE = "#5B7898"
BLUE_LIGHT = "#8BA5BE"
TEAL = "#85AEB5"
GREEN = "#9EB58B"
RED = "#B96D73"
PURPLE = "#9D819B"
GOLD = "#C5A667"
FONT = "Aptos"
DISPLAY_FONT = "Aptos Display"
MODEL_COLORS = {"FP16": BLUE, "Q8": BLUE_LIGHT, "Q6": TEAL, "Q4": GREEN, "Q2": RED}


def rgb(value: str) -> RGBColor:
    value = value.lstrip("#")
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def condition_label(tag: str) -> str:
    suffix = tag.rsplit("-", 1)[-1].lower()
    return "FP16" if suffix.startswith("fp16") else suffix.split("_")[0].upper()


def read_csv(name: str) -> list[dict[str, str]]:
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_questions() -> list[dict]:
    return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))["questions"]


def load_environment() -> dict:
    """Return the single committed run environment."""
    payload = json.loads((RESULTS / "environment.json").read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or len(payload) != 1:
        raise RuntimeError("environment.json must contain exactly one run")
    return next(iter(payload.values()))


def setup_plot() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "axes.edgecolor": INK,
            "axes.labelcolor": INK,
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titleweight": "normal",
            "axes.titlepad": 12,
        }
    )


def save_figure(fig: plt.Figure, stem: str) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    fig.savefig(ASSETS / f"{stem}.png", dpi=240, bbox_inches="tight", facecolor=PAPER)
    svg_path = ASSETS / f"{stem}.svg"
    fig.savefig(svg_path, bbox_inches="tight", facecolor=PAPER)
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_path.read_text().splitlines()) + "\n",
        encoding="utf-8",
    )
    plt.close(fig)


def build_assets() -> dict[str, Path]:
    setup_plot()
    summary = read_csv("summary.csv")
    paired = read_csv("paired_fp16.csv")
    scores = read_csv("scores.csv")
    environment = load_environment()
    digest_to_label = {entry["digest"]: condition_label(entry["tag"]) for entry in environment["models"]}
    model_labels = [condition_label(row["model"]) for row in summary]
    colors = [MODEL_COLORS[name] for name in model_labels]
    assets: dict[str, Path] = {}

    # Overall accuracy.
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    values = [float(row["accuracy_pct"]) for row in summary]
    bars = ax.bar(model_labels, values, color=colors, width=0.62)
    for bar, row in zip(bars, summary):
        value = float(row["accuracy_pct"])
        ax.text(bar.get_x() + bar.get_width() / 2, value + 2.2, f"{row['correct']}/{row['attempted']}",
                ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.set_ylim(0, 108)
    ax.set_ylabel("Correct turns (%)")
    ax.set_title("Overall accuracy by model", loc="left", fontsize=16)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(pad=1.0)
    save_figure(fig, "accuracy_by_model")
    assets["accuracy"] = ASSETS / "accuracy_by_model.png"

    # First-turn versus follow-up accuracy.
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    x = np.arange(len(summary))
    width = 0.34
    turn1 = np.array([float(row["turn1_pct"]) for row in summary])
    turn2 = np.array([float(row["turn2_pct"]) for row in summary])
    bars1 = ax.bar(x - width / 2, turn1, width, label="Turn 1", color=TEAL)
    bars2 = ax.bar(x + width / 2, turn2, width, label="Turn 2", color=PURPLE)
    for bars, values in ((bars1, turn1), (bars2, turn2)):
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 2, f"{int(round(value / 10))}/10",
                    ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks(x, model_labels)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Correct turns (%)")
    ax.set_title("First-turn versus follow-up accuracy", loc="left", fontsize=16)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    fig.tight_layout(pad=1.0)
    save_figure(fig, "turn_accuracy")
    assets["turn"] = ASSETS / "turn_accuracy.png"

    # Paired outcomes versus FP16.
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    paired_labels = [condition_label(row["model"]) for row in paired]
    bottom = np.zeros(len(paired))
    stacks = [("both", "Both correct", GREEN), ("only_fp16", "Only FP16", BLUE),
              ("only_variant", "Only variant", GOLD), ("neither", "Neither", RED)]
    for key, legend, color in stacks:
        values = np.array([int(row[key]) for row in paired])
        bars = ax.bar(paired_labels, values, bottom=bottom, label=legend, color=color)
        for bar, value, base in zip(bars, values, bottom):
            if value:
                ax.text(bar.get_x() + bar.get_width() / 2, base + value / 2, str(value),
                        ha="center", va="center", color=WHITE if key in {"only_fp16", "neither"} else INK,
                        fontsize=10, fontweight="bold")
        bottom += values
    ax.set_ylim(0, 21)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_ylabel("Turns")
    ax.set_title("Paired outcomes versus FP16", loc="left", fontsize=16)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4)
    fig.tight_layout(pad=1.0)
    save_figure(fig, "paired_fp16")
    assets["paired"] = ASSETS / "paired_fp16.png"

    # Accuracy versus nominal model file size.
    size_by_label = {
        condition_label(entry["tag"]): entry["size_bytes"] / 1_000_000_000
        for entry in environment["models"]
        if entry.get("tag") and entry.get("size_bytes")
    }
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    for row, color in zip(summary, colors):
        name = condition_label(row["model"])
        size_gb = size_by_label[name]
        accuracy = float(row["accuracy_pct"])
        ax.scatter(size_gb, accuracy, s=90, color=color, edgecolor=WHITE, linewidth=1.2)
        ax.annotate(name, (size_gb, accuracy), textcoords="offset points", xytext=(7, 7), fontsize=11)
    ax.set_xlabel("Nominal model file size (GB)")
    ax.set_ylabel("Correct turns (%)")
    ax.set_title("Accuracy versus nominal model size", loc="left", fontsize=16)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(0.99, 0.02, "Nominal file size, not measured runtime VRAM", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8.5, color=MUTED)
    fig.tight_layout(pad=1.0)
    save_figure(fig, "accuracy_vs_size")
    assets["size"] = ASSETS / "accuracy_vs_size.png"

    # Question-level heatmap.
    question_ids = list(range(111, 121))
    matrix = np.full((20, 5), np.nan)
    for row in scores:
        label = digest_to_label[row["model_digest"]]
        if label not in model_labels:
            continue
        index = (int(row["question_id"]) - 111) * 2 + int(row["turn"]) - 1
        matrix[index, model_labels.index(label)] = int(row["correct"])
    fig, ax = plt.subplots(figsize=(8.8, 8.2))
    cmap = ListedColormap([RED, GREEN]).with_extremes(bad="#818994")
    ax.imshow(matrix, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(5), model_labels)
    ax.set_yticks(np.arange(20), [f"{qid}.{turn}" for qid in question_ids for turn in (1, 2)])
    ax.set_title("Correctness by question and turn", loc="left", fontsize=16)
    ax.set_xlabel("Model condition")
    ax.set_xticks(np.arange(-0.5, 5, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 20, 1), minor=True)
    ax.grid(which="minor", color=WHITE, linewidth=1.3)
    ax.tick_params(which="minor", length=0)
    for row_index in range(20):
        for column_index in range(5):
            value = matrix[row_index, column_index]
            ax.text(column_index, row_index, "—" if np.isnan(value) else str(int(value)),
                    ha="center", va="center", color=WHITE if value != 1 else INK, fontsize=8)
    fig.tight_layout(pad=1.0)
    save_figure(fig, "correctness_heatmap")
    assets["heatmap"] = ASSETS / "correctness_heatmap.png"

    # Standalone Q117 analysis card, with square columns and no decorative cards.
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    ax.axvline(5, ymin=0.08, ymax=0.92, color=GRID, linewidth=1.2)
    ax.text(0.35, 3.3, "QUESTION 117 · TURN 2", fontsize=10, color=BLUE, fontweight="bold")
    ax.text(0.35, 2.65, r"$|x + 10| < 5$", fontsize=24, color=INK, fontweight="bold")
    ax.text(0.35, 1.95, r"$-15 < x < -5$", fontsize=18, color=INK)
    ax.text(0.35, 1.25, "−14 through −6 = 9 integers", fontsize=12, color=GREEN, fontweight="bold")
    ax.text(5.35, 3.3, "MODEL RESPONSES", fontsize=10, color=RED, fontweight="bold")
    ax.text(5.35, 2.65, "Range was correct", fontsize=20, color=INK, fontweight="bold")
    ax.text(5.35, 1.95, "Final count was 4 or 5", fontsize=20, color=RED, fontweight="bold")
    ax.text(5.35, 1.25, "FP16 made the same counting error.", fontsize=12, color=MUTED)
    fig.tight_layout(pad=0.2)
    save_figure(fig, "q117_error_card")
    assets["error"] = ASSETS / "q117_error_card.png"

    return assets


def add_text(slide, text, x, y, w, h, *, size=18, color=INK, bold=False, font=FONT,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.background()
    box.line.fill.background()
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = valign
    p = frame.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    return box


def add_box(slide, x, y, w, h, *, fill=WHITE, line=GRID):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(0.8)
    return shape


def add_line(slide, x, y, w, *, color=GRID, height=0.012):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def add_image(slide, path: Path, x, y, w, h):
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def background(slide, color=PAPER):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def header(slide, number, title):
    add_text(slide, title, 0.68, 0.45, 11.4, 0.48, size=26, color=INK, bold=True, font=DISPLAY_FONT)
    add_line(slide, 0.68, 1.12, 12.0, color=BLUE, height=0.018)
    add_text(slide, f"{number:02d}", 12.15, 0.52, 0.5, 0.2, size=9, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)


def footer(slide, number):
    add_text(slide, "Qwen2.5 3B Instruct · math subset of MT-Bench", 0.68, 7.12, 5.2, 0.16, size=7.5, color=MUTED)
    add_text(slide, f"{number:02d}", 12.15, 7.12, 0.5, 0.16, size=7.5, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)


def add_table(slide, rows, x, y, w, h, widths, *, header=True, font_size=11, header_fill="#E7EBEF"):
    # Callers pass the header as rows[0], so do not allocate an extra blank row.
    table_shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(w), Inches(h))
    table = table_shape.table
    for index, ratio in enumerate(widths):
        table.columns[index].width = Inches(w * ratio)
    row_offset = 1 if header else 0
    if header:
        headers = rows[0]
        rows = rows[1:]
        for column, value in enumerate(headers):
            cell = table.cell(0, column)
            cell.text = value
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(header_fill)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.035)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for paragraph in cell.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT
                for run in paragraph.runs:
                    run.font.name = FONT
                    run.font.size = Pt(font_size)
                    run.font.bold = True
                    run.font.color.rgb = rgb(INK)
    for row_index, row in enumerate(rows, start=row_offset):
        for column, value in enumerate(row):
            cell = table.cell(row_index, column)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(WHITE if row_index % 2 else PAPER)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.035)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for paragraph in cell.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT
                for run in paragraph.runs:
                    run.font.name = FONT
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = rgb(INK)
    return table_shape


def prepare_metrics():
    summary = read_csv("summary.csv")
    scores = read_csv("scores.csv")
    environment = load_environment()
    digest_to_label = {entry["digest"]: condition_label(entry["tag"]) for entry in environment["models"]}
    result_map = {}
    for row in scores:
        result_map[(int(row["question_id"]), int(row["turn"]), digest_to_label[row["model_digest"]])] = int(row["correct"])
    return summary, result_map


def build_pptx(assets: dict[str, Path]) -> None:
    summary, result_map = prepare_metrics()
    questions = load_questions()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    model_names = ["FP16", "Q8", "Q6", "Q4", "Q2"]

    # 1. Title.
    slide = prs.slides.add_slide(blank)
    background(slide)
    add_line(slide, 0.72, 0.85, 1.15, color=BLUE, height=0.05)
    add_text(slide, "Math Accuracy Across Quantization Levels", 0.72, 1.3, 10.8, 0.7, size=34, color=INK, bold=True, font=DISPLAY_FONT)
    add_text(slide, "Qwen2.5 3B Instruct on the MT-Bench math subset", 0.75, 2.25, 8.5, 0.35, size=17, color=MUTED)
    add_line(slide, 0.75, 3.15, 11.85, color=GRID, height=0.012)
    add_text(slide, "Andrew Whiteside · Person 1", 0.75, 3.55, 5.0, 0.3, size=14, color=INK, bold=True)
    add_text(slide, "Five model formats · 10 conversations · 20 turns per model", 0.75, 4.02, 7.0, 0.3, size=13, color=MUTED)
    add_text(slide, "Headline result", 0.75, 5.4, 2.0, 0.25, size=11, color=BLUE, bold=True)
    add_text(slide, "FP16 90% · Q8/Q6/Q4 70% · Q2 no usable answers", 0.75, 5.78, 10.8, 0.42, size=22, color=INK, bold=True, font=DISPLAY_FONT)
    footer(slide, 1)

    # 2. Introduction and background.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 2, "Introduction: Why Study Quantization?")
    add_text(slide, "Purpose", 0.78, 1.5, 2.0, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 0.78, 1.86, 5.3, color=GRID)
    add_text(slide, "Quantization can make a local model smaller and easier to run. The question is whether lower-precision weights change the model's ability to solve math problems and handle follow-up questions.", 0.8, 2.15, 5.25, 1.1, size=15, color=INK)
    add_text(slide, "This connects to transformer inference, numerical representation, autoregressive error propagation, and post-training model compression.", 0.8, 3.55, 5.25, 0.75, size=12, color=MUTED)
    add_text(slide, "Research question", 6.78, 1.5, 2.5, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 6.78, 1.86, 5.7, color=GRID)
    add_text(slide, "How does mathematical correctness change from FP16 across Q8, Q6, Q4 and Q2? Does follow-up accuracy fall more than first-answer accuracy?", 6.8, 2.15, 5.45, 0.95, size=15, color=INK, bold=True)
    add_text(slide, "Hypothesis", 6.78, 3.55, 2.0, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 6.78, 3.9, 5.7, color=GRID)
    add_text(slide, "Lower precision should reduce the nominal model footprint and may improve efficiency, but aggressive quantization may reduce accuracy. Accuracy need not decrease monotonically; ties or reversals are possible.", 6.8, 4.18, 5.45, 0.8, size=12.5, color=INK)
    add_text(slide, "Background: Qwen2.5 technical report · MT-Bench · llama.cpp", 0.8, 6.15, 6.8, 0.25, size=11, color=MUTED)
    add_text(slide, "No training or fine-tuning was used.", 8.0, 6.15, 4.4, 0.25, size=11, color=MUTED, align=PP_ALIGN.RIGHT)
    footer(slide, 2)

    # 3. Models and experimental setup.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 3, "Model and Experimental Setup")
    rows = [["Condition", "Ollama tag", "File size"]]
    environment = load_environment()
    sizes = {
        condition_label(entry["tag"]): f"{entry['size_bytes'] / 1_000_000_000:.2f} GB"
        for entry in environment["models"]
        if entry.get("tag") and entry.get("size_bytes")
    }
    for row in summary:
        name = condition_label(row["model"])
        rows.append([name, row["model"], sizes[name]])
    add_table(slide, rows, 0.68, 1.38, 12.0, 2.15, [0.17, 0.61, 0.22], font_size=10.4)
    add_text(slide, "Dataset and protocol", 0.72, 3.95, 2.5, 0.25, size=13, color=BLUE, bold=True)
    add_text(slide, "• MT-Bench math subset: IDs 111–120\n• 10 conversations, two turns each\n• Turn 2 used the model's actual turn-1 answer\n• References and answer key were never sent to models", 0.75, 4.32, 5.7, 1.2, size=11.2, color=INK)
    add_text(slide, "Controls", 6.8, 3.95, 2.0, 0.25, size=13, color=BLUE, bold=True)
    add_text(slide, "Temperature 0 · seed 42 · context 8192\nOutput limit 4096 · num_gpu 99 · one model at a time\nOllama 0.40.21 · RTX 5060 · 15.5 GiB RAM", 6.82, 4.32, 5.55, 1.1, size=11.2, color=INK)
    add_text(slide, "Nominal file sizes; K-quants use block-based mixed precision.", 0.72, 6.35, 7.0, 0.22, size=10.5, color=MUTED)
    footer(slide, 3)

    # 4. Overall results and turn comparison.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 4, "Overall Accuracy and Follow-Up Performance")
    add_image(slide, assets["accuracy"], 0.45, 1.35, 6.05, 3.9)
    add_image(slide, assets["turn"], 6.83, 1.35, 6.05, 3.9)
    add_line(slide, 0.72, 5.55, 11.9, color=GRID)
    add_text(slide, "FP16", 0.75, 5.82, 0.9, 0.25, size=14, color=BLUE, bold=True)
    add_text(slide, "18/20 · 90%", 1.72, 5.82, 1.45, 0.25, size=14, color=INK, bold=True)
    add_text(slide, "Q8 / Q6 / Q4", 4.05, 5.82, 1.55, 0.25, size=14, color=TEAL, bold=True)
    add_text(slide, "14/20 · 70% each", 5.7, 5.82, 1.75, 0.25, size=14, color=INK, bold=True)
    add_text(slide, "Q2", 8.45, 5.82, 0.55, 0.25, size=14, color=RED, bold=True)
    add_text(slide, "0/20 usable answers", 9.05, 5.82, 1.85, 0.25, size=14, color=INK, bold=True)
    add_text(slide, "Paired result: Q8, Q6 and Q4 each retained 14 of FP16's 18 correct turns, lost 4, and gained 0.", 0.75, 6.35, 11.5, 0.25, size=11.5, color=MUTED)
    footer(slide, 4)

    # 5. Question-level results.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 5, "Question-Level Results")
    add_image(slide, assets["heatmap"], 0.42, 1.3, 6.85, 5.45)
    issue_notes = {
        (111, 2): "FP16 correct; Q8/Q6/Q4 used 5π/2",
        (115, 2): "fare interpretation; all models missed key",
        (117, 2): "counted integers in a correct interval",
        (114, 2): "incorrect union calculation",
        (113, 2): "conditional probability reasoning",
    }
    issue_rows = [["Turn", "Correct", "Pattern"]]
    for (qid, turn), note in issue_notes.items():
        correct = sum(result_map[(qid, turn, name)] for name in model_names)
        issue_rows.append([f"{qid}.{turn}", f"{correct}/5", note])
    add_table(slide, issue_rows, 7.55, 1.55, 5.15, 3.15, [0.18, 0.18, 0.64], font_size=9.6)
    add_text(slide, "FP16 missed two turns: 115.2 and 117.2. The heatmap shows where quantized models also missed turns that FP16 answered correctly.", 7.58, 5.05, 4.95, 0.8, size=11.2, color=INK, bold=True)
    add_text(slide, "The complete 20-question list and expected answers remain in data/math_questions.json.", 7.58, 6.15, 4.9, 0.35, size=10.5, color=MUTED)
    footer(slide, 5)

    # 6. Error analysis.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 6, "Examples of Incorrect Responses")
    add_text(slide, "Question 117 · Turn 2", 0.78, 1.55, 2.4, 0.22, size=10, color=BLUE, bold=True)
    add_text(slide, "|x + 10| < 5", 0.78, 1.95, 4.2, 0.42, size=25, color=INK, bold=True, font=DISPLAY_FONT)
    add_text(slide, "−15 < x < −5", 0.78, 2.62, 4.2, 0.35, size=20, color=INK, bold=True)
    add_text(slide, "−14 through −6 = 9 integers", 0.78, 3.25, 4.5, 0.28, size=12, color=GREEN, bold=True)
    add_line(slide, 5.42, 1.5, 0.015, color=GRID, height=2.55)
    add_text(slide, "What the models did", 5.78, 1.55, 2.5, 0.22, size=10, color=RED, bold=True)
    add_text(slide, "Found the range correctly", 5.78, 2.0, 3.3, 0.35, size=17, color=INK, bold=True)
    add_text(slide, "Then answered 4 or 5", 5.78, 2.62, 3.3, 0.35, size=17, color=RED, bold=True)
    add_text(slide, "FP16 made the same counting error.", 5.78, 3.3, 3.4, 0.25, size=10.5, color=MUTED)
    add_text(slide, "Other patterns in the responses", 9.2, 1.52, 3.3, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 9.2, 1.88, 3.25, color=GRID)
    example_rows = [
        ["Turn", "Observed response", "What went wrong"],
        ["111.2", "FP16: 5π; Q8/Q6/Q4: 5π/2", "radius error; budget fixed truncation"],
        ["115.2", "$50 or $76 instead of frozen $100", "fare interpretation / context"],
        ["Q2", "20 aborts; no final answer", "unusable output, not a math answer"],
    ]
    add_table(slide, example_rows, 9.15, 2.2, 3.5, 2.65, [0.18, 0.44, 0.38], font_size=8.2)
    add_text(slide, "Question 117 is a useful example because the models did the inequality step correctly but still gave the wrong final count. Other failures included arithmetic, algebra/logic, context-carryover and unusable outputs.", 0.72, 5.15, 11.5, 0.55, size=11.5, color=INK)
    add_text(slide, "The sample is too small to say that a particular math topic is inherently more sensitive to quantization.", 0.72, 6.1, 11.5, 0.3, size=10.5, color=MUTED)
    footer(slide, 6)

    # 7. Results and limitations.
    slide = prs.slides.add_slide(blank)
    background(slide)
    header(slide, 7, "Results and Limitations")
    add_text(slide, "What this experiment supports", 0.78, 1.5, 3.3, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 0.78, 1.87, 5.45, color=GRID)
    add_text(slide, "• FP16 was the strongest condition at 90%.\n• Q8, Q6 and Q4 tied at 70%; Q4 had the smaller file.\n• No quantized model solved a turn that FP16 missed.\n• Q2 produced no usable math answers in this setup.", 0.82, 2.2, 5.4, 1.45, size=12, color=INK)
    add_text(slide, "Limitations", 6.85, 1.5, 2.2, 0.25, size=13, color=BLUE, bold=True)
    add_line(slide, 6.85, 1.87, 5.45, color=GRID)
    add_text(slide, "• 10 conversations and 20 dependent turns per model\n• one deterministic pass and one model family\n• provisional grading; author review pending\n• no speed or memory claims here", 6.9, 2.2, 5.25, 1.45, size=12, color=INK)
    add_line(slide, 0.78, 4.5, 11.55, color=GRID)
    add_text(slide, "Conclusion", 0.78, 4.82, 1.3, 0.25, size=12, color=BLUE, bold=True)
    add_text(slide, "For this model and dataset, FP16 is the accuracy reference. Q4 is the smallest of the tied 70% variants; the larger budget fixed the 111.2 truncation but not the intermediate models’ radius error.", 2.0, 4.78, 10.0, 0.45, size=13, color=INK, bold=True)
    add_text(slide, "Handoff → Person 2: quantization background and coding results", 0.78, 6.15, 8.5, 0.3, size=14, color=BLUE, bold=True)
    footer(slide, 7)

    prs.core_properties.title = "Math accuracy across quantization levels"
    prs.core_properties.subject = "Person 1 presentation handoff with question-level analysis"
    prs.core_properties.author = "Andrew Whiteside"
    prs.core_properties.comments = "Portable handoff section; not the final team deck."
    prs.save(DECK)
def write_manifest(assets: dict[str, Path]) -> None:
    source_files = [RESULTS / name for name in ("summary.csv", "paired_fp16.csv", "error_categories.csv", "run_stats.csv", "turn2_conditional.csv", "scores.csv")]
    manifest = {
        "purpose": "Portable Person 1 math-accuracy presentation assets; not the final team deck.",
        "source_run": load_environment()["run_id"],
        "slides": 7,
        "additional_analysis_slides": 0,
        "source_files": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_files},
        "assets": {
            **{key: str(path.relative_to(ROOT)) for key, path in assets.items()},
            **{f"{key}_svg": str(path.with_suffix(".svg").relative_to(ROOT)) for key, path in assets.items()},
        },
        "deck": str(DECK.relative_to(ROOT)),
        "notes": "Rebuild with: uv run python presentation/build_deck.py",
    }
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    assets = build_assets()
    build_pptx(assets)
    write_manifest(assets)
    print(f"wrote {DECK}")
    print(f"wrote {len(assets)} assets to {ASSETS}")


if __name__ == "__main__":
    main()
