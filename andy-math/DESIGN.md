# LLM Quantization: Mathematical Accuracy vs. Efficiency

**Generative AI in Practice — Final Project**  
**Owner:** Andrew Whiteside (Person 1)  
**Status:** Person 1 final math experiment complete; provisional grading
pending author review. Team-level coding, speed and memory work remains outside
this math-only checkout
**Team:** Four students  
**Due date:** Not recorded in this checkout

> **Scope note:** This checkout implements and documents Person 1's
> mathematical-accuracy experiment only. The results below are actual results
> from final run `math-20261212`, not proposed values. Grading is a provisional
> AI-assisted first pass pending author review. Do not treat this file as
> evidence that the other team experiments have been completed.

## 1. Project overview

The team will investigate how compressing the weights of Qwen2.5 3B Instruct affects mathematical accuracy, code generation, inference speed, and memory/storage requirements. All experiments run locally through Ollama and Python; Google Colab is not required. The five conditions use the same underlying instruction-tuned model, not five unrelated architectures.

**Research question:** What trade-offs arise between model quality and computational efficiency as weight precision is reduced?

**Hypothesis:** Lower-precision variants will require less storage and memory, and may improve speed, but aggressive quantization may reduce accuracy. Accuracy and speed need not change monotonically.

### Shared model conditions

| Condition | Exact Ollama tag | Listed size |
|---|---|---:|
| FP16 (baseline) | `qwen2.5:3b-instruct-fp16` | 6.2 GB |
| Q8 | `qwen2.5:3b-instruct-q8_0` | 3.3 GB |
| Q6 | `qwen2.5:3b-instruct-q6_K` | 2.5 GB |
| Q4 | `qwen2.5:3b-instruct-q4_K_M` | 1.9 GB |
| Q2 | `qwen2.5:3b-instruct-q2_K` | 1.3 GB |

