# Math accuracy presentation assets

This folder is a **portable handoff section**, not the team's final slide deck.
It gives Person 4 a polished seven-slide section with question-level analysis
included in the five math slides, while keeping the charts reproducible from
the committed analysis outputs.

## Contents

| Path | Purpose |
|---|---|
| `math_accuracy_section.pptx` | Seven-slide Person 1 section with question-level analysis; editable text and layout |
| `assets/*.png` | PowerPoint-safe high-resolution chart/card images |
| `assets/*.svg` | Scalable versions for the shared deck or later editing |
| `build_deck.py` | Rebuilds all assets and the PPTX from saved CSVs |
| `manifest.json` | Source-file hashes and generated artifact map |
| `Math_Accuracy_Report.docx` | Research-paper-style report; primary Word file |
| `Math_Accuracy_Report.odt` | LibreOffice-native report |
| `Math_Accuracy_Report.pdf` | Read-only report preview |
| `build_report.py` | Rebuilds the DOCX, ODT and PDF from saved results |
| `report_manifest.json` | Report source hashes and output paths |

## Rebuild

From `math/`:

```bash
uv sync
uv run python presentation/build_deck.py    # portable seven-slide deck
uv run python presentation/build_report.py  # paper-style DOCX, ODT and PDF
```

The builder reads only:

- `results/summary.csv`
- `results/paired_fp16.csv`
- `results/error_categories.csv`
- `results/run_stats.csv`
- `results/question_level.csv`
- `results/turn2_conditional.csv`
- `results/scores.csv`
- `results/environment.json`

It does not run Ollama or change benchmark results. The deck is intentionally
separate from the team's final deck; copy individual slides or use the SVG/PNG
assets when the shared presentation is assembled.

The written report is a complete paper-style document with an abstract,
methods, results, discussion, limitations and appendices. It reads the same
saved CSVs plus `data/math_questions.json` and `results/raw_responses.jsonl`.

## Validation

LibreOffice can render a local preview without committing a PDF:

```bash
mkdir -p /tmp/math-deck-render
libreoffice --headless --convert-to pdf \
  --outdir /tmp/math-deck-render presentation/math_accuracy_section.pptx
```

The section covers the research question, conditions, method, headline results,
follow-up degradation, question-level heatmap, difficult questions, selected
model comparisons, incorrect-response examples, takeaway, limitations and
handoff to Person 2. The complete 20-question list remains in
`data/math_questions.json`; speaker notes remain in
[`../PRESENTATION.md`](../PRESENTATION.md).

The report is generated as DOCX and converted to ODT and PDF by
`build_report.py`. The PDF is 21 pages and includes the full question list,
question-level matrix, completion/token statistics, conditional turn-2 table,
environment record and slide outline.
