# Math accuracy experiment

Measures whether weight quantization changes Qwen2.5 3B Instruct's
mathematical correctness on the math subset of MT-Bench: 10 conversations
(IDs 111–120), two turns each, five models, 100 responses total.

The full protocol — controls, conversation handling, rubric and metrics — is in
[`../DESIGN.md`](../DESIGN.md) §4–§5. This directory only holds the
implementation. The results narrative is [`RESULTS.md`](RESULTS.md), the
3-minute talk section is [`PRESENTATION.md`](PRESENTATION.md), and the full
paper-style report is
[`presentation/Math_Accuracy_Report.pdf`](presentation/Math_Accuracy_Report.pdf).

**Status:** final run `math-20261212` is complete, analyzed and written up.
60/100 turns are correct: FP16 18/20, Q8 14/20, Q6 14/20, Q4 14/20, Q2 0/20.
Grading is a provisional AI-assisted first pass pending author review. The
presentation section and paper-style report are regenerated; the group
recording remains.

## Setup

```bash
uv sync
uv run pytest -q
```

Python 3.13 is pinned in `.python-version`; the environment lives in `.venv/`
and is never committed. `uv.lock` is committed so machines resolve the same
versions.

## Running

```bash
uv run python run_benchmark.py --help
uv run python run_benchmark.py --model qwen2.5:3b-instruct-q4_K_M --limit 1
uv run python run_benchmark.py   # full run: 5 models x 10 questions x 2 turns
uv run python presentation/build_deck.py   # portable PPTX handoff + assets
uv run python presentation/build_report.py # paper-style DOCX, ODT and PDF
```

Rerun with the same `--run-id` to resume: completed turns are skipped, failed
turns are retried and the model is unloaded between variants. Results go to
`results/raw_responses.jsonl` (successes), `results/failures.jsonl` (failed
turns) and `results/environment.json` (host/model metadata per run).

## Grading

```bash
uv run python grade.py export --run-id math-20261212
# fill correct / error_category / grader_notes in results/grading_sheet.json
uv run python grade.py join
```

`export` writes a shuffled, model-blind sheet plus `results/grading_map.json`;
`join` validates every row and writes `results/scores.csv`. The sheet includes
the frozen answer key, so grade from the question and key only.

## Analysis

```bash
uv run python analyze.py --run-id math-20261212
```

Reads only `results/scores.csv`, `results/raw_responses.jsonl`,
`results/environment.json` and the frozen questions; no model is re-run. Writes
`results/summary.csv`, `results/paired_fp16.csv`, `results/error_categories.csv`,
`results/run_stats.csv`, `results/question_level.csv`,
`results/turn2_conditional.csv` and five figures under `figures/`.

## Written report

The paper-style report is in `presentation/`:

- `Math_Accuracy_Report.docx` — primary Word document
- `Math_Accuracy_Report.odt` — LibreOffice-native version
- `Math_Accuracy_Report.pdf` — read-only preview

It includes the abstract, introduction, background, methods, results,
discussion, limitations, conclusions, Person 1 responsibilities, references
and four appendices: the full 20-question list, the question-level correctness
matrix, the environment/reproduction record and the seven-slide outline.

## Layout

| Path | What it is | Status |
|---|---|---|
| `RESULTS.md` | Results, discussion, limitations, reproduction | Drafted |
| `PRESENTATION.md` | 3-minute script, slide content, Q&A backup | Drafted |
| `presentation/` | Portable PPTX handoff, paper-style report and SVG/PNG assets | Built |
| `presentation/Math_Accuracy_Report.docx` | Research-paper-style report; Word format | Built |
| `presentation/Math_Accuracy_Report.odt` | LibreOffice-native report | Built |
| `presentation/Math_Accuracy_Report.pdf` | Read-only report preview | Built |
| `config.json` | Models, system message, sampling options, timeout | Ready |
| `data/math_questions.json` | 10 conversations, 20 turns, solved answers + accepted forms | Frozen |
| `run_benchmark.py` | Conversation runner, raw JSONL, resume/dedupe | Done (phase 3) |
| `results/raw_responses.jsonl` | Append-only raw responses | 100 records |
| `results/failures.jsonl` | Append-only failed turns | None in final run |
| `results/environment.json` | Per-run host, GPU and model metadata | Run `math-20261212` |
| `results/README.md` | Run notes, Q2 abort explanation | Current |
| `grade.py` | Blinded sheet export and score join | Done |
| `validate_run.py` | 100-record, score-join, context and GPU checks | Done |
| `results/grading_sheet.json` | 100 shuffled blind responses + frozen key | Provisional |
| `results/grading_map.json` | Blind id to model metadata | Current |
| `results/scores.csv` | Binary per-turn scores | 100 rows, provisional |
| `analyze.py` | Summaries, paired counts and figures | Done |
| `results/summary.csv` | Overall, turn and both-turn accuracy | Current |
| `results/paired_fp16.csv` | Paired turn outcomes versus FP16 | Current |
| `results/error_categories.csv` | Incorrect-turn counts by category | Current |
| `results/run_stats.csv` | Completion outcomes and token use | Current |
| `results/question_level.csv` | Correctness counts by question and turn | Current |
| `results/turn2_conditional.csv` | Turn-2 outcomes conditional on turn 1 | Current |
| `results/validation.json` | Saved-run validator result | Passed |
| `results/grading_review.csv` | Row-by-row provisional review table | Pending review |
| `figures/` | Accuracy, turn, heatmap, paired and size charts | 5 PNGs |

## Results

Final run `math-20261212`; binary scoring against the frozen key:

| Model | Correct / 20 | Turn 1 | Turn 2 |
|---|---:|---:|---:|
| FP16 | 18 | 10/10 | 8/10 |
| Q8 | 14 | 9/10 | 5/10 |
| Q6 | 14 | 10/10 | 4/10 |
| Q4 | 14 | 8/10 | 6/10 |
| Q2 | 0 | 0/10 | 0/10 |

Q2's 20 repeat-limit aborts all score 0. The 115 turn 2 question is ambiguous:
the key follows the upstream reference ($100, counting all 50 boardings); $50
answers are scored 0 and marked "ambiguous answer" in `grader_notes`. The scores
are provisional pending author review.

Paired against FP16, each of Q8/Q6/Q4 keeps 14 of FP16's 18 correct turns, loses
4 and gains 0. Q2 is correct on 0, with 18 only-FP16 and 2 both-wrong turns.

Figures:

- `figures/accuracy_by_model.png` — overall accuracy, counts labelled.
- `figures/turn_accuracy.png` — turn 1 versus turn 2.
- `figures/correctness_heatmap.png` — question-turn correctness by model.
- `figures/paired_fp16.png` — paired outcomes versus FP16.
- `figures/accuracy_vs_size.png` — accuracy versus nominal model size.

## Data and answer key

`data/math_questions.json` is static: there is no download step. It holds the
ten MT-Bench math conversations, the pinned upstream source metadata, and one
solved answer per turn with accepted equivalent forms and grading notes.

Only the `question` fields may be sent to a model. The answers are grading
material and must never appear in a prompt.

## Protocol summary

- Five tags: `qwen2.5:3b-instruct-{fp16,q8_0,q6_K,q4_K_M,q2_K}`.
- Temperature 0, seed 42, `num_ctx` 8192, `num_predict` 4096, `num_gpu` 99,
  one request and one loaded model at a time.
- Each conversation starts empty; turn 2 receives the model's actual turn-1
  answer, never the answer key.
- Binary per-turn correctness, blind grading against the frozen key.

See `../AGENTS.md` for environment and data-handling rules.
