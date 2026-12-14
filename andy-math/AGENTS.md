# AGENTS.md — Math accuracy experiment and Slidedeck

> Runbook for coding agents working in `~/Code/vanderbilt/GenAI/final`.
> `DESIGN.md` is the full four-person project protocol; this repository
> implements the math accuracy experiment and a standalone Slidev presentation.
> Workstation quirks (pkexec, Hyprland, shells) are covered in `~/AGENTS.md`.

## 1. Scope

The five conditions are the same instruction-tuned model — Qwen2.5 3B Instruct
— at different weight precisions, served by local Ollama:

| Condition | Ollama tag |
|---|---|
| FP16 (baseline) | `qwen2.5:3b-instruct-fp16` |
| Q8 | `qwen2.5:3b-instruct-q8_0` |
| Q6 | `qwen2.5:3b-instruct-q6_K` |
| Q4 | `qwen2.5:3b-instruct-q4_K_M` |
| Q2 | `qwen2.5:3b-instruct-q2_K` |

This repository contains the math experiment and the root-level Slidev
presentation. The course project's coding, speed and memory experiments are not
part of this repo; do not add them here. The presentation currently implements
the group overview and Person 1's math section; Persons 2–4 must add their own
slides without invented results. `math/presentation/` remains the portable
Person 1 PPTX/report handoff; `presentation/` is the group-facing Slidev deck.

**Status:** final run `math-20261212` is complete, analyzed and written up
(60/100 turns correct: FP16 18/20, Q8 14/20, Q6 14/20, Q4 14/20, Q2 0/20).
Grading is a provisional AI-assisted first pass pending author review. The
Slidev deck, 3-minute presentation section and paper-style report are
regenerated; the group Zoom recording remains.

## 2. Layout

```text
GenAI/final/
├── DESIGN.md                 # team protocol + completed math status
├── README.md                 # project overview and setup
├── AGENTS.md                 # this file
├── .gitignore
├── chatgpt/                  # curated discussion bundle for ChatGPT
├── presentation/             # Slidev group presentation + exports
└── math/
    ├── README.md
    ├── RESULTS.md            # results, discussion, limitations, reproduction
    ├── PRESENTATION.md       # 3-minute script, slide content, Q&A backup
    ├── presentation/         # portable PPTX section, report, assets
    ├── pyproject.toml        # deps; uv-managed
    ├── uv.lock
    ├── .python-version       # 3.13
    ├── config.json           # run settings (single source of truth)
    ├── data/
    │   └── math_questions.json  # 10 conversations + 20 solved turns
    ├── run_benchmark.py      # conversation runner, resume, environment capture
    ├── grade.py              # blinded sheet export + score join
    ├── analyze.py            # summary, paired counts, token stats, figures
    ├── validate_run.py       # saved-run integrity, context and GPU checks
    ├── tests/
    ├── results/              # raw JSONL, scores, summaries, environment, review
    └── figures/
```

Protocol, metrics and deliverable requirements come from `DESIGN.md`. If
implementation reality forces a protocol change, update `DESIGN.md` and this
file together — never silently change defaults.

## 3. Environment

| Thing | Value |
|---|---|
| Python | 3.13, pinned in `math/.python-version` (uv-managed 3.13.18) |
| Env | `math/.venv` — created by `uv sync`, never committed |
| Deps | `math/pyproject.toml` + `uv.lock` |
| Ollama API | `http://localhost:11434` (system service) |

Commands, from `math/`:

```bash
uv sync
uv run pytest -q
uv run python run_benchmark.py --help
uv run python presentation/build_report.py
```

The `vanderbilt` repo root has its own `.venv` and `pyproject.toml` for the
other courses. Install and run this project's dependencies only in
`math/.venv`.

## 4. Ollama on this machine

- System unit `ollama.service` (enabled), `ExecStart=/usr/bin/ollama serve`,
  models under `/var/lib/ollama` as the `ollama` user, from the Arch
  `extra/ollama` package.
- Installed 2026-12-11: `ollama` 0.40.21, `ollama-cuda` 0.40.21 and `cuda`
  13.5.1. The base `ollama` package is CPU-only; `ollama-cuda` provides the
  CUDA runner. After installing or updating it, restart the service and verify
  GPU placement.
- GPU: NVIDIA RTX 5060, **8 GB VRAM**. `config.json` sets `num_gpu: 99`, which
  pins every layer of every variant to the GPU. Verified at 8192 context on all
  five tags with `/api/ps` reporting 100% GPU; FP16 used ~7.24 GiB, leaving
  about 0.5 GiB free with the desktop running. The final run uses 8192 context
  and a 4096-token output limit.
