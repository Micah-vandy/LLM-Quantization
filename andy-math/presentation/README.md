# DS 5690 research presentation (Slidev)

A standalone, academic-light Slidev deck for the DS 5690 final project. It
contains the group overview and Person 1's mathematical accuracy experiment,
with question-level evidence integrated into the results section.

The presentation is self-contained. It does not require Ollama, the math
virtual environment, or any absolute path to display or export the slides.
Generated figures are committed under `public/`.

## Current scope

- **10 main slides:** group overview, background, model selection,
  four-experiment overview, methodology, overall accuracy, multi-turn results,
  question-level correctness, question 111 error analysis, and conclusion.
- **No appendix slides:** the question-level heatmap is part of the results
  section; other evidence lives in the written report.
- **Person 1:** fully implemented.
- **Persons 2–4:** placeholders only. No other team results are invented.

## Stack

- Slidev `53.2.1`, official default theme
- Node `>=20` (verified with Node 26)
- pnpm `12.28.0`
- IBM Plex Sans / IBM Plex Mono via local `@fontsource` packages
- Playwright Chromium for exports
- Python 3.13 + matplotlib only for regenerating figures from `../math`

## Setup

```bash
cd presentation
pnpm install
```

If pnpm reports ignored build scripts for `playwright-chromium`:

```bash
pnpm approve-builds --all
pnpm install
```

## Develop

```bash
pnpm dev
```

Open <http://localhost:3030>. Presenter mode is available from the toolbar, by
pressing `p`, or at <http://localhost:3030/presenter>.

## Build and export

```bash
pnpm build          # static SPA in dist/
pnpm export:pdf     # exports/DS5690_Quantization_Research.pdf
pnpm export:pptx    # exports/DS5690_Quantization_Research.pptx
pnpm export:png     # exports/slides/*.png for visual QA
```

The static build uses a relative base (`--base ./`) so it can be served from a
subdirectory:

```bash
python3 -m http.server 8080 --directory dist
```

PowerPoint export renders each slide as an image, so text is not editable. The
speaker notes are included in the PPTX. PDF and PPTX both contain all 10 slides.

## Figures and data

The presentation never modifies the research experiment. It reads:

- `../math/results/summary.csv`
- `../math/results/paired_fp16.csv`
- `../math/results/turn2_conditional.csv`
- `../math/results/environment.json`
- `../math/results/scores.csv`
- `../math/results/raw_responses.jsonl`
- `../math/data/math_questions.json`

Commands:

```bash
pnpm figures    # regenerate public/figures from ../math/results
pnpm diagrams   # regenerate public/diagrams SVG diagrams
pnpm verify     # assert final results and scan for stale values
pnpm notes      # count main speaker-note words and estimate duration
```

`pnpm figures` uses the math project's existing uv environment:

```bash
uv run --project ../math python scripts/build_figures.py
```

It writes presentation-specific SVGs/PNGs with the academic palette and IBM
Plex typography, plus copies of the original research PNGs under
`public/figures/original/`. It does not overwrite `math/figures/` or
`math/presentation/assets/`.

`scripts/verify-results.mjs` fails if `math/results` no longer matches the
expected final run (`math-20261212`: 18/14/14/14/0), if GPU/context metadata is
inconsistent, if a required asset is missing, or if stale values such as `85%`,
`17/20`, or `1024` appear in the slide source.

## Visual QA

```bash
pnpm dev             # in one terminal
pnpm qa              # in another
```

`pnpm qa` renders all 10 slides at 1600×900, checks fonts and missing images,
records overflow candidates and console errors, and writes screenshots plus
`exports/qa/report.json`. Inspect the screenshots before exporting.

## Adding team sections

The title slide and first three content slides are the shared group
introduction. Person 1's section begins with the math test and runs through the
conclusion.

To add Person 2, 3, or 4:

1. Copy the block in `sections/_template.md`.
2. Insert it in `slides.md` **after the conclusion slide**.
3. Set `section` and `title` in the slide frontmatter.
4. Put new figures in `public/figures/` and reference them as `figures/...`.
5. Keep the same `layout: academic` pattern and sources.
6. Do not add placeholder results. If a result is not available, say so.
7. Rerun `pnpm verify` and `pnpm qa`.

The footer and page numbers update automatically through `layouts/academic.vue`.

## Theme

- 1600 × 900 canvas, 16:9
- Background `#FAFAF7`; figure background `#FFFFFF`
- Headings `#20354B`; body `#334155`; muted `#64748B`
- Accent `#5E7FA6`; borders `#DCE2E8`
- Positive `#6B9060`; negative `#BD606A`; warning `#D49A50`
- Model colors: FP16 `#5E7FA6`, Q8 `#809FBD`, Q6 `#87BFCD`,
  Q4 `#A2BB8B`, Q2 `#BD606A`
- IBM Plex Sans body, IBM Plex Mono for tags/values
- Fade transition, no click animations

## Important status

The 100 mathematical scores are a **provisional AI-assisted first pass** against
the frozen answer key. The deck says so on the methodology, results and
reproducibility slides. Author review is pending. If scores change, update
`math/results`, rerun `pnpm figures`, `pnpm verify`, `pnpm export:pdf`,
`pnpm export:pptx`, and revise the narrative.

Person 2/3/4 names remain `[Person 2]`, `[Person 3]`, `[Person 4]` because the
repository does not contain their names.
