"""Generate the research-paper-style math accuracy report.

Outputs:
  presentation/Math_Accuracy_Report.docx
  presentation/Math_Accuracy_Report.odt
  presentation/Math_Accuracy_Report.pdf

The report is built only from committed experiment artifacts. It does not run
Ollama or change any result.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
DATA_PATH = ROOT / "data" / "math_questions.json"
OUT_DOCX = HERE / "Math_Accuracy_Report.docx"
OUT_ODT = HERE / "Math_Accuracy_Report.odt"
OUT_PDF = HERE / "Math_Accuracy_Report.pdf"

MODEL_ORDER = ("FP16", "Q8", "Q6", "Q4", "Q2")
TABLE_FONT = "Times New Roman"
BODY_FONT = "Times New Roman"
HEAD_FONT = "Times New Roman"
GRAY = RGBColor(0x55, 0x5B, 0x63)
LIGHT_GRAY = "E8EBEE"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(name: str) -> list[dict[str, str]]:
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def load_environment() -> dict:
    """Return the single committed run environment."""
    payload = load_json(RESULTS / "environment.json")
    if not isinstance(payload, dict) or len(payload) != 1:
        raise RuntimeError("environment.json must contain exactly one run")
    return next(iter(payload.values()))


def label(tag: str) -> str:
    suffix = tag.rsplit("-", 1)[-1].lower()
    return "FP16" if suffix.startswith("fp16") else suffix.split("_")[0].upper()


def pct(value: float) -> str:
    return f"{value:.0f}%"


def clean(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def set_cell_shading(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=80, right=80) -> None:
    properties = cell._tc.get_or_add_tcPr()
    margins = OxmlElement("w:tcMar")
    for side, amount in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(amount))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    properties.append(margins)


def set_repeat_header(row) -> None:
    properties = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    properties.append(marker)


def keep_row_together(row) -> None:
    properties = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:cantSplit")
    properties.append(marker)


def set_page_number(paragraph) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instruction)
    run._r.append(end)


def add_footer(section) -> None:
    paragraph = section.footer.paragraphs[0]
    paragraph.text = ""
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
    left = paragraph.add_run("Math accuracy report · Person 1")
    left.font.name = TABLE_FONT
    left.font.size = Pt(8)
    left.font.color.rgb = GRAY
    paragraph.add_run("\tPage ")
    for run in paragraph.runs[-1:]:
        run.font.name = TABLE_FONT
        run.font.size = Pt(8)
        run.font.color.rgb = GRAY
    set_page_number(paragraph)
    for run in paragraph.runs[-1:]:
        run.font.name = TABLE_FONT
        run.font.size = Pt(8)
        run.font.color.rgb = GRAY


def configure_document() -> Document:
    document = Document()
    section = document.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    add_footer(section)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for name, size, before, after in (
        ("Heading 1", 15, 16, 7),
        ("Heading 2", 12.5, 12, 5),
        ("Heading 3", 11.5, 10, 4),
    ):
        style = document.styles[name]
        style.font.name = HEAD_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    return document


def add_paragraph(document: Document, text: str, *, space_after: float = 6, italic=False) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(space_after)
    run = paragraph.add_run(text)
    run.font.name = BODY_FONT
    run.font.size = Pt(11)
    run.italic = italic


def add_lead_paragraph(document: Document, lead: str, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(6)
    first = paragraph.add_run(lead)
    first.bold = True
    first.font.name = BODY_FONT
    first.font.size = Pt(11)
    rest = paragraph.add_run(text)
    rest.font.name = BODY_FONT
    rest.font.size = Pt(11)


def add_table_caption(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run(text)
    run.bold = True
    run.font.name = BODY_FONT
    run.font.size = Pt(9)


def add_table(
    document: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    widths: list[float],
    *,
    font_size: float = 9,
    align: list[str] | None = None,
) -> None:
    add_table_caption(document, caption)
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    header = table.rows[0]
    set_repeat_header(header)
    keep_row_together(header)
    for index, heading in enumerate(headers):
        cell = header.cells[index]
        cell.width = Inches(widths[index])
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if not align or align[index] == "left" else WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(heading)
        run.bold = True
        run.font.name = TABLE_FONT
        run.font.size = Pt(font_size)
        set_cell_shading(cell, LIGHT_GRAY)
        set_cell_margins(cell)
    for row_index, values in enumerate(rows):
        row = table.add_row()
        keep_row_together(row)
        for index, value in enumerate(values):
            cell = row.cells[index]
            cell.width = Inches(widths[index])
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if not align or align[index] == "left" else WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(str(value))
            run.font.name = TABLE_FONT
            run.font.size = Pt(font_size)
            set_cell_margins(cell)
            if row_index % 2 == 1:
                set_cell_shading(cell, "F7F8F9")
    document.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(document: Document, path: Path, caption: str, width: float = 6.25) -> None:
    document.add_picture(str(path), width=Inches(width))
    document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.paragraphs[-1].paragraph_format.space_after = Pt(2)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(caption)
    run.italic = True
    run.font.name = BODY_FONT
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY


def build_document() -> Document:
    summary = read_csv("summary.csv")
    paired = read_csv("paired_fp16.csv")
    categories = read_csv("error_categories.csv")
    run_stats = read_csv("run_stats.csv")
    conditional = read_csv("turn2_conditional.csv")
    scores = read_csv("scores.csv")
    raw = [json.loads(line) for line in (RESULTS / "raw_responses.jsonl").read_text(encoding="utf-8").splitlines()]
    environment = load_environment()
    questions = load_json(DATA_PATH)["questions"]
    digest_to_label = {entry["digest"]: label(entry["tag"]) for entry in environment["models"]}
    summary_map = {label(row["model"]): row for row in summary}
    run_stats_map = {label(row["model"]): row for row in run_stats}
    score_map = {
        (digest_to_label[row["model_digest"]], int(row["question_id"]), int(row["turn"])): int(row["correct"])
        for row in scores
    }
    raw_map = {(label(record["model"]), int(record["question_id"]), int(record["turn"])): record for record in raw}

    document = configure_document()

    # Title page.
    label_paragraph = document.add_paragraph()
    label_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label_paragraph.paragraph_format.space_before = Pt(30)
    label_run = label_paragraph.add_run("DS 5690 · GENERATIVE AI IN PRACTICE")
    label_run.font.name = BODY_FONT
    label_run.font.size = Pt(9)
    label_run.bold = True
    label_run.font.color.rgb = GRAY

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(14)
    title.paragraph_format.space_after = Pt(8)
    run = title.add_run("Mathematical Accuracy of Quantized\nQwen2.5 3B Instruct on MT-Bench")
    run.bold = True
    run.font.name = BODY_FONT
    run.font.size = Pt(23)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(22)
    run = subtitle.add_run("A controlled comparison of five weight-precision formats")
    run.font.name = BODY_FONT
    run.font.size = Pt(13)
    run.italic = True

    for text, size, bold in (
        ("Andrew Whiteside", 12, True),
        ("Person 1: mathematical accuracy experiment", 11, False),
        ("December 12, 2026", 11, False),
    ):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(4)
        run = paragraph.add_run(text)
        run.font.name = BODY_FONT
        run.font.size = Pt(size)
        run.bold = bold

    document.add_heading("Abstract", level=1).paragraph_format.space_before = Pt(26)
    add_paragraph(
        document,
        "This report compares five quantization levels of Qwen2.5 3B Instruct on the math subset "
        "of MT-Bench. The conditions are the same instruction-tuned model served through Ollama at "
        "FP16, Q8, Q6, Q4 and Q2, with nominal file sizes from 6.18 GB to 1.27 GB. Ten math "
        "conversations with two turns each were evaluated, giving 20 scored turns per model and "
        "100 responses in total. Generation used temperature 0, seed 42, an 8192-token context, a "
        "4096-token output limit, and one loaded model at a time. Each follow-up turn received the "
        "model's actual first answer, never the reference. Final answers were graded as correct or "
        "incorrect against a frozen answer key. FP16 scored 18/20 (90%). Q8, Q6 and Q4 each scored "
        "14/20 (70%), and Q2 produced no usable final answers in this run. Every working model was "
        "less accurate on follow-up turns than on first turns, and no quantized model solved a turn "
        "that FP16 missed. Q4 matched Q8 and Q6 while using a smaller file. The sample is small and "
        "the turns are dependent, so the results are descriptive and should not be generalized "
        "beyond this model, dataset and machine. The 100 scores are a provisional AI-assisted first "
        "pass pending author review.",
    )
    keywords = document.add_paragraph()
    keywords.paragraph_format.space_before = Pt(8)
    lead = keywords.add_run("Keywords: ")
    lead.bold = True
    lead.font.name = BODY_FONT
    lead.font.size = Pt(10)
    rest = keywords.add_run("quantization; Qwen2.5; MT-Bench; mathematical reasoning; local LLM evaluation; Ollama")
    rest.font.name = BODY_FONT
    rest.font.size = Pt(10)
    document.add_page_break()

    # 1. Introduction.
    document.add_heading("1. Introduction", level=1)
    add_paragraph(
        document,
        "Running a language model locally is often limited by storage and memory rather than by "
        "the model's nominal capabilities. Quantization reduces the precision used to store model "
        "weights, which can make a model easier to fit on a single consumer GPU. The trade-off is "
        "that the same model may produce different outputs after its weights are approximated. "
        "This report studies that trade-off for one narrow question: whether quantization changes "
        "the model's ability to solve math problems and to answer a follow-up question using its "
        "own previous response.",
    )
    add_paragraph(
        document,
        "The experiment uses Qwen2.5 3B Instruct [3], an instruction-tuned model that is small "
        "enough to run locally and strong enough to attempt multi-step math. The five conditions "
        "are the official Ollama tags for FP16, Q8, Q6, Q4 and Q2 [5]. They are not five different "
        "models. The architecture, parameter count and instruction tuning are constant; only the "
        "weight format changes. This makes the comparison a study of available quantization "
        "formats, not a controlled isolation of bit width from every other quantization design "
        "choice. K-quants, for example, use block-based mixed precision and their labels are "
        "nominal [8].",
    )
    document.add_heading("1.1 Research Question and Hypothesis", level=2)
    add_paragraph(
        document,
        "The primary question is: how does per-turn mathematical correctness differ from FP16 "
        "across Q8, Q6, Q4 and Q2? Two secondary questions follow. Does follow-up accuracy degrade "
        "more than first-answer accuracy? Which individual problems are sensitive to quantization? "
        "The hypothesis is that lower precision should reduce the nominal model footprint and may "
        "improve efficiency, but aggressive quantization may reduce accuracy. The change need not "
        "be monotonic across formats.",
    )
    add_paragraph(
        document,
        "Math is useful for this comparison because many final answers can be checked against an "
        "independently solved key. A model can also perform a correct intermediate step and still "
        "give a wrong final answer, which is exactly the kind of failure that a final-answer "
        "rubric should capture. The work connects to transformer inference, numerical "
        "representation, autoregressive generation and post-training model compression [1], [2], "
        "[8]. No training or fine-tuning is performed.",
    )

    # 2. Background.
    document.add_heading("2. Background and Related Work", level=1)
    add_paragraph(
        document,
        "Quantization represents weights with fewer bits or with block-based schemes that mix "
        "precisions. The GGUF format used by Ollama and llama.cpp supports several quantization "
        "families, including Q8, Q6, Q5, Q4 and Q2 variants [8]. The labels are useful for "
        "selecting a model file, but they do not mean that every weight in a Q4 file is exactly "
        "four bits. A comparison of released formats therefore answers a practical deployment "
        "question rather than a pure numerical-precision question.",
    )
    add_paragraph(
        document,
        "Qwen2.5 3B Instruct is a 3.09B-parameter causal language model with 36 layers, grouped "
        "query attention, and a 32,768-token context window [1], [3]. The Hugging Face model card "
        "marks this specific size as qwen-research rather than Apache-2.0; the Qwen Research "
        "License limits use to non-commercial purposes and requires the license and attribution "
        "notice for redistribution [4]. This report is a course evaluation and does not "
        "redistribute model weights.",
    )
    add_paragraph(
        document,
        "MT-Bench is a multi-turn benchmark introduced by Zheng et al. [2]. Its public question "
        "file contains eight categories with ten conversations each. The math category is the "
        "subset used here: IDs 111 through 120, with two turns per conversation. The upstream file "
        "was pinned to FastChat commit b494d0c6b4e7935f1764f8439e75da3e66beccc7, and its SHA-256 "
        "and retrieval date are stored with the local question file [7]. The references are "
        "grading material and were never sent to a model.",
    )
    add_paragraph(
        document,
        "Ollama provides a local HTTP interface to llama.cpp runners [5], [6]. The experiment "
        "uses the chat endpoint with explicit sampling options. This keeps the model files and "
        "runtime on one machine, avoids paid APIs, and makes the environment reproducible from "
        "the recorded versions and model digests.",
    )

    # 3. Methods.
    document.add_heading("3. Methods", level=1)
    document.add_heading("3.1 Models and Quantization Formats", level=2)
    add_paragraph(
        document,
        "All five conditions use the same instruction-tuned model at different weight precisions. "
        "The exact Ollama tags and file sizes are listed in Table 1. The size column comes from "
        "the Ollama model metadata recorded for the run. The listed sizes are nominal and should "
        "not be treated as exact average bits per weight.",
    )
    condition_rows = []
    size_map = {
        label(entry["tag"]): f"{entry['size_bytes'] / 1_000_000_000:.2f} GB"
        for entry in environment["models"]
        if entry.get("tag") and entry.get("size_bytes")
    }
    for name in MODEL_ORDER:
        tag = next(row["model"] for row in summary if label(row["model"]) == name)
        condition_rows.append([name, tag, size_map[name]])
    add_table(document, "Table 1. Model conditions.", ["Condition", "Ollama tag", "File size"], condition_rows, [1.0, 4.2, 1.2], font_size=9, align=["left", "left", "center"])

    document.add_heading("3.2 Dataset", level=2)
    add_paragraph(
        document,
        "The dataset is the math subset of MT-Bench [2], [7]. It contains ten conversations, IDs "
        "111 through 120, with two user turns and two reference answers per conversation. Every "
        "math conversation was used; no question was selected after seeing model performance. "
        "The local snapshot records the upstream URL, commit, SHA-256, byte count and retrieval "
        "date. The complete question list and expected answers are reproduced in Appendix A.",
    )

    document.add_heading("3.3 Experimental Controls", level=2)
    add_paragraph(
        document,
        "The run used temperature 0, seed 42, num_ctx 8192 and num_predict 4096. GPU placement was "
        "pinned with num_gpu 99 so that every layer was requested on the GPU. Only one model was "
        "loaded at a time, and each model was unloaded before the next condition. The system "
        "message was: \"Solve the mathematical problem and clearly state your final answer.\" No "
        "tools or retrieval were used. The runtime was Ollama 0.40.21 with ollama-cuda, on an "
        "NVIDIA RTX 5060 with 8 GB of VRAM. The full host record is in Appendix C.",
    )
    add_paragraph(
        document,
        "The 4096-token output budget follows a preliminary 1024-token pass that truncated long "
        "derivations, including question 111 turn 2. The final run uses one common budget for all "
        "models; the preliminary outputs are not part of the final analysis. FP16 at 8192 context "
        "used about 7.24 GiB and left roughly 0.5 GiB free. A 12288-context probe left about "
        "0.2 GiB and a 16384-context probe left about 58 MiB, so 8192 was the largest practical "
        "common context. No non-Q2 response hit the output limit or came near the context limit; "
        "the largest prompt and largest completion sum to 1,678 tokens, well below 8192.",
    )
    add_paragraph(
        document,
        "The fixed seed and temperature zero reduce variation, but they do not guarantee identical "
        "output across backends or versions. The run is one deterministic-looking pass, not a "
        "repeatability study.",
    )

    document.add_heading("3.4 Conversation Protocol", level=2)
    add_paragraph(
        document,
        "Each question started from an empty conversation. The system message and the original "
        "first user turn were sent, the assistant reply was saved, and that actual reply was "
        "appended to the history before the original second user turn was sent. The reference "
        "answer was never inserted into the history. This measures end-to-end conversational "
        "behavior, including error propagation from turn 1 to turn 2.",
    )
    add_paragraph(
        document,
        "A separate oracle-history experiment would replace the model's first answer with the "
        "correct one. That would isolate follow-up reasoning, but it is not the protocol used "
        "here and is left as future work.",
    )

    document.add_heading("3.5 Grading Rubric", level=2)
    add_paragraph(
        document,
        "The primary metric is binary correctness per turn. A final answer scores 1 when it is "
        "mathematically correct and meets the question requirements, including equivalent "
        "fractions, percentages, symbolic forms and units where applicable. A correct intermediate "
        "step with a wrong final answer scores 0. A truncated or empty answer with no valid final "
        "answer also scores 0. The grader was blind to model tags and used the frozen answer key; "
        "borderline cases and error categories are recorded in the score table.",
    )
    add_paragraph(
        document,
        "Question 115 turn 2 is ambiguous. The question asks for the total money earned by the bus "
        "when the ticket is $2 per person, but it does not say explicitly whether every boarding "
        "pays or only the 25 riders heading to the third stop. The frozen key follows the upstream "
        "reference and counts all 50 boardings: 38 at the terminal plus 4 and 8 later, for $100. "
        "The $50 reading is documented as an alternative. The sensitivity of the result to that "
        "choice is reported in Section 4.7.",
    )
    add_paragraph(
        document,
        "Ollama 0.40.21 aborts a generation when a token repeats too many times. Those turns are "
        "stored with status aborted, an empty answer and done reason repeat_limit. They score 0 "
        "because there is no valid final answer. They are reported as unusable output rather than "
        "as ordinary mathematical mistakes.",
    )

    document.add_heading("3.6 Metrics", level=2)
    add_paragraph(
        document,
        "The report uses the metrics defined in the design document. Overall accuracy is correct "
        "turns out of 20. Turn 1 and turn 2 accuracy are each out of 10. Both-turn success counts "
        "conversations where both turns are correct, out of 10. Baseline change is the variant "
        "accuracy minus FP16 accuracy in percentage points. The paired comparison counts turns "
        "correct in both, only FP16, only the variant, or neither. Error categories are arithmetic, "
        "algebra/logic, context carryover, incomplete answer, ambiguous answer and other.",
    )
    add_paragraph(
        document,
        "One turn is 5 percentage points. The two turns in a conversation are dependent, and 20 "
        "turns are not 20 independent conversations. The analysis is therefore descriptive; no "
        "significance test is claimed.",
    )

    document.add_heading("3.7 Reproducibility and Environment", level=2)
    add_paragraph(
        document,
        f"The run ID is {environment['run_id']}. The environment file records the config and data hashes, "
        "OS, CPU, RAM, GPU, driver, Python and requests versions, Ollama API and CLI versions, and "
        "the selected model digests, sizes, details and templates. Raw responses are append-only "
        "and keyed by (run_id, model_digest, question_id, turn). Grading is separate from "
        "generation. The analysis reads only saved scores, environment metadata and the frozen "
        "questions; it does not re-run a model.",
    )

    # 4. Results.
    document.add_heading("4. Results", level=1)
    document.add_heading("4.1 Overall Accuracy", level=2)
    add_paragraph(
        document,
        "FP16 answered 18 of 20 turns correctly (90%). Q8, Q6 and Q4 each answered 14 of 20 "
        "correctly (70%). Q2 answered none of the 20 turns with a usable final answer. The overall "
        "gap between FP16 and the three 70% variants is 20 percentage points. Q2 is 90 points behind "
        "FP16 because all 20 of its turns were repeat-limit aborts.",
    )
    overall_rows = []
    for name in MODEL_ORDER:
        row = summary_map[name]
        overall_rows.append([
            name,
            f"{row['correct']}/{row['attempted']}",
            pct(float(row["accuracy_pct"])),
            pct(float(row["turn1_pct"])),
            pct(float(row["turn2_pct"])),
            pct(float(row["both_turns_pct"])),
            "0" if name == "FP16" else f"{float(row['delta_fp16_pp']):+.0f}",
        ])
    add_table(
        document,
        "Table 2. Accuracy by model.",
        ["Model", "Correct", "Overall", "Turn 1", "Turn 2", "Both turns", "Change vs FP16 (pp)"],
        overall_rows,
        [0.85, 0.85, 0.85, 0.8, 0.8, 0.9, 1.35],
        font_size=8.8,
        align=["left", "center", "center", "center", "center", "center", "center"],
    )
    add_figure(document, FIGURES / "accuracy_by_model.png", "Figure 1. Overall accuracy by model. Counts are correct turns out of 20.")
    add_paragraph(
        document,
        "The observed ordering is non-increasing in bit width but not strictly decreasing: FP16 is "
        "highest, Q8/Q6/Q4 tie, and Q2 falls to zero. Q8 does not outperform Q6 or Q4, and the three "
        "variants are indistinguishable at this sample size. Q2 is a clear collapse, but its failure "
        "mode is different from a model that gives a short wrong answer: none of its turns produced "
        "a final answer at all.",
    )

    document.add_heading("4.2 Turn 1 versus Turn 2", level=2)
    add_paragraph(
        document,
        "Every working model was less accurate on the follow-up turn. FP16 dropped from 10/10 to "
        "7/10. Q8 dropped from 9/10 to 5/10. Q6 dropped from 10/10 to 4/10. Q4 dropped from 8/10 "
        "to 6/10. Q6 is the clearest example of why first-turn accuracy alone is not enough: it "
        "matched FP16 on first turns and then lost six follow-ups.",
    )
    add_figure(document, FIGURES / "turn_accuracy.png", "Figure 2. First-turn and follow-up accuracy for each model.")
    add_paragraph(
        document,
        "The paired comparison in Table 3 separates turns where FP16 and the variant agree from "
        "turns where they differ. Q8, Q6 and Q4 each retained 14 of FP16's 18 correct turns, lost "
        "4 and gained 0. No quantized model solved a turn that FP16 missed. Q2 had 18 only-FP16 "
        "turns, 0 both-correct turns and 2 both-wrong turns. The conditional table below separates "
        "follow-up misses that came after a correct first answer from those that followed a wrong "
        "one; not every turn-2 failure is error propagation.",
    )
    paired_rows = []
    for name in ("Q8", "Q6", "Q4", "Q2"):
        row = next(row for row in paired if label(row["model"]) == name)
        paired_rows.append([
            name,
            row["compared"],
            row["both"],
            row["only_fp16"],
            row["only_variant"],
            row["neither"],
        ])
    add_table(
        document,
        "Table 3. Paired turn outcomes versus FP16.",
        ["Variant", "Compared", "Both correct", "Only FP16", "Only variant", "Neither"],
        paired_rows,
        [0.85, 0.85, 1.05, 0.95, 1.0, 0.9],
        font_size=8.8,
        align=["left", "center", "center", "center", "center", "center"],
    )
    conditional_rows = []
    for name in MODEL_ORDER:
        row = next(r for r in conditional if label(r["model"]) == name)
        conditional_rows.append([
            name,
            row["turn1_correct_turn2_correct"],
            row["turn1_correct_turn2_incorrect"],
            row["turn1_incorrect_turn2_correct"],
            row["turn1_incorrect_turn2_incorrect"],
        ])
    add_table(
        document,
        "Table 4. Turn-2 outcomes conditional on turn 1.",
        ["Model", "T1 correct / T2 correct", "T1 correct / T2 wrong", "T1 wrong / T2 correct", "T1 wrong / T2 wrong"],
        conditional_rows,
        [0.8, 1.15, 1.15, 1.1, 1.05],
        font_size=8.5,
        align=["left", "center", "center", "center", "center"],
    )
    add_figure(document, FIGURES / "paired_fp16.png", "Figure 3. Paired outcomes for each variant against FP16, out of 20 turns.")

    document.add_heading("4.3 Question-Level Results", level=2)
    add_paragraph(
        document,
        "Figure 4 shows every scored turn. The hardest turns were 115 turn 2 and 117 turn 2, which "
        "no model answered correctly under the frozen key. Question 111 turn 2 was answered only "
        "by FP16; the other working models completed it but computed 5π/2 instead of 5π. Question "
        "114 turn 2 was also answered only by FP16, and question 113 turn 2 was answered by FP16 "
        "and Q4. The complete 20-question matrix is in Appendix B.",
    )
    add_figure(document, FIGURES / "correctness_heatmap.png", "Figure 4. Per-turn correctness. Rows are question and turn; columns are model conditions.")
    add_figure(document, FIGURES / "accuracy_vs_size.png", "Figure 5. Accuracy versus nominal model file size. Nominal size is not measured runtime VRAM.")

    hardest = []
    for question in questions:
        for turn in question["turns"]:
            qid, number = question["question_id"], turn["turn"]
            count = sum(score_map[(name, qid, number)] for name in MODEL_ORDER)
            hardest.append((count, qid, number))
    hardest.sort()
    hardest_rows = []
    pattern = {
        (111, 2): "FP16 correct 5π; Q8/Q6/Q4 used 5π/2",
        (115, 2): "fare interpretation",
        (117, 2): "counted integers in a correct interval",
        (114, 2): "union probability",
        (113, 2): "conditional probability",
        (116, 2): "did not express in y",
        (120, 1): "arithmetic substitution",
        (114, 1): "dice outcome count",
    }
    for count, qid, number in hardest[:8]:
        missed = ", ".join(name for name in MODEL_ORDER if score_map[(name, qid, number)] == 0)
        hardest_rows.append([f"{qid}.{number}", f"{count}/5", missed, pattern.get((qid, number), "incorrect final answer")])
    add_table(
        document,
        "Table 5. Turns with the most errors.",
        ["Turn", "Correct", "Models that missed it", "Pattern"],
        hardest_rows,
        [0.7, 0.7, 1.9, 3.2],
        font_size=8.5,
        align=["center", "center", "left", "left"],
    )

    document.add_heading("4.4 Error Categories", level=2)
    add_paragraph(
        document,
        "The error-category table separates arithmetic slips from algebra or logic errors, "
        "context-carryover errors, incomplete answers and ambiguous cases. Q2 is entirely in the "
        "incomplete category because its outputs were aborted or unusable. The other models show "
        "a mix; no single category explains all of the lost turns.",
    )
    category_map = {(label(row["model"]), row["error_category"]): int(row["count"]) for row in categories}
    category_rows = []
    for name in MODEL_ORDER:
        category_rows.append([
            name,
            str(category_map.get((name, "arithmetic"), 0)),
            str(category_map.get((name, "algebra/logic"), 0)),
            str(category_map.get((name, "context carryover"), 0)),
            str(category_map.get((name, "incomplete answer"), 0)),
            str(category_map.get((name, "ambiguous answer"), 0)),
            str(category_map.get((name, "other"), 0)),
        ])
    add_table(
        document,
        "Table 6. Incorrect turns by error category.",
        ["Model", "Arithmetic", "Algebra/logic", "Context carryover", "Incomplete", "Ambiguous", "Other"],
        category_rows,
        [0.85, 0.8, 1.0, 1.15, 0.9, 0.9, 0.6],
        font_size=8.5,
        align=["left", "center", "center", "center", "center", "center", "center"],
    )

    document.add_heading("4.5 Completion Outcomes and Token Use", level=2)
    add_paragraph(
        document,
        "The completion table separates ordinary stops from output-limit stops, "
        "repeat-limit aborts and empty answers. It also summarizes generated tokens. "
        "A length stop is not automatically a mathematical error: the response may "
        "still contain a valid final answer before the cutoff. The error-category "
        "table remains the authoritative record of why a turn scored 0.",
    )
    completion_rows = []
    for name in MODEL_ORDER:
        row = run_stats_map[name]
        completion_rows.append([
            name,
            row["status_ok"],
            row["status_aborted"],
            row["done_length"],
            row["empty_answers"],
            row["completion_mean"],
            row["completion_max"],
        ])
    add_table(
        document,
        "Table 7. Completion outcomes and generated tokens.",
        ["Model", "OK", "Aborted", "Length stops", "Empty", "Mean completion", "Max completion"],
        completion_rows,
        [0.75, 0.65, 0.8, 0.9, 0.65, 1.15, 1.15],
        font_size=8.6,
        align=["left", "center", "center", "center", "center", "center", "center"],
    )

    document.add_heading("4.6 Selected Responses", level=2)
    add_paragraph(
        document,
        "The raw response log is large, so this section quotes only representative examples. The "
        "full records, including prompts, histories and API metadata, remain in the repository.",
    )
    selected_q117 = []
    for name in MODEL_ORDER:
        record = raw_map[(name, 117, 2)]
        if record.get("status") == "aborted":
            excerpt = "Aborted before a final answer (repeat-limit guard)."
        else:
            answer = clean(record["answer"])
            excerpt = "…" + answer[-260:] if len(answer) > 260 else answer
        selected_q117.append([name, excerpt, "1" if score_map[(name, 117, 2)] else "0"])
    add_table(
        document,
        "Table 8. Question 117 turn 2 responses.",
        ["Model", "Final-answer excerpt", "Score"],
        selected_q117,
        [0.8, 5.3, 0.6],
        font_size=8.2,
        align=["left", "left", "center"],
    )
    add_paragraph(
        document,
        "Question 117 turn 2 is useful because the models consistently performed the inequality "
        "step correctly and then failed at the final count. Every working model derived the "
        "interval -15 < x < -5. The correct integers are -14 through -6, which is nine values. "
        "The working models answered four or five. FP16 made the same error, so this is not a "
        "quantization-specific failure. It does show that a correct intermediate step does not "
        "guarantee a correct final answer.",
    )
    add_paragraph(
        document,
        "Question 111 turn 2 is the output-budget result. FP16 completed it in 1,163 tokens and "
        "answered 5π. Q8, Q6 and Q4 also completed the response, but each computed 5π/2, "
        "corresponding to a circumradius of √10/2 instead of √5. No non-Q2 response hit the "
        "1024-token cutoff that affected the preliminary pass. Question 115 turn 2 is mostly an "
        "interpretation problem: Q4 and Q6 answered $50, while FP16 and Q8 answered $76. The frozen "
        "key uses $100, counting all 50 boardings.",
    )

    document.add_heading("4.7 Q2 Unusable Outputs", level=2)
    add_paragraph(
        document,
        "Q2 is not simply a low-scoring model in this run. All 20 of its turns were aborted by "
        "Ollama's token-repeat guard and produced no final answer. A different runtime or guard "
        "setting might return the same degenerate text without an error, but there would still be "
        "no valid final answer. The fair reading is that Q2 produced no usable math answers in this "
        "setup, not that its reasoning was tested and scored exactly zero.",
    )

    document.add_heading("4.8 Sensitivity to the 115 Turn 2 Ambiguity", level=2)
    add_paragraph(
        document,
        "If the $50 interpretation were accepted instead of the $100 key, Q6 and Q4 would each "
        "rise to 15/20 (75%). Q8 would stay at 14/20 and FP16 at 18/20. That would break the "
        "three-way tie and put Q6 and Q4 above Q8, although FP16 would remain first. The frozen key "
        "is reported as the primary result because it follows the upstream reference and counts "
        "every boarding.",
    )

    # 5. Discussion.
    document.add_heading("5. Discussion", level=1)
    add_paragraph(
        document,
        "The accuracy hypothesis is only partly supported. FP16 is the most accurate condition, "
        "and no quantized model improves on it. The expected gradual loss does not appear: Q8, Q6 "
        "and Q4 all land at 70%. That tie is plausible with 20 dependent turns, but it also means "
        "this experiment cannot rank those three formats. A larger held-out set is needed before "
        "treating them as equivalent.",
    )
    add_paragraph(
        document,
        "Because the three variants tie on measured accuracy, nominal file size is the clearest "
        "secondary comparison. Q4 is 1.93 GB, compared with 3.29 GB for Q8 and 2.54 GB for Q6. It "
        "therefore provides the same measured accuracy as the larger tied formats, at the cost of "
        "a 20-point drop from FP16. This is a statement about this dataset and this run, not a "
        "general claim that Q4 is the best format. Nominal file size is not measured runtime VRAM.",
    )
    add_paragraph(
        document,
        "The follow-up drop is consistent with error propagation in some cases, but the experiment "
        "does not support attributing every turn-2 miss to it. The conditional table shows that "
        "FP16's two follow-up misses came after correct first answers, and Q4 recovered one "
        "follow-up after a wrong first answer. Q6 is the clearest case of a model that was perfect "
        "on first turns and then missed six follow-ups. An oracle-history experiment would help "
        "separate those effects, but it was not part of this protocol.",
    )
    add_paragraph(
        document,
        "Q2's behavior is a finding about the runtime and model combination, not just about math. "
        "The repeat-limit guard fired because the model looped on punctuation and digits. The "
        "result should be reported as unusable output. It should not be presented as a fair test of "
        "Q2's underlying mathematical reasoning.",
    )
    add_paragraph(
        document,
        "The evidence supports a narrow conclusion: for Qwen2.5 3B Instruct on this math subset, "
        "FP16 is the accuracy reference, Q8/Q6/Q4 lose about 20 points, and Q4 is the smallest of "
        "the tied variants. The observed ordering is non-increasing with ties, not strictly "
        "decreasing. It does not establish that quantization never helps, that a particular "
        "math topic is inherently sensitive, or that the same ordering holds for other models, "
        "benchmarks or hardware. Speed and memory are separate team experiments and are not "
        "measured here.",
    )

    # 6. Limitations.
    document.add_heading("6. Limitations", level=1)
    limitations = [
        ("Small sample. ", "Ten conversations and 20 dependent turns per model. One turn is 5 percentage points, and a single turn can change the ranking."),
        ("Single pass. ", "One generation per turn. Temperature zero and a fixed seed reduce variation but do not guarantee identical output across backends or versions."),
        ("One model family and size. ", "Results do not generalize to other Qwen sizes or other architectures. Quantization labels are nominal and formats differ beyond bit width."),
        ("Custom rubric. ", "Binary per-turn correctness, not the official MT-Bench judge score. The 100 decisions are a provisional AI-assisted first pass; a second independent reviewer and author review are still pending."),
        ("Possible benchmark exposure. ", "MT-Bench questions may appear in training data. The experiment measures behavior, not novel generalization."),
        ("Hardware edge case. ", "FP16 at 8192 context used about 7.24 GiB of the 8 GiB card. All layers were forced to the GPU and the desktop was trimmed before the run. Results are for this machine."),
        ("Context budget. ", "An 8192-token window cannot hold two maximum-length 4096-token answers plus prompts. No such turn occurred: every non-Q2 response stopped normally and stayed well inside the window."),
        ("Runtime behavior. ", "Ollama's repeat-limit guard turns degenerate loops into aborts. A different runtime might return unusable text instead of an error."),
        ("Ambiguous item. ", "Question 115 turn 2 has a defensible alternative reading. The frozen key and the sensitivity analysis are reported explicitly."),
    ]
    for lead, body in limitations:
        add_lead_paragraph(document, lead, body)

    # 7. Conclusions.
    document.add_heading("7. Conclusions and Future Work", level=1)
    add_paragraph(
        document,
        "For Qwen2.5 3B Instruct on this math workload, FP16 is the accuracy reference at 90%. "
        "Q8, Q6 and Q4 each reach 70%, and Q4 has the smallest file of those three. Q2 provides no "
        "usable math accuracy in this setup. Follow-up turns are consistently weaker than first "
        "turns, and no quantized model recovers a turn that FP16 missed. The larger output budget "
        "removes the old 111.2 truncation: FP16 answers 5π, while Q8/Q6/Q4 complete the turn but "
        "answer 5π/2.",
    )
    add_paragraph(
        document,
        "The next step is a larger held-out math set, such as GSM8K, to separate Q8, Q6 and Q4. "
        "Multiple seeds and repeated passes would show how stable the 70% tie is. Additional "
        "formats such as Q5 and Q3 would fill in the precision range. An oracle-history run would "
        "separate follow-up reasoning from error propagation, a second blind grader would "
        "strengthen the rubric, and author review of the provisional scores is required. The "
        "team's speed and memory experiments are needed before making a full efficiency "
        "recommendation.",
    )

    # Data and code availability.
    document.add_heading("Data and Code Availability", level=1)
    add_paragraph(
        document,
        "The repository contains the frozen question file and answer key, the append-only raw "
        "response log, the blind grading sheet, the provisional score table, the summary tables, "
        "the run statistics, the figures and the reproduction commands. The analysis can be "
        "regenerated without running a model. Model weights are not committed. The provisional "
        "grading review table is results/grading_review.csv.",
    )

    # 8. Additional duties.
    document.add_heading("8. Person 1 Role and Additional Responsibilities", level=1)
    add_paragraph(
        document,
        "The four-person project divides the work by experiment. Person 1 owns the mathematical "
        "accuracy experiment and also contributes the introduction, purpose and background "
        "research for the team's final narrative. The role is broader than running the benchmark: "
        "it includes the dataset and answer key, the evaluation code, the raw results, the figures, "
        "the discussion and limitations, and the individual contribution record.",
    )
    add_table(
        document,
        "Table 9. Person 1 responsibilities.",
        ["Area", "Responsibility"],
        [
            ["Independent experiment", "Math accuracy across all five variants."],
            ["Additional ownership", "Introduction, purpose and background research."],
            ["Experiment work", "Code, evaluation, raw results, graphs, discussion, limitations and contribution record."],
            ["Presentation", "Three-minute math section: purpose, model comparison, MT-Bench and scoring, accuracy plot, one illustrative error and one limitation."],
            ["Team integration", "Help merge results, write the joint conclusion, record the all-member video and verify repository/video access."],
        ],
        [1.6, 4.9],
        font_size=9,
        align=["left", "left"],
    )
    add_paragraph(
        document,
        "The coding, speed and memory experiments are separate responsibilities. This report does "
        "not evaluate them and makes no claims about them. The implementation and analysis code "
        "were developed with AI assistance; the 100 scores are a provisional AI-assisted first pass "
        "applied against the frozen key and still require author review. The review table is "
        "results/grading_review.csv.",
    )

    # 9. References.
    document.add_page_break()
    document.add_heading("9. References", level=1)
    references = [
        "Qwen Team. Qwen2.5: A Party of Foundation Models. 2024. arXiv:2412.15115. https://arxiv.org/abs/2412.15115",
        "L. Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023. arXiv:2306.05685. https://arxiv.org/abs/2306.05685",
        "Qwen. Qwen2.5-3B-Instruct model card. Hugging Face. Accessed 2026-12-11. https://huggingface.co/Qwen/Qwen2.5-3B-Instruct",
        "Qwen. Qwen Research License Agreement. 2024-09-19. Accessed 2026-12-11. https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE",
        "Ollama. qwen2.5 model tags. Accessed 2026-12-11. https://ollama.com/library/qwen2.5/tags",
        "Ollama. Chat API documentation. Accessed 2026-12-11. https://docs.ollama.com/api/chat",
        "LMSYS. FastChat: MT-Bench questions. Commit b494d0c6b4e7935f1764f8439e75da3e66beccc7. Accessed 2026-12-11. https://github.com/lm-sys/FastChat",
        "ggml-org. llama.cpp. Accessed 2026-12-11. https://github.com/ggml-org/llama.cpp",
    ]
    for index, text in enumerate(references, start=1):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.35)
        paragraph.paragraph_format.first_line_indent = Inches(-0.35)
        paragraph.paragraph_format.space_after = Pt(4)
        run = paragraph.add_run(f"[{index}] {text}")
        run.font.name = BODY_FONT
        run.font.size = Pt(9.5)

    # Appendix A.
    document.add_page_break()
    document.add_heading("Appendix A. Complete Question List", level=1)
    add_paragraph(
        document,
        "The twenty turns below are the complete math subset used in the experiment. The expected "
        "answers come from the frozen key in data/math_questions.json. The key was grading "
        "material and was never sent to a model.",
    )
    question_rows = []
    for question in questions:
        for turn in question["turns"]:
            question_rows.append([
                f"{question['question_id']}.{turn['turn']}",
                clean(turn["question"]),
                turn["answer"],
            ])
    add_table(
        document,
        "Table A1. MT-Bench math subset, IDs 111–120.",
        ["Turn", "Question", "Expected answer"],
        question_rows,
        [0.55, 4.5, 1.35],
        font_size=8.2,
        align=["center", "left", "left"],
    )

    # Appendix B.
    document.add_page_break()
    document.add_heading("Appendix B. Question-Level Correctness Matrix", level=1)
    add_paragraph(
        document,
        "Each cell is the score for one turn. 1 means a correct final answer, 0 means an incorrect "
        "or unusable final answer, and — means no record. This run has a complete 100-record matrix, "
        "so there are no missing cells.",
    )
    matrix_rows = []
    for question in questions:
        for turn in question["turns"]:
            qid, number = question["question_id"], turn["turn"]
            values = [str(score_map[(name, qid, number)]) for name in MODEL_ORDER]
            count = sum(score_map[(name, qid, number)] for name in MODEL_ORDER)
            matrix_rows.append([f"{qid}.{number}", *values, f"{count}/5"])
    matrix_rows.append(["Total", *[str(sum(score_map[(name, q["question_id"], t["turn"])] for q in questions for t in q["turns"])) for name in MODEL_ORDER], "—"])
    add_table(
        document,
        "Table B1. Scores for all 20 turns.",
        ["Turn", "FP16", "Q8", "Q6", "Q4", "Q2", "Correct"],
        matrix_rows,
        [0.85, 0.7, 0.7, 0.7, 0.7, 0.7, 0.9],
        font_size=8.4,
        align=["center", "center", "center", "center", "center", "center", "center"],
    )

    # Appendix C.
    document.add_page_break()
    document.add_heading("Appendix C. Environment and Reproduction", level=1)
    host = environment["host"]
    ollama = environment["ollama"]
    add_table(
        document,
        "Table C1. Runtime and environment.",
        ["Item", "Value"],
        [
            ["OS", f"{host['os']} ({host['release']})"],
            ["CPU", f"{host['cpu']} ({host['logical_cpus']} logical CPUs)"],
            ["RAM", f"{host['memory_total_bytes'] / 2**30:.1f} GiB"],
            ["GPU", environment["gpu"]["stdout"].split(",")[0]],
            ["Driver", environment["gpu"]["stdout"].split(",")[-1].strip()],
            ["Ollama", f"{ollama['api_version']} ({ollama['cli']['stdout']})"],
            ["CUDA", "13.5.1 (ollama-cuda)"],
            ["Python", environment["python"]["version"]],
            ["Run ID", environment["run_id"]],
            [
                "Sampling",
                "temperature {temperature}, seed {seed}, num_ctx {num_ctx}, "
                "num_predict {num_predict}, num_gpu {num_gpu}".format(
                    **environment["config"]["values"]["options"]
                ),
            ],
        ],
        [1.1, 5.4],
        font_size=8.8,
        align=["left", "left"],
    )
    digest_rows = [[entry["tag"], entry["digest"][:16]] for entry in environment["models"]]
    add_table(
        document,
        "Table C2. Model digests (first 16 characters; full values in results/environment.json).",
        ["Model tag", "Digest prefix"],
        digest_rows,
        [3.2, 2.5],
        font_size=8.8,
        align=["left", "left"],
    )
    source_files = [RESULTS / "scores.csv", RESULTS / "summary.csv", DATA_PATH, RESULTS / "environment.json"]
    hash_rows = [[str(path.relative_to(ROOT)), sha256(path)[:16]] for path in source_files]
    add_table(
        document,
        "Table C3. Source hashes (first 16 characters).",
        ["File", "SHA-256 prefix"],
        hash_rows,
        [4.0, 2.0],
        font_size=8.8,
        align=["left", "left"],
    )
    add_paragraph(document, "Reproduction commands:", space_after=3)
    commands = [
        "cd math",
        "uv sync",
        "uv run pytest -q",
        "uv run python grade.py join",
        f"uv run python analyze.py --run-id {environment['run_id']}",
        "uv run python presentation/build_report.py",
    ]
    for command in commands:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.3)
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(command)
        run.font.name = "Courier New"
        run.font.size = Pt(9)
    add_paragraph(
        document,
        "The analysis commands read saved scores and environment metadata. They do not run a model.",
    )

    # Appendix D.
    document.add_heading("Appendix D. Seven-Slide Presentation Outline", level=1)
    add_paragraph(
        document,
        "The portable deck in presentation/math_accuracy_section.pptx follows the outline below. "
        "The first slide is a title slide, the second is the introduction, and the remaining five "
        "slides carry the math experiment. This appendix is a discussion aid for the team deck.",
    )
    add_table(
        document,
        "Table D1. Slide plan and possible discussion points.",
        ["Slide", "Content", "Visual or note"],
        [
            ["1. Title", "Math Accuracy Across Quantization Levels; model and sample size.", "Title slide."],
            ["2. Introduction", "Purpose, background, research question, hypothesis, course connections.", "No chart; keep text short."],
            ["3. Model and setup", "Five tags, sizes, dataset, controls, protocol.", "Table of conditions and controls."],
            ["4. Overall results", "FP16 90%, Q8/Q6/Q4 70%, Q2 unusable; turn 1 vs turn 2.", "Accuracy and turn charts."],
            ["5. Question-level results", "Heatmap, hardest turns, FP16-only comparisons.", "Heatmap plus short table."],
            ["6. Error examples", "Question 117 counting; 111 and 115 failures; Q2 unusable output.", "One worked example; optional table."],
            ["7. Results and limitations", "Takeaway, limitations, handoff to Person 2.", "Short bullets and handoff line."],
        ],
        [1.25, 3.25, 2.0],
        font_size=8.8,
        align=["left", "left", "left"],
    )
    add_paragraph(
        document,
        "Possible slide-discussion questions: whether the heatmap is readable at projector size; "
        "whether to show the paired table or only the accuracy and turn charts; whether question "
        "117 or 115 is the better worked example; and whether the appendix should be a backup "
        "slide or left in the repository.",
    )

    document.core_properties.title = "Mathematical Accuracy of Quantized Qwen2.5 3B Instruct on MT-Bench"
    document.core_properties.author = "Andrew Whiteside"
    document.core_properties.subject = "Person 1 math accuracy experiment"
    document.core_properties.comments = "Generated from committed results by presentation/build_report.py"
    return document


def convert_outputs() -> None:
    document = build_document()
    document.save(OUT_DOCX)
    for target in ("odt", "pdf"):
        subprocess.run(
            ["soffice", "--headless", "--convert-to", target, "--outdir", str(HERE), str(OUT_DOCX)],
            check=True,
            capture_output=True,
            text=True,
        )


def write_manifest() -> None:
    sources = {
        str(path.relative_to(ROOT)): sha256(path)
        for path in (
            RESULTS / "summary.csv",
            RESULTS / "paired_fp16.csv",
            RESULTS / "error_categories.csv",
            RESULTS / "run_stats.csv",
            RESULTS / "question_level.csv",
            RESULTS / "turn2_conditional.csv",
            RESULTS / "scores.csv",
            RESULTS / "environment.json",
            DATA_PATH,
        )
    }
    manifest = {
        "title": "Mathematical Accuracy of Quantized Qwen2.5 3B Instruct on MT-Bench",
        "source_run": load_environment()["run_id"],
        "source_files": sources,
        "outputs": {
            "docx": str(OUT_DOCX.relative_to(ROOT)),
            "odt": str(OUT_ODT.relative_to(ROOT)),
            "pdf": str(OUT_PDF.relative_to(ROOT)),
        },
        "notes": "Rebuild with: uv run python presentation/build_report.py",
    }
    (HERE / "report_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    convert_outputs()
    write_manifest()
    for path in (OUT_DOCX, OUT_ODT, OUT_PDF):
        print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