- FP16 is marginal: at 8192 context it used ~7.24 of 8.15 GB, leaving about
  0.5 GB with the desktop running. Before a full run:
  1. Close Zen and Signal (the two largest app consumers).
  2. Optional extra headroom: `pkill -x hyprpaper` (restart later with
     `hyprpaper &`) frees ~216 MB.
  3. Check `nvidia-smi --query-gpu=memory.free --format=csv` and aim for at
     least ~6.9 GB free before loading FP16.
  4. Confirm `ollama ps` still reports `100% GPU`; if it shows a CPU/GPU split,
     abort and free memory rather than editing `num_gpu`.
- `ollama pull` talks to the running service, so it needs no root. Installing
  packages needs `pkexec` (this harness has no sudo TTY):

```bash
pkexec pacman -S --needed ollama-cuda
pkexec systemctl restart ollama
```

Useful checks:

```bash
systemctl status ollama --no-pager
curl -s http://localhost:11434/api/tags
ollama list
ollama show <tag>
ollama ps
```

Run **one request and one loaded model at a time**. Unload a variant between
conditions with `ollama stop <tag>` (the 600 s timeout and memory numbers
depend on a cold, single-model server).

## 5. Data and answer-key rules

- `data/math_questions.json` is the frozen corpus **and** answer key: the ten
  MT-Bench math conversations (IDs 111–120), two turns each, with a solved
  answer, accepted equivalent forms and grading notes per turn.
- The source block at the top records the FastChat repository, pinned commit
  `b494d0c6b4e7935f1764f8439e75da3e66beccc7` (2023-06-16), upstream URL,
  SHA-256, byte count and retrieval date. Do not re-fetch or replace questions;
  there is no runtime download step.
- Never edit or reorder the `question` fields. If an answer must be corrected,
  update `answer`, `accepted_forms` and `notes`, and record why in the commit
  message. Corrections after a benchmark run require regrading the affected
  turns.
- Only the `question` fields may be sent to a model. `answer`, `accepted_forms`
  and `notes` are **grading material** and must never appear in a prompt.
- The notes for 115 turn 2 (all 50 boardings pay $2 → $100; the 25-rider
  interpretation gives $50) and 120 turn 2 (real root x = 2; complex roots also
  recorded) are deliberate adjudications. Do not silently change them.

## 6. Results and grading rules

- Raw responses are **append-only** in `results/raw_responses.jsonl`; never
  edit or delete records. Key: `(run_id, model_digest, question_id, turn)`.
- `results/failures.jsonl` is also append-only: one record per failed turn with
  the error and attempt count. Missing turns are retried on the next run with
  the same `--run-id`; successful turns are never re-requested.
- `results/environment.json` is a dictionary keyed by `run_id`. It records the
  config and data hashes, Python/requests, OS/CPU/RAM, the GPU query, Ollama
  API/CLI versions and the selected models' digests, sizes, details and
  templates.
- A run is resumed by rerunning with the same `--run-id` (or by letting the
  default timestamped id stand for a new run). Reruns refuse to mix different
  options, system messages or model digests under one run id.
- `run_benchmark.py` unloads each variant before and after its questions, so
  only one model is resident at a time. Use `--model <tag> --limit N` for a
  debug run.
- Store per response: model tag and digest, timestamp, prompt, answer,
  reconstructible prior-turn link, options, done reason, token counts, API
  durations, status. Keep the raw API payload.
- If `ollama ps` reports less than `100% GPU`, a desktop app took VRAM. Do not
  lower `num_gpu`; free memory and rerun the affected model.
- `config.json` is the single source of truth for models, system message and
  sampling options. Pass them explicitly on every request; do not rely on
  server defaults.
- Record OS, CPU, RAM, GPU/VRAM, backend/offload, Python, Ollama versions and
  model digests in `results/environment.json` before a full run.
- Grading is **blind and binary per turn** against `data/math_questions.json`.
  Join by `(question_id, turn)`, never by row order. The script may prepare and
  join tables; a human decides ambiguous cases. No LLM as sole judge.
- Infrastructure failures (HTTP errors, missing model) are not mathematical
  errors: retry under the same settings, keep the failure log, and report
  missing responses explicitly. Empty/truncated answers with no valid final
  answer score 0.
- Ollama aborts runaway token loops with HTTP 500 "token repeat limit reached".
  The runner records these as `status: "aborted"`, `done_reason:
  "repeat_limit"`, empty answer; grading scores them 0 and denominators stay
  complete. They are not retried and are not infrastructure failures.