Source: [Ollama model tags](https://ollama.com/library/qwen2.5/tags). Listed sizes total approximately 15.2 GB; allow additional disk space and runtime memory. K-quants use block-based/mixed precision; labels are nominal, not exact average bits per weight. FP16 is a higher-precision reference, not a guarantee of correctness. This comparison evaluates available quantization formats rather than isolating bit width from all other quantization design choices.

## 2. Team responsibilities

| Person | Independent experiment | Additional ownership |
|---|---|---|
| 1 — Andrew | Math accuracy across all five variants | Introduction, purpose, background research |
| 2 — [Name] | Working-code accuracy across all five variants | Quantization theory, methods, technical citations |
| 3 — [Name] | Response speed and latency across all five variants | Repository organization, setup and execution instructions |
| 4 — [Name] | RAM/VRAM and storage across all five variants | Model/data sources, licenses, presentation organization |

Everyone owns their own code, evaluation, raw results, graphs, discussion, limitations and contribution record. Each person can start immediately using the explicit tags above. Agree on model revisions and common settings before final runs; no member needs another member's results to start. Keep hardware constant within each experiment and record differences between machines. Do not combine cross-machine measurements as though they were collected on one system.

At the end, merge the results, write the joint conclusion, record the presentation and verify access. Do not claim a universal best model: identify trade-offs for the tested workloads and machines.

## 3. Instructor requirements and deliverables

| Required section | Evidence to include |
|---|---|
| Purpose | Research question, motivation, brief technical literature review |
| Methods | Five conditions, models, datasets, procedures and course connections |
| Evaluation | Baseline, controlled settings, metrics and grading criteria |
| Results | Actual measurements, tables, plots and examples |
| Discussion | Interpretation, unexpected outcomes, what the evidence establishes |
| Conclusions | Limitations, next steps and course connections |

### Submission checklist

- [x] Five substantial experimental conditions and hands-on generative AI work.
- [x] Self-contained repository with README or linked technical article.
- [x] Complete math narrative, code and execution instructions.
- [x] Model/data sources, licenses, citations and individual contribution record.
- [x] Raw results, figures and reproducible analysis.
- [ ] 10–15-minute Zoom recording with all four members.
- [x] Rigorous analysis of the math results is included in `math/RESULTS.md`.
- [ ] Video link in README; add it after the group recording is uploaded.
- [ ] Instructor and TA access verified if materials are private.

## 4. Person 1 — Mathematical accuracy experiment

### 4.1 Purpose and background

My experiment measures whether weight quantization changes the ability of Qwen2.5 3B Instruct to solve mathematical problems and respond correctly to follow-up questions. Math is useful because many answers can be checked independently rather than judged solely by writing quality.

Quantization approximates model weights using lower-precision representations, reducing storage and potentially memory bandwidth requirements. Approximation can change logits and generated token sequences; an early error may propagate through an autoregressive answer. The experiment connects to transformer inference, numerical representation, autoregressive generation, post-training model compression and evaluation. We are not training or fine-tuning models.

**Primary question:** How does per-turn mathematical correctness differ from FP16 across Q8, Q6, Q4 and Q2?

**Secondary questions:** Does follow-up accuracy degrade more than initial-answer accuracy? Which problems are sensitive to quantization? Are errors mathematical, contextual or formatting-related?

**Hypotheses:** Q8 and Q6 may preserve much of baseline accuracy; Q2 may introduce more errors. Follow-up turns may amplify mistakes from the first answer. These are predictions, not results.

### 4.2 Dataset — MT-Bench

- [Question source (GitHub)](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl)
- [Raw JSONL](https://raw.githubusercontent.com/lm-sys/FastChat/main/fastchat/llm_judge/data/mt_bench/question.jsonl)
- Filter `category == "math"`; expected IDs 111–120, ten conversations, two turns each.
- Each selected record contains `question_id`, `category`, `turns` and `reference`.
- Use every math conversation, preserving original text and order. Do not select questions based on model performance.
- Pin the upstream Git commit, record the file SHA-256 and retrieval date, and save a local snapshot or reproducible download script subject to license review.
- References are grading material only; never send them to the model.

| ID | Topic |
|---|---|
| 111 | Geometry |
| 112 | Sequential investment arithmetic |
| 113 | Set probability |
| 114 | Dice probability |
| 115 | Passenger-count word problem |
| 116 | Algebraic expressions |
| 117 | Integer inequalities |
| 118 | Modular arithmetic |
| 119 | Purchase and markup arithmetic |
| 120 | Polynomial evaluation and roots |

**Reference validation:** Independently solve each turn before running the benchmark and freeze an answer key. Record accepted equivalent forms, assumptions and any ambiguity. In particular, review 115 turn 2 (fare assumptions) and 120 turn 2 (solution domain). Do not silently change upstream references. Report original-reference and adjudicated results separately if a correction affects scores.

**Scope:** This is a math-only adaptation of MT-Bench with a custom correctness rubric, not an official full MT-Bench judge score. Ten conversations yield 20 turns per model and 100 responses overall for one pass. An optional larger benchmark such as GSM8K may be added separately if time permits; do not pool it silently with MT-Bench.

### 4.3 Experimental controls — confirmed run values

| Setting | Confirmed value |
|---|---|
| Runtime | Local Ollama 0.40.21 with `ollama-cuda` |
| API | `POST http://localhost:11434/api/chat` |
| Temperature | 0 |
| Seed | 42 |
| Context window (`num_ctx`) | 8192 |
| Output limit (`num_predict`) | 4096 |
| GPU placement | `num_gpu: 99`; `/api/ps` reported 100% GPU for every condition |
| Sampling options | Same explicit settings or documented defaults for every model |
| System message | `Solve the mathematical problem and clearly state your final answer.` |
| Tools / retrieval | None |
| Runs | One final pass, run ID `math-20261212` |
| Hardware | Same Arch Linux machine/backend for all five math conditions: Ryzen 5 5500, 15.5 GiB RAM, RTX 5060 8 GiB |
| Concurrency | One request and one loaded model at a time |

The run captured OS, CPU, RAM, GPU/VRAM, backend/offload, Python version,
Ollama version, model digests and templates in
`math/results/environment.json`. FP16 at 8192 context used about 7.24 GiB of
the 8 GiB card and left roughly 0.5 GiB free with the desktop running; all
layers were forced to the GPU and `/api/ps` confirmed 100% GPU placement. A
preliminary 1024-token pass truncated long derivations, so the final run uses
a 4096-token output budget. A fixed seed and temperature zero reduce variation
but do not guarantee identical output across platforms.

### 4.4 Conversation protocol

1. Load one model and start an empty conversation for each question ID.
2. Send the common system message and original first user turn.
3. Save the raw assistant response and API metadata.
4. Append that actual assistant response and the original second user turn to the same message history.
5. Save the second response. Reset history before the next question.
6. Repeat for every ID and every model. Never substitute the correct first answer into the follow-up history.

This measures end-to-end conversational accuracy, including error propagation. A separate oracle-history experiment could isolate follow-up reasoning, but is not part of the primary comparison.

### 4.5 Evaluation rubric

Use binary correctness as the primary metric. Score 1 for a mathematically correct final answer meeting the question requirements, including equivalent fractions, percentages, symbolic forms and units where required; otherwise score 0. For approximate answers, predefine question-specific tolerances. Do not reward a correct intermediate step when the final answer is wrong. Record reasoning flaws separately even when the final answer is correct. For ambiguous or multiple final answers, apply the frozen question-specific rubric and document the decision. Avoid using a second LLM as the sole judge.

Blind the grader to model tags where possible. Shuffle anonymized responses, grade against the frozen key, then join scores to model metadata. Review borderline cases and keep notes. A second reviewer is optional, not a prerequisite.

Infrastructure failures (HTTP errors, unavailable model) are not mathematical
errors: retry under the same settings, retain the failure log, and report
missing responses explicitly if unresolved. Truncated or empty model-generated
answers count as incorrect if no valid final answer is present. Ollama's
`token repeat limit reached` aborts are recorded as `status: "aborted"` with an
empty answer and score 0; they are model degeneration, not silently dropped
failures. Do not cherry-pick retries.

### 4.6 Metrics

- Overall accuracy = correct turns / 20 × 100% for a complete run.
- Turn 1 and turn 2 accuracy = correct turns / 10 × 100% each.
- Both-turn success = conversations with both turns correct / 10 × 100%.
- Baseline change = variant accuracy minus FP16 accuracy, in percentage points.
- Paired comparison: count turns correct only in FP16, only in the variant, in both, or neither.
- Error categories: arithmetic, algebra/logic, context carryover, incomplete answer, ambiguous answer, other.

For incomplete runs report attempted, valid and missing counts; avoid claiming directly comparable full accuracy until missing data are resolved. One turn changes overall accuracy by five percentage points. The two turns within a conversation are dependent; do not treat 20 turns as 20 independent conversations. Prefer descriptive paired results over strong significance claims with this small sample.

## 5. Implementation plan (Person 1)

### 5.1 Implemented repository layout

```text
README.md
DESIGN.md
AGENTS.md
math/
  README.md
  RESULTS.md
  PRESENTATION.md
  presentation/
    math_accuracy_section.pptx
    Math_Accuracy_Report.docx
    Math_Accuracy_Report.odt
    Math_Accuracy_Report.pdf
    build_deck.py
    build_report.py
    assets/
  pyproject.toml
  uv.lock
  .python-version
  config.json
  data/
    math_questions.json
  run_benchmark.py
  grade.py
  analyze.py
  validate_run.py
  results/
    raw_responses.jsonl
    failures.jsonl
    environment.json
    grading_sheet.json
    grading_map.json
    grading_review.csv
    scores.csv
    summary.csv
    paired_fp16.csv
    error_categories.csv
    run_stats.csv
    question_level.csv
    turn2_conditional.csv
    validation.json
  figures/
```

The math question set and answer key are static in one JSON file; there is no
runtime fetch step. The raw response log is append-only. Model binaries,
virtual environments and credentials are not committed.

### 5.2 Local setup

Install Ollama from https://ollama.com/download and Python 3. The committed
math environment uses uv and Python 3.13:

```bash
cd math
uv sync
uv run pytest -q
ollama --version
ollama pull qwen2.5:3b-instruct-fp16
ollama pull qwen2.5:3b-instruct-q8_0
ollama pull qwen2.5:3b-instruct-q6_K
ollama pull qwen2.5:3b-instruct-q4_K_M
ollama pull qwen2.5:3b-instruct-q2_K
ollama list
```

Start the Ollama service if no server is already running. Check
`curl http://localhost:11434/api/tags` and use `ollama show <tag>` and
`ollama ps` to inspect model metadata and runtime placement. The actual
resolved dependency versions are in `math/uv.lock`.

### 5.3 Configuration template

```json
{
  "models": [
    "qwen2.5:3b-instruct-fp16",
    "qwen2.5:3b-instruct-q8_0",
    "qwen2.5:3b-instruct-q6_K",
    "qwen2.5:3b-instruct-q4_K_M",
    "qwen2.5:3b-instruct-q2_K"
  ],
  "base_url": "http://localhost:11434",
  "category": "math",
  "system": "Solve the mathematical problem and clearly state your final answer.",
  "options": {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 8192,
    "num_predict": 4096,
    "num_gpu": 99
  },
  "timeout_seconds": 600
}
```

### 5.4 Implemented runner

`math/run_benchmark.py` implements the conversation protocol. It
loads only the `question` fields, preserves the model's actual turn-1 answer
for turn 2, appends successful turns to `raw_responses.jsonl`, records
infrastructure failures, retries transient errors, unloads each model between
variants, captures environment metadata and resumes by run ID without
duplicating records. The full command is:

```bash
cd math
uv run python run_benchmark.py --run-id math-20261212
```

The committed run has 100 unique response keys. Q2's 20 repeat-limit aborts
are explicit records with empty answers, so its denominator remains 20.

### 5.5 Data contracts

Raw response key: `(run_id, model_digest, question_id, turn)`. Store model tag,
timestamp, prompt, answer, history or reconstructible prior-turn link, options,
done reason, token counts, API durations, status and raw API payload. Keep raw
outputs immutable. Graded data is kept separately in
`grading_sheet.json`, `grading_map.json` and `scores.csv`; the current 100-row
grading pass is provisional and marked in `grader_notes`.

Score CSV fields: `run_id,model_digest,question_id,turn,correct,reference_version,error_category,grader_notes`. Join by keys rather than row order. Keep references and grading separate from generation.

Summary CSV fields: `model,attempted,missing,correct,accuracy_pct,turn1_pct,turn2_pct,both_turns_pct,delta_fp16_pp`.

### 5.6 Validation and execution checklist

- [x] Pin the dataset; confirm 10 unique math IDs and two turns/references each.
- [x] Verify five tags and record digests; capture environment.
- [x] Independently solve and freeze the answer key and scoring rubric.
- [x] Smoke-test one non-benchmark prompt on every model.
- [x] Test history preservation, fresh conversations and reference exclusion.
- [x] Test API failure handling, resume logic and duplicate detection.
- [x] Run all five conditions and confirm 100 unique response records.
- [x] Verify 100% GPU placement and no output/context-limit truncation.
- [x] Blind-grade outputs and verify score joins and denominators.
- [x] Generate figures from saved data; reproduce summaries without rerunning models.
- [x] Write the math README, results, discussion, limitations and contribution record.
- [ ] Author review of the provisional 100-row grading table.

## 6. Results — run `math-20261212`

| Model | Correct / 20 | Overall % | Turn 1 % | Turn 2 % | Both turns / 10 | Change vs FP16 (pp) |
|---|---|---|---|---|---|---|
| FP16 | 18 / 20 | 90% | 100% | 80% | 8 / 10 | 0 |
| Q8 | 14 / 20 | 70% | 90% | 50% | 5 / 10 | -20 |
| Q6 | 14 / 20 | 70% | 100% | 40% | 4 / 10 | -20 |
| Q4 | 14 / 20 | 70% | 80% | 60% | 5 / 10 | -20 |
| Q2 | 0 / 20 | 0% | 0% | 0% | 0 / 10 | -90 |

Generated figures:

1. Overall accuracy by model (bar chart, 0–100% axis, counts labeled).
2. Turn 1 versus turn 2 accuracy (grouped bars).
3. Question-turn correctness heatmap (rows: IDs/turns; columns: model variants).
4. Paired outcome comparison versus FP16.
5. Accuracy versus nominal model file size (explicitly not measured VRAM).

The source PNGs are in `math/figures/`; the reproducible analysis
command is `uv run python analyze.py --run-id math-20261212`.

Example analysis records: Question 117 turn 2 — all four non-Q2 models derive
`-15 < x < -5` but count 4–5 integers instead of the correct 9. Question 111
turn 2 — the larger output budget removes the old truncation; FP16 now answers
`5π` correctly, while Q8/Q6/Q4 complete the response but compute `5π/2`.
Question 115 turn 2 remains ambiguous: FP16/Q8 answer $76, Q6/Q4 answer $50,
and the frozen key uses $100.

## 7. Discussion and conclusions

- **Highest observed accuracy:** FP16, 18/20 (90%).
- **Most FP16-correct answers retained:** Q8, Q6 and Q4 each retained 14 of
  FP16's 18 correct turns; each lost 4 and gained 0.
- **Ordering:** accuracy is non-increasing across the five conditions but not
  strictly decreasing, because Q8, Q6 and Q4 all score 14/20. Q2 collapses to
  0/20.
- **Follow-up behavior:** every condition performed worse on turn 2. The
  conditional counts show that this is not all error propagation: FP16's two
  follow-up misses came after correct first answers, while Q4 recovered one
  follow-up after a wrong first answer. The primary protocol intentionally
  measures both effects together.
- **Output budget:** no non-Q2 response hit the 4096-token output limit or came
  near the 8192-token context. The old 111.2 truncation is gone; the
  intermediate formats still make a geometry error there.
- **115 sensitivity:** accepting the $50 reading would move Q6 and Q4 to 15/20,
  break the three-way tie and put them above Q8; FP16 would remain first.
- **Speed and memory:** not measured in this math-only checkout; nominal file
  size is not runtime VRAM, and no claims are made about the team-level
  experiments.
- **Use-case conclusion:** FP16 is the accuracy choice for this workload.
  Among the tied quantized variants, Q4 is the smallest nominal footprint, but
  its 20-point accuracy cost must be acceptable. Q2 is not usable for this
  workload.
- **Grading status:** the 100 scores are a provisional AI-assisted first pass
  against the frozen key and await author review.

The full narrative, figures, sensitivity analysis and limitations are in
`math/RESULTS.md`.

Limitations to address: small dataset, dependent turns, possible benchmark
exposure during training, ambiguity in reference answers, provisional custom
scoring, one model family and size, backend/hardware differences, possible
nondeterminism, the 8192/4096 context budget, and confounding differences among
quantization formats. Do not generalize to all LLMs or infer causal mechanisms
from accuracy alone.

Next steps: larger held-out math dataset, multiple seeds, additional model
families, more quantization formats, controlled backend comparisons,
oracle-history testing and author review of the provisional scores.

## 8. Presentation plan

Target 10–15 minutes, approximately three minutes for Person 1's math section.
`math/PRESENTATION.md` contains the seven-slide section, spoken
script, Q&A backup and handoff. Person 1 introduces the purpose and model
comparison, explains MT-Bench and scoring, shows the accuracy and turn plots,
uses question 117 turn 2 as an illustrative error, and notes the 111.2
truncation/geometry result and the 115 ambiguity. The portable PPTX integrates
question-level analysis into the five math slides. The root-level
`presentation/` is the group-facing Slidev deck; `math/presentation/` remains
Person 1's portable PPTX and report handoff.
The group still needs to record the full all-member video and add its link to the README.
The math section does not claim results for speed, memory or working-code
experiments.

## 9. Sources and licensing checklist

- [Qwen2.5 3B Instruct model card](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) and [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) — the specific 3B Instruct model is marked `qwen-research`; use is limited to non-commercial purposes and redistribution requires the license and attribution notice.
- [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115) — model background.
- [Ollama Qwen2.5 tags](https://ollama.com/library/qwen2.5/tags) — exact variants and listed sizes.
- [Ollama chat API](https://docs.ollama.com/api/chat) — inference interface.
- [FastChat MT-Bench questions](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl) — benchmark source.
- [Zheng et al., Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685) — benchmark methodology.
- [llama.cpp](https://github.com/ggml-org/llama.cpp) — GGUF/quantization implementation background.

The FastChat snapshot was retrieved on 2026-12-11 and its exact commit and
SHA-256 are recorded in `math/data/math_questions.json`. Ollama
tags and model digests were recorded on 2026-12-12 in
`math/results/environment.json`. The specific Qwen2.5 3B Instruct
license is the Qwen Research License (non-commercial); do not infer it from the
FastChat Apache-2.0 repository license. The repository contains no model
artifacts, but any redistribution of Qwen materials must include that license
and its required attribution notice. Add a license for original team code only
with team agreement.

## 10. Contribution record and open decisions

**Andrew (Person 1):** Implemented the math-only repository structure,
static MT-Bench question set and frozen answer key, Ollama runner and resume
logic, context/GPU diagnostics, 100-response run `math-20261212`, blind grading
workflow, provisional score review table, reproducible analysis, five figures,
`RESULTS.md`, `PRESENTATION.md`, portable PPTX handoff, paper-style report,
SVG/PNG assets, README updates and this design update. The implementation and
analysis were developed with AI
assistance; the provisional scores were applied against the frozen key and
still require author review.

Open decisions: review the provisional 100-row grading table, fill in the
course deadline, record the all-member video and add its link, verify
instructor/TA access if private, and integrate any separately completed team
experiments. The math settings, dataset commit, answer-key adjudication and
primary results are fixed and documented; the scores remain provisional until
author review.

---

Simply put, quantization reduces the precision of the model's weights and activations, typically from 32-bit floating-point to 8-bit integers, to decrease memory usage and improve inference speed, often at the cost of some accuracy.