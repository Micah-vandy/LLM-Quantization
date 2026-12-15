# LLM Quantization: Mathematical Accuracy

Final project for **Generative AI in Practice**. This repository contains the
mathematical-accuracy experiment: five quantization levels of the same
instruction-tuned model — Qwen2.5 3B Instruct — served locally by Ollama and
evaluated on the math subset of MT-Bench.

**Status:** final run `math-20261212` is complete, analyzed and written up:
60/100 turns correct. FP16 leads with 18/20; Q8, Q6 and Q4 each score 14/20;
Q2 scores 0/20. Grading is a provisional AI-assisted first pass pending author
review. The 3-minute presentation section and paper-style report are
regenerated; the group recording remains.

[`DESIGN.md`](DESIGN.md) is the full four-person project protocol; this
repository tracks only the math experiment.

## Research question

How does per-turn mathematical correctness change from FP16 across Q8, Q6, Q4
and Q2? Does follow-up accuracy degrade more than first-answer accuracy, and
which problems are sensitive to quantization?

Lower-precision variants should need less storage and memory and may run
faster, but aggressive quantization can reduce accuracy. Accuracy and speed
need not change monotonically.

## Conditions

All conditions use the same instruction-tuned model, served by Ollama:

| Condition | Exact tag | Listed size |
|---|---|---:|
| FP16 (baseline) | `qwen2.5:3b-instruct-fp16` | 6.2 GB |
| Q8 | `qwen2.5:3b-instruct-q8_0` | 3.3 GB |
| Q6 | `qwen2.5:3b-instruct-q6_K` | 2.5 GB |
| Q4 | `qwen2.5:3b-instruct-q4_K_M` | 1.9 GB |
| Q2 | `qwen2.5:3b-instruct-q2_K` | 1.3 GB |

## Repository layout

| Path | What it is |
|---|---|
| [`DESIGN.md`](DESIGN.md) | Full team protocol: dataset, controls, rubric, metrics, deliverables |
| [`AGENTS.md`](AGENTS.md) | Runbook and agent rules for this folder |
| [`math/RESULTS.md`](math/RESULTS.md) | Results, discussion, limitations, reproduction |
| [`math/PRESENTATION.md`](math/PRESENTATION.md) | 3-minute script, slides and Q&A backup |
| `math/presentation/` | Portable PPTX handoff and reproducible SVG/PNG assets |
| `math/data/math_questions.json` | 10 conversations, 20 turns, solved answers and accepted forms |
| `math/config.json` | Run settings (models, system message, sampling, timeout) |
| `math/run_benchmark.py` | Conversation runner with resume and environment capture |
| `math/grade.py` | Blinded grading export and score join |
| `math/analyze.py` | Summary tables, paired counts and figures |
| `math/results/` | Raw responses, failures, scores, summary, environment |
| `math/figures/` | Accuracy, turn, heatmap, paired and size figures |
| `presentation/` | Standalone Slidev presentation, figures and exports |

## Presentation

The final presentation is a standalone Slidev project in
[`presentation/`](presentation/). It contains the group overview and Person 1's
mathematical accuracy experiment, with appendices for question-level evidence,
paired comparisons, Q2 degeneration, the 115 ambiguity, reproducibility and
references. See [`presentation/README.md`](presentation/README.md) for setup,
development, presenter mode, static build and PDF/PowerPoint export commands.

## Setup

### 1. Ollama

Ollama runs as a local system service on `http://localhost:11434`. GPU
inference on NVIDIA needs `ollama-cuda`; check `ollama ps` reports `100% GPU`
while a model is loaded.

```bash
pkexec pacman -S --needed ollama-cuda  # this workstation; use sudo on a normal TTY
pkexec systemctl restart ollama

ollama pull qwen2.5:3b-instruct-fp16
ollama pull qwen2.5:3b-instruct-q8_0
ollama pull qwen2.5:3b-instruct-q6_K
ollama pull qwen2.5:3b-instruct-q4_K_M
ollama pull qwen2.5:3b-instruct-q2_K
ollama list
```

The five tags total about 15.2 GB. Model weights are managed by Ollama and are
never committed.

### 2. Experiment environment

```bash
cd math
uv sync
uv run pytest -q
```

`uv sync` creates `math/.venv` from `pyproject.toml` and `uv.lock`
(Python 3.13, pinned in `.python-version`).

## Running

```bash
cd math
uv run python run_benchmark.py --model qwen2.5:3b-instruct-q4_K_M --limit 1
uv run python run_benchmark.py   # full 100-response run (done: math-20261212)
uv run python grade.py join      # validate the committed sheet and write scores.csv
uv run python analyze.py --run-id math-20261212   # summary + figures
uv run python validate_run.py --run-id math-20261212
uv run python presentation/build_deck.py           # portable PPTX + asset pack
```

The runner keeps one model loaded at a time, unloads it between variants, and
resumes by `--run-id` without duplicating responses. Raw successes go to
`results/raw_responses.jsonl`, failed turns to `results/failures.jsonl`, and
per-run host/model metadata to `results/environment.json`.

For a new run, export a fresh blind sheet with
`uv run python grade.py export --run-id <run-id>`, fill its grading fields, and
then run `uv run python grade.py join`.

## Dataset and answer key

The math subset of MT-Bench is stored once in
`math/data/math_questions.json`: ten conversations (IDs 111–120),
two turns each, with independently solved answers, accepted equivalent forms
and grading notes. The file records the pinned FastChat commit and upstream
hashes; there is no runtime download.

Only the `question` fields may be sent to a model. Answers and notes are
grading material.

## Results

Run `math-20261212`, binary correctness per turn against the frozen key:

| Model | Correct / 20 | Turn 1 | Turn 2 |
|---|---:|---:|---:|
| FP16 | 18 | 10/10 | 8/10 |
| Q8 | 14 | 9/10 | 5/10 |
| Q6 | 14 | 10/10 | 4/10 |
| Q4 | 14 | 8/10 | 6/10 |
| Q2 | 0 | 0/10 | 0/10 |

Q2's 20 repeat-limit aborts all score 0. The 115 turn 2 answer follows the
upstream $100 reading; $50 interpretations are scored 0 and documented as
ambiguous. The 100 scores are provisional pending author review.

Paired against FP16, each of Q8/Q6/Q4 keeps 14 of FP16's 18 correct turns, loses
4 and gains 0; Q2 is correct on none. Figures:

- `math/figures/accuracy_by_model.png`
- `math/figures/turn_accuracy.png`
- `math/figures/correctness_heatmap.png`
- `math/figures/paired_fp16.png`
- `math/figures/accuracy_vs_size.png`

Full notes: `math/results/README.md`. The complete write-up —
discussion, limitations, sensitivity and reproduction — is
[`math/RESULTS.md`](math/RESULTS.md). The 3-minute talk
section is in
[`math/PRESENTATION.md`](math/PRESENTATION.md).

## Sources and licenses

- [Qwen2.5 3B Instruct model card](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) — marked `qwen-research`; see the [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE), which limits use to non-commercial purposes.
- [Ollama Qwen2.5 tags](https://ollama.com/library/qwen2.5/tags) — the five exact tags above.
- [Ollama chat API](https://docs.ollama.com/api/chat) — inference interface.
- [FastChat MT-Bench questions](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl) — Apache-2.0 repository; the math subset is pinned in `math_questions.json`.

Individual contributions are recorded in [`DESIGN.md`](DESIGN.md) §10 as work
lands.

## Submission status

- [x] Five model conditions and hands-on local Ollama experiment
- [x] Self-contained repository, setup instructions and source citations
- [x] Frozen questions/answer key, raw responses and reproducible analysis
- [x] Results narrative, limitations, figures and contribution record
- [x] Three-minute math presentation section and speaker script
- [x] Standalone Slidev group presentation with Person 1 section
- [ ] Person 2/3/4 presentation sections and names
- [ ] Author review of the provisional 100-row grading table
- [ ] 10–15-minute group Zoom recording and video link