- Q2's 20 aborts in `math-20261212` are expected model degeneration, not a
  harness bug. The final run records every turn as `status: "aborted"` with
  `done_reason: "repeat_limit"` and no answer. Earlier preliminary 1024-token
  artifacts are recoverable from git tag `preliminary-1024`.
- Grading workflow: `grade.py export --run-id <id>` writes a shuffled
  `results/grading_sheet.json` plus `results/grading_map.json`; fill in
  `correct` (0/1), `error_category` and `grader_notes`; then
  `grade.py join` writes `results/scores.csv`. The export refuses to overwrite
  an existing sheet without `--force`. The sheet includes the answer key, so
  grade blind to model tags.
- Current scores (`results/scores.csv`, run `math-20261212`): FP16 18/20,
  Q8 14/20, Q6 14/20, Q4 14/20, Q2 0/20. The scores are a **provisional
  AI-assisted first pass**; every row is marked PROVISIONAL and
  `results/grading_review.csv` is the author-review table. The 115 turn 2 answer
  uses the upstream $100 reading (50 boardings); $50 answers are scored 0 and
  noted as ambiguous.
- Score CSV fields: `run_id,model_digest,question_id,turn,correct,reference_version,error_category,grader_notes`.
  Summary fields: `model,attempted,missing,correct,accuracy_pct,turn1_pct,turn2_pct,both_turns_pct,delta_fp16_pp`.
  Run-stat fields are in `results/run_stats.csv`; question-level and conditional
  tables are `question_level.csv` and `turn2_conditional.csv`.

## 7. Gotchas

- `qwen2.5:3b` is **not** `qwen2.5:3b-instruct`; always use the full tags above.
- A re-pull can change a model digest. Record digests per run; never attribute
  results across digests.
- Temperature 0 + seed 42 reduce variation but do not guarantee identical
  output across backends or versions. Disclose any version changes.
- Decimal GB sizes from the Ollama library are nominal; check actual disk use
  before assuming space.
- Do not commit `.venv/`, model blobs, caches or secrets. Raw JSONL, CSVs and
  figures are small and belong in git.
- Arch: never do a partial upgrade, use `pacman -Syu` / `paru -Syu`.
- `sudo` has no TTY in the agent harness (see `~/AGENTS.md`); use `pkexec`.

## 8. Roadmap

- [x] Scaffold repo layout, environment, config, CLI stubs.
- [x] Dataset and answer key: `data/math_questions.json` with 10 conversations,
      20 solved turns, accepted forms and notes; source pinned in the file.
- [x] Models: all five pulled and smoke-tested 2026-12-11 at 100% GPU.
- [x] Phase 3 — `run_benchmark.py`: conversation history, append-only JSONL,
      run IDs, resume/dedupe, retries, model unload and environment capture;
      smoke-tested on Q4 (two turns, then a no-op resume).
- [x] Phase 5 — Final run: `math-20261212`, 5 models × 10 conversations × 2
      turns = 100 records (80 normal, 20 Q2 repeat-limit aborts).
- [x] Phase 6 — `grade.py` + blinded sheet: all 100 responses graded
      provisionally; `results/scores.csv` has 60 correct
      (FP16 18, Q8 14, Q6 14, Q4 14, Q2 0).
- [x] Phase 7 — `analyze.py`: `summary.csv`, `paired_fp16.csv`,
      `error_categories.csv`, `run_stats.csv`, `question_level.csv`,
      `turn2_conditional.csv` and five figures; reproducible from saved results.
- [x] Phase 8 — Write-up: `math/RESULTS.md` (results, discussion,
      limitations, conclusions, reproduction, contribution record); project
      READMEs updated.
- [x] Phase 9a — Presentation section: `math/PRESENTATION.md`
      (3-minute script, seven main slide contents, Q&A backup, rehearsal checklist)
      plus `math/presentation/math_accuracy_section.pptx`, a paper-style
      report (`Math_Accuracy_Report.docx/.odt/.pdf`) and reproducible
      PNG/SVG assets. Question-level analysis is integrated into the five math
      slides. This is a handoff packet, not the final team deck.
- [ ] Phase 9b — Author review of the provisional grading table.
- [ ] Phase 9c — Record the 10–15-minute all-member Zoom video and add the link
      to the README.
- [x] Phase 10 — Root-level Slidev presentation in `presentation/`: academic
      light theme, 10 main slides, speaker notes, regenerated
      figures/diagrams, static build, PDF and PPTX exports. Person 1 section is
      complete; Persons 2–4 remain placeholders.
- [ ] Phase 10b — Add Person 2/3/4 sections and replace the `[Person 2/3/4]`
      name placeholders.

## 9. Rules for agents

- The question set and answer key are frozen. Ask before editing them,
  deleting results, re-running over existing results, or changing the
  protocol, metrics, rubric or `config.json`.
- Ask before launching a full 100-response run or any multi-GB download.
- Never put answers, accepted forms or grader notes into a prompt.
- No training or fine-tuning; this is inference-only evaluation.
- Keep scripts runnable from `math/` with relative defaults, and
  make analysis reproducible without re-running models.
- Update the roadmap checkboxes and the change log below as phases land.

## 10. Change log

> Entries dated 2026-12-11 describe the preliminary 1024-token run, which is
> superseded by final run `math-20261212`. The old artifacts are recoverable
> from tag `preliminary-1024`; they are not active results.

- 2026-12-12: Condensed the **Slidev presentation** to 10 main slides.
  Deleted appendices B–G and promoted the question-level correctness heatmap to
  a main results slide (8th, after the follow-up analysis). Reworked “The Math
  Test” with a labeled two-turn flow, geometry and inequality example diagrams,
  and a grading row consistent with the run-settings and test-machine blocks.
  Removed the boxed grading callout, enlarged the top section, and added
  example thumbnails. Enlarged and centred the background diagram, centred the
  Math Test problem count, and removed the remaining figure captions and the
  conclusion limitations/status subtext. Simplified the results slides to one
  chart plus a few short stats, replaced question-turn codes with `Q111 · T1`
  labels and plain-language takeaways, and made the conclusion a model list
  that circles Q4 as the best trade-off. Final pass simplified the titles to
  “Quantizing LLMs”, “Five Quantization Formats”, “Question-Level Results” and
  “Question 111: Geometry”; centred the Qwen strip; replaced slide 7's stats
  with a short explanation; made slide 8 chart-only; and moved slide 9's graph
  right with the text on the left. Speaker notes are 534 words (~3:41).
  PDF/PPTX now contain 10 slides; QA renders 10. Persons 2–4 names and sections
  remain placeholders.
- 2026-12-12: Added root-level **Slidev presentation** in `presentation/`.
  Academic light theme (1600×900, IBM Plex Sans/Mono, exact model palette),
  9 main slides and 7 appendix slides covering the group overview and Person
  1's final math run. Added regenerated SVG/PNG research figures from
  `math/results`, custom SVG diagrams (quantization, workflow, circumcircle,
  number line, bus flow), reusable layouts/components, speaker notes (~470
  words, ~3:15), `verify-results.mjs`, `count-notes.mjs`, Playwright QA,
  static build, PDF and PPTX exports. `pnpm verify`, `pnpm notes` and
  `pnpm qa` pass; PDF/PPTX contain 16 slides each. Grading remains provisional;
  Persons 2–4 names and sections remain placeholders.
- 2026-12-12: Replaced the preliminary 1024-token experiment with final run
  `math-20261212` (8192 context, 4096 output, same five tags, 100 records).
  Checkpoint commit `fe0bd3a` and tag `preliminary-1024` preserve the old
  artifacts; the active tree contains only the final run. FP16 18/20 (90%),
  Q8/Q6/Q4 14/20 each (70%), Q2 0/20 (all 20 turns aborted). Overall 60/100.
  The larger budget removes the old 111.2 truncation: FP16 answers 5π, while
  Q8/Q6/Q4 complete the turn but answer 5π/2. No non-Q2 output or context limit
  was hit. Added `/api/ps` runtime capture, `run_stats.csv`,
  `question_level.csv`, `turn2_conditional.csv`, a fifth figure and
  `validate_run.py`. Grading is a provisional AI-assisted first pass; all rows
  are marked PROVISIONAL and `results/grading_review.csv` is the author-review
  table. 51 tests pass; the 21-page report, PPTX, figures, docs and ChatGPT
  bundle are regenerated.
- 2026-12-11: Added the paper-style report in `math/presentation/`:
  `Math_Accuracy_Report.docx`, `.odt` and `.pdf`, generated by
  `build_report.py` from the committed results. It includes an abstract,
  methods, results, discussion, limitations, Person 1 additional duties,
  references and appendices with the full 20-question list, correctness matrix,
  environment/reproduction record and slide outline. 46 tests pass.
