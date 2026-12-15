# Math accuracy results — run `math-20261212`

Person 1 (Andrew Whiteside). Binary mathematical correctness of Qwen2.5 3B
Instruct under five Ollama weight-precision tags, on the math subset of
MT-Bench. This is a math-only adaptation, not an official MT-Bench judge score.

> **Grading status:** the 100 scores in this run are a **provisional
> AI-assisted first pass** against the frozen answer key. Every row is marked
> `PROVISIONAL` in `results/grading_sheet.json` and `results/scores.csv`;
> `results/grading_review.csv` is the row-by-row review table. The author's
> review is pending. These scores should not be described as human-verified.

## 1. Purpose and background

This experiment asks whether reducing the precision of Qwen2.5 3B Instruct's
weights changes mathematical correctness, especially when the model must answer
a follow-up question using its own previous response. Math is useful here
because many final answers can be checked against an independently solved key
instead of relying only on a subjective writing-quality judgment.

Quantization represents model weights with lower-precision formats. This can
reduce storage and memory-bandwidth demands, but it also perturbs the values
used to compute logits and can change an autoregressive generation after an
early token. The work connects to transformer inference, numerical
representation, autoregressive error propagation and post-training model
compression. It does not train or fine-tune a model. Background sources are the
[Qwen2.5 technical report](https://arxiv.org/abs/2412.15115),
[MT-Bench paper](https://arxiv.org/abs/2306.05685) and
[llama.cpp](https://github.com/ggml-org/llama.cpp).

**Research question:** How does per-turn mathematical correctness differ from
FP16 across Q8, Q6, Q4 and Q2? Does follow-up accuracy degrade more than
first-answer accuracy, and which problems are sensitive to quantization?

**Hypothesis:** Lower precision should reduce the nominal weight footprint and
may improve efficiency, but aggressive quantization may reduce accuracy.
Accuracy need not decrease monotonically with lower precision; ties and
reversals are possible.

## 2. Methods

### Experimental setup

- **Dataset:** MT-Bench math conversations, IDs 111–120: 10 conversations,
  two turns each, 20 scored turns per model, 100 total. Snapshot pinned to
  FastChat commit `b494d0c6b4e7935f1764f8439e75da3e66beccc7`; see
  `data/math_questions.json` for the upstream URL, SHA-256 and retrieval date.
- **Models and weights:** `qwen2.5:3b-instruct-fp16` (6.18 GB),
  `-q8_0` (3.29 GB), `-q6_K` (2.54 GB), `-q4_K_M` (1.93 GB), `-q2_K`
  (1.27 GB), all from the official Ollama library. The underlying Qwen2.5 3B
  Instruct model card identifies the model as `qwen-research`; this course
  evaluation is non-commercial. Full digests are recorded in
  `results/environment.json`.
- **Runtime:** Arch Linux, AMD Ryzen 5 5500 (12 threads), 15.5 GiB RAM,
  NVIDIA RTX 5060 (8 GB), driver 620.85.02, Ollama 0.40.21 with
  `ollama-cuda`, CUDA 13.5.1, Python 3.13.18.
- **Settings:** temperature 0, seed 42, `num_ctx` 8192, `num_predict` 4096,
  `num_gpu` 99 (all layers on the GPU), one request and one loaded model at a
  time. Each variant was unloaded before the next.
- **Generation budget:** a preliminary 1024-token pass truncated long
  derivations, including question 111 turn 2. The final run therefore uses a
  4096-token output limit and an 8192-token context. This is a methods choice,
  not a separate comparison study; the preliminary outputs are not part of the
  final results.
- **Conversation protocol:** each question starts from an empty history; turn 2
  receives the model's actual turn-1 answer, never the reference. References
  are never sent to a model.
- **Grading:** binary per-turn correctness against a frozen key
  (`answer_key_version` 1 in `data/math_questions.json`), blind to model tags.
  A correct final answer in an equivalent form scores 1; a correct intermediate
  step with a wrong final answer scores 0. Infrastructure failures were retried;
  Ollama repeat-limit aborts are recorded as `aborted` and score 0.
- **Ambiguity:** for 115 turn 2 the key follows the upstream reference: $100,
  counting all 50 boardings (38 at the terminal + 4 + 8). The $50 reading
  (only the 25 riders heading to the third stop) is documented in the key and
  in `grader_notes`; it is scored 0 under the frozen rubric.
- **Context validation:** no non-Q2 response hit the 4096-token output limit,
  and no response came near the 8192-token context limit. The largest prompt
  (496 tokens) and largest completion (1,182 tokens) sum to 1,678 tokens, well
  below the window. Q2 did not produce a valid final answer on any turn.

### Hardware headroom

FP16 at 8192 context used about 7.24 GiB of the 8 GiB card and left roughly
0.5 GiB free with the desktop running. A 12288-context probe left only about
0.2 GiB free, and a 16384-context probe left about 58 MiB, so 8192 was the
largest practical common context. `/api/ps` reported `100% GPU` for every
model. All five variants stayed fully on the GPU; no CPU offloading was used.

## 3. Evaluation

FP16 is the higher-precision baseline. The primary metric is binary
per-turn correctness: a mathematically correct final answer in an accepted
equivalent form scores 1; otherwise it scores 0. The evaluation reports:

- overall accuracy over 20 turns;
- turn-1 and turn-2 accuracy over 10 turns each;
- both-turn success over 10 conversations;
- percentage-point change relative to FP16;
- paired outcomes: both correct, only FP16 correct, only variant correct, or
  neither correct;
- error categories: arithmetic, algebra/logic, context carryover, incomplete
  answer, ambiguous answer and other;
- completion outcomes and generated token counts;
- turn-2 correctness conditional on turn-1 correctness.

The grader was blind to model tags at the sheet level. The frozen key is stored
with the static question set, but only question text was sent to models. A
second independent grader was not used. There are only 20 dependent turns per
model, so results are descriptive and no significance claim is made.

## 4. Results

| Model | Correct / 20 | Overall | Turn 1 | Turn 2 | Both turns / 10 | Δ vs FP16 |
|---|---:|---:|---:|---:|---:|---:|
| FP16 | 18 | 90% | 10/10 (100%) | 8/10 (80%) | 8 | — |
| Q8 | 14 | 70% | 9/10 (90%) | 5/10 (50%) | 5 | −20 pp |
| Q6 | 14 | 70% | 10/10 (100%) | 4/10 (40%) | 4 | −20 pp |
| Q4 | 14 | 70% | 8/10 (80%) | 6/10 (60%) | 5 | −20 pp |
| Q2 | 0 | 0% | 0/10 (0%) | 0/10 (0%) | 0 | −90 pp |

Overall: **60/100 turns correct**. One turn is 5 percentage points of the
20-turn total; turn-level percentages have a denominator of 10, so one turn
there is 10 points.

![Overall accuracy](figures/accuracy_by_model.png)

![Turn 1 versus turn 2](figures/turn_accuracy.png)

![Per-turn correctness](figures/correctness_heatmap.png)

![Paired outcomes versus FP16](figures/paired_fp16.png)

![Accuracy versus nominal model size](figures/accuracy_vs_size.png)

### Results observations

1. **The observed ordering is non-increasing, but not strictly decreasing.**
   Accuracy never rises as precision falls: FP16 18/20, then Q8/Q6/Q4 each
   14/20, then Q2 0/20. It is not strictly decreasing because the three
   intermediate formats tie. The data do not show the gradual loss that a
   simple "fewer bits, fewer correct answers" model would predict; they also do
   not show Q8 outperforming Q4 on this workload.

2. **Follow-up turns are harder for every working model.** FP16 drops from
   10/10 to 8/10, Q8 from 9/10 to 5/10, Q6 from 10/10 to 4/10 and Q4 from 8/10
   to 6/10. Q6 is the clearest warning: it matched FP16 on first turns and then
   lost six follow-ups.

3. **No quantized variant gained a turn that FP16 missed.** In the paired
   comparison each of Q8, Q6 and Q4 keeps 14 of FP16's 18 correct turns, loses
   exactly 4 and gains 0. Q2 has 18 only-FP16 turns, 0 both-correct and 2
   both-wrong. On this small set, quantization produced no observed accuracy
   upside in this run.

4. **The larger budget removed the old output-limit truncation, but not the
   mathematics error on 111 turn 2.** No non-Q2 response hit `num_predict` or
   `num_ctx`. FP16 completed 111 turn 2 in 1,163 tokens and correctly answered
   `5π`. Q8, Q6 and Q4 also completed the turn but computed `5π/2` instead of
   `5π` (circumradius `√10/2` instead of `√5`). The truncation is resolved;
   the quantization-sensitive geometry error is not.

5. **Failures cluster by question.**
   - **111 turn 2 (circumscribed circle):** FP16 correct; Q8, Q6 and Q4
     computed `5π/2`; Q2 aborted.
   - **115 turn 2 (bus fare):** no non-Q2 model produced the key's $100. Q4
     and Q6 answered $50 (the 25-rider interpretation); FP16 and Q8 answered
     $76 (only the 38 terminal boarders).
   - **117 turn 2 (integer count):** every working model found
     `-15 < x < -5` correctly but counted 4 or 5 integers instead of 9.
   - **114 turn 2 (dice union):** FP16 answered 1; Q8 gave 17/18, Q6 gave 5/6
     and Q4 gave 1/4.
   - **113 turn 2 (conditional probability):** FP16 and Q4 answered 0; Q8 gave
     19/45 and Q6 gave 23%.
   - **114 turn 1:** Q8 answered 17/18 instead of 35/36.
   - **115 turn 1:** Q4 answered 25 instead of 38.
   - **116 turn 2:** Q6 left `z - x = -z` unsubstituted instead of `-y/2`.
   - **120 turn 1:** Q4 answered `f(2) = 6` instead of 0.

6. **Q2 is not usable for this workload.** All 20 Q2 turns were aborted by
   Ollama's hardcoded token-repeat guard. This is model degeneration, not a
   harness failure, and is reported as 0 rather than dropped. A different
   runtime or guard setting might return a long degenerate string instead of an
   abort; either way, there is no valid final answer.

7. **Completion outcomes and token use** (all 20 turns per model):

| Model | Stops | Length stops | Repeat-limit aborts | Empty | Mean completion | Max completion |
|---|---:|---:|---:|---:|---:|---:|
| FP16 | 20 | 0 | 0 | 0 | 361.4 | 1,163 |
| Q8 | 20 | 0 | 0 | 0 | 398.8 | 1,182 |
| Q6 | 20 | 0 | 0 | 0 | 357.1 | 955 |
| Q4 | 20 | 0 | 0 | 0 | 321.3 | 646 |
| Q2 | 0 | 0 | 20 | 20 | 0 | 0 |

8. **Error categories** (incorrect turns only):

| Model | Arithmetic | Algebra/logic | Context carryover | Incomplete | Ambiguous |
|---|---:|---:|---:|---:|---:|
| FP16 | 1 | 0 | 1 | 0 | 0 |
| Q8 | 1 | 4 | 1 | 0 | 0 |
| Q6 | 1 | 4 | 0 | 0 | 1 |
| Q4 | 2 | 3 | 0 | 0 | 1 |
| Q2 | 0 | 0 | 0 | 20 | 0 |

9. **Turn-2 failures are not all error propagation.** Conditioning on the
   first turn separates carried errors from new follow-up errors:

| Model | T1 correct, T2 correct | T1 correct, T2 wrong | T1 wrong, T2 correct | T1 wrong, T2 wrong |
|---|---:|---:|---:|---:|
| FP16 | 8 | 2 | 0 | 0 |
| Q8 | 5 | 4 | 0 | 1 |
| Q6 | 4 | 6 | 0 | 0 |
| Q4 | 5 | 3 | 1 | 1 |
| Q2 | 0 | 0 | 0 | 10 |

   FP16's two follow-up misses (115.2 and 117.2) both came after a correct
   first answer. Q4 recovered one follow-up after a wrong first answer (120.2).
   The protocol measures the whole conversation, so these counts are
   descriptive, not a causal decomposition.

## 5. Discussion

The hypothesis expected less storage and memory at lower precision, with a
possible accuracy cost that need not be monotonic. The accuracy side is
supported: FP16 is the most accurate condition, and no quantized variant
improves on it. The loss is not gradual, however. Q8, Q6 and Q4 are
indistinguishable at 14/20, which is plausible for 20 dependent turns but also
means this experiment cannot rank those three formats. The observed ordering is
**non-increasing with ties**, not strictly decreasing.

Because Q8/Q6/Q4 tie, the nominal weight footprint is the clearest secondary
criterion: Q4 is about 3.2× smaller than FP16 and 1.7× smaller than Q8 for the
same measured accuracy. That makes Q4 the most attractive of the tied variants
for a storage-constrained local deployment, provided the 20-point accuracy drop
from FP16 is acceptable and subject to a larger follow-up study. This repository
does not measure speed or runtime memory, so it cannot establish the full
trade-off; those are separate team experiments. Nominal file size is not
measured VRAM.

The turn-2 drop is consistent with error propagation in some cases, but the
conditional table shows that it is not the whole story. Q6 was perfect on first
turns and then missed six follow-ups; FP16 missed two follow-ups after correct
first answers; Q4 recovered one follow-up after a wrong first answer. The design
deliberately does not substitute the correct first answer, so both the model's
reasoning and its error-recovery behavior are measured.

The 115 turn 2 ambiguity is material. If the $50 interpretation were accepted
instead of the $100 key, Q6 and Q4 would each rise to 15/20 (75%), Q8 would stay
at 14/20 and FP16 at 18/20. That would **break the three-way tie** and put Q6
and Q4 above Q8, although FP16 would remain first. Reporting the frozen choice
and this sensitivity is more informative than silently picking the more
convenient reading.

Q2's behavior is a finding in itself. The repeat guard is a server-side safety
feature, and it fired on every turn because the model looped on punctuation and
digits. The result should be read as "Q2 produced no usable math answers in this
setup," not as "Q2 scored exactly zero on a fair test of its reasoning."

The larger generation budget changes one substantive result: FP16 now solves
111 turn 2, which was truncated in preliminary testing. Q8, Q6 and Q4 still miss
that turn, but now with a completed wrong answer rather than a cutoff. The
larger budget therefore improved the fairness of the comparison and raised
FP16's score, while leaving the main ranking and the intermediate-format tie
intact.

### Limitations

- **Small sample:** 10 conversations, 20 dependent turns per model. One turn is
  5 percentage points, and the two turns in a conversation are not independent.
  No significance testing is claimed; a single turn can change the ranking.
- **Provisional grading:** the 100 decisions are an AI-assisted first pass,
  marked provisional and awaiting author review. A second independent grader
  was not used.
- **Single pass:** one deterministic generation per turn. Temperature 0 and a
  fixed seed reduce variation but do not guarantee identical output across
  backends or versions.
- **One model family and size:** results do not generalize to other Qwen sizes
  or other architectures. Quantization labels are nominal and formats differ
  beyond bit width (K-quants mix precisions by block).
- **Custom rubric:** binary per-turn correctness, not the official MT-Bench
  judge score. Borderline cases are documented in `scores.csv` notes.
- **Possible benchmark exposure:** MT-Bench questions may appear in training
  data. This experiment measures behavior, not novel generalization.
- **Hardware edge case:** FP16 at 8192 context uses about 7.24 of 8 GiB. All
  layers were forced to the GPU and the desktop was trimmed before the run.
  Results are for this machine and backend.
- **Context budget:** 8192 cannot hold two maximum-length 4096-token answers
  plus prompts. No such turn occurred in this run; all non-Q2 responses
  stopped normally and stayed well inside the window.
- **Tool behavior:** Ollama's repeat-limit guard turns degenerate loops into
  aborts. A different runtime might return the same unusable text instead of an
  error; the score would not change, but the raw artifact would.

## 6. Conclusions and next steps

For Qwen2.5 3B Instruct on this math workload, FP16 is the accuracy reference
(90%). Q8, Q6 and Q4 each lose 20 points (70%) while cutting the nominal weight
footprint by roughly 1.9×, 2.4× and 3.2× respectively; Q2 provides no usable
math accuracy. Follow-up turns are consistently weaker than first turns, and
the quantized models never recover a turn that FP16 missed. The 4096-token
budget removes the old truncation on 111 turn 2 and shows that FP16 can solve
it; the intermediate formats still make a radius error there.

Next steps: a larger held-out math set (for example GSM8K) to separate Q8, Q6
and Q4; multiple seeds and repeated passes; additional formats (Q5, Q3);
oracle-history runs to separate follow-up reasoning from error propagation; a
second blind grader and author review of the provisional scores; and the team's
speed and memory results to complete the efficiency side of the trade-off.

## Reproduction

```bash
cd math
uv sync
uv run pytest -q
uv run python run_benchmark.py --run-id math-20261212   # already completed
uv run python grade.py export --run-id math-20261212 --seed 20261212 --force
# fill correct / error_category / grader_notes, then:
uv run python grade.py join
uv run python analyze.py --run-id math-20261212
uv run python validate_run.py --run-id math-20261212
uv run python presentation/build_deck.py
uv run python presentation/build_report.py
```

Analysis never re-runs a model: it reads `results/scores.csv`,
`results/raw_responses.jsonl`, `results/environment.json` and
`data/math_questions.json`. Raw responses, failures, the graded sheet, model
digests and figures are all committed. `validate_run.py` checks the 100 unique
records, score joins, answer-key exclusion, token/status metadata, context
limits and GPU placement.

## Contribution record (Person 1)

Andrew Whiteside: dataset snapshot and frozen answer key, runner and resume
logic, context/GPU diagnostics, 100-response run `math-20261212`, blinded
grading workflow, provisional scoring and review table, analysis code and
figures, this write-up. Implementation and analysis code were developed with AI
assistance; every provisional score was applied against the frozen key and is
reproducible from the committed artifacts. The provisional scores still require
author review.