- 2026-12-11: Condensed the portable presentation handoff to seven slides:
  one title, one introduction, and five math slides. The math slides now
  integrate the heatmap, difficult-question table, selected model comparison
  and response examples without changing the research data or conclusions.
- 2026-12-11: Reconciled `DESIGN.md` with the completed math run: confirmed
  controls and implementation layout, checked the math validation/submission
  checklist, filled the results and discussion sections, recorded the
  contribution/reproduction details, and documented the Qwen Research License.
  Corrected the top-level README's grading command, added the final submission
  checklist, and reorganized `RESULTS.md` into the instructor's six explicit
  sections with technical background and course connections. `PRESENTATION.md`
  remains the speaker-notes source; the generated PPTX is only a portable
  handoff and is not the final team deck.
- 2026-12-11: Drafted `math/PRESENTATION.md`: 3-minute timing,
  seven slide drafts, a ~400-word spoken script, 2-minute cut, Q&A backup and
  rehearsal checklist. The all-member Zoom recording remains.
- 2026-12-11: Drafted `math/RESULTS.md`: headline table, four
  figures, findings, error analysis, discussion, 115-turn-2 sensitivity,
  limitations, conclusions, reproduction commands and the contribution record.
  Project READMEs link to it; presentation notes remain.
- 2026-12-11: Analysis complete. `analyze.py` reads only saved results and
  writes `results/summary.csv`, `results/paired_fp16.csv`,
  `results/error_categories.csv` and four figures (`accuracy_by_model.png`,
  `turn_accuracy.png`, `correctness_heatmap.png`, `paired_fp16.png`). Paired
  result: Q8/Q6/Q4 each keep 14 of FP16's 17 correct turns, lose 3 and gain 0;
  Q2 only-FP16 17, neither 3. 42 tests pass.
- 2026-12-11: Grading complete. `grade.py` exports a shuffled 100-row blind
  sheet (`results/grading_sheet.json`) plus a mapping, validates the filled
  sheet and writes `results/scores.csv` (100 rows). Overall 59/100 correct:
  FP16 17/20, Q8 14/20, Q6 14/20, Q4 14/20, Q2 0/20. All 17 Q2 aborts and the
  three degenerate Q2 outputs score 0. 32 tests pass.
- 2026-12-11: Full run `math-20261211` completed: 100 records across the five
  models. Q8/Q6/Q4/FP16 are all 20/20 normal. Q2 hit Ollama's hardcoded
  token-repeat guard (HTTP 500) on 17 turns; the runner now records such aborts
  as `status: aborted` with an empty answer instead of treating them as
  infrastructure failures, and Q2 was rerun under the same run id to complete
  its denominators. The 3 completed Q2 turns are 1,024-token token salad.
  Environment capture now merges model metadata across subset runs. 24 tests
  pass.
- 2026-12-11: Implemented `run_benchmark.py`. It builds each conversation from
  question fields only, logs successful turns to `raw_responses.jsonl`, logs
  failed turns to `failures.jsonl`, retries infrastructure errors, unloads the
  model between variants, captures `environment.json` per run and resumes by
  `run_id` without duplicating records. 22 tests pass. Real smoke test on
  Q4 (question 111, two turns) completed 2/2 at 100% GPU; rerunning the same
  run id made no requests and reported 2/2 present.
- 2026-12-11: Simplified to math-only. Consolidated the ten MT-Bench math
  conversations and 20 independently solved turns into the static
  `data/math_questions.json` (accepted forms and grading notes included).
  Removed `fetch_data.py`, its tests and the provenance files, and deleted the
  unused coding/speed/memory stubs: questions are now local and require no
  fetching. Added `tests/test_math_questions.py`.
- 2026-12-11: Verified the model stack: `ollama` 0.40.21 + `ollama-cuda`
  0.40.21 + `cuda` 13.5.1; all five tags pulled (~15 GB) and a non-benchmark
  smoke test passed on every variant. Auto-placement split FP16 6% to CPU at
  every context, so `config.json` now pins `num_gpu: 99` (all layers on GPU)
  and the run procedure closes Zen/Signal to keep VRAM headroom for FP16.
- 2026-12-11: Initial scaffold. Added project README, this runbook,
  `.gitignore`, self-contained uv environment for `math/`
  (Python 3.13, requests/pandas/matplotlib/pytest), `config.json` from the
  DESIGN template and CLI stubs. Ollama 0.40.21 was installed and enabled as a
  system service on this date (the workstation `~/AGENTS.md` note saying no
  local LLM is stale).
