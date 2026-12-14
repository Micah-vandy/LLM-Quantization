# Presentation — math accuracy section

Person 1 (Andrew Whiteside), approximately 3 minutes of the 10–15-minute group
recording. This section comes first, then Person 2 explains quantization and
the coding results.

This is a content-and-speaker-notes packet, not a slide deck. Adapt these
headings, bullets and figures into the team's shared presentation when ready.

**Grading note:** the 100 scores are a provisional AI-assisted first pass
pending author review. If the review changes any score, update the tables,
script and deck together.

Files to have open: `RESULTS.md`, `figures/accuracy_by_model.png`,
`figures/turn_accuracy.png`, `figures/correctness_heatmap.png`,
`figures/paired_fp16.png`, `figures/accuracy_vs_size.png`.

## Timing

| Time | Content | Slide |
|---:|---|---|
| 0:00–0:20 | Question and five conditions | 1–2 |
| 0:20–0:50 | Dataset, conversation protocol, rubric | 3 |
| 0:50–1:30 | Overall accuracy and headline result | 4 |
| 1:30–2:10 | Turn 1 versus turn 2; paired result | 5 |
| 2:10–2:35 | One illustrative error (117 turn 2) | 6 |
| 2:35–2:55 | Takeaway and limitation | 7 |
| 2:55–3:00 | Handoff to Person 2 | 7 |

## Slide 1 — Title

**Does quantization cost math accuracy?**

- Qwen2.5 3B Instruct, five weight precisions, one model
- Andrew Whiteside · Person 1
- DS 5690 final project

## Slide 2 — Five conditions, one model

| Condition | Ollama tag | Weight size |
|---|---|---:|
| FP16 (baseline) | `qwen2.5:3b-instruct-fp16` | 6.18 GB |
| Q8 | `qwen2.5:3b-instruct-q8_0` | 3.29 GB |
| Q6 | `qwen2.5:3b-instruct-q6_K` | 2.54 GB |
| Q4 | `qwen2.5:3b-instruct-q4_K_M` | 1.93 GB |
| Q2 | `qwen2.5:3b-instruct-q2_K` | 1.27 GB |

**Hypothesis:** lower precision should mean less storage and memory and may
improve speed, but accuracy need not decrease monotonically. K-quants use
block-based mixed precision; the labels are nominal, not exact average bits.

## Slide 3 — How we measured it

- MT-Bench **math** subset: IDs 111–120, 10 conversations, **2 turns each**
  → 20 scored turns per model, 100 responses total.
- Each conversation starts empty; turn 2 receives the model's **actual turn-1
  answer**, never the reference.
- Settings: temperature 0, seed 42, `num_ctx` 8192, `num_predict` 4096, all
  layers on the GPU, one loaded model at a time.
- The larger output budget follows a preliminary 1024-token pilot that
  truncated long derivations; it is not a separate comparison study.
- **Binary per-turn correctness** against a frozen key, blind to model tag.
- One turn = **5 percentage points** of the 20-turn total.

## Slide 4 — Results

Use `figures/accuracy_by_model.png`.

| Model | Correct | Overall | Turn 1 | Turn 2 | Δ vs FP16 |
|---|---:|---:|---:|---:|---:|
| FP16 | 18/20 | 90% | 10/10 | 8/10 | — |
| Q8 | 14/20 | 70% | 9/10 | 5/10 | -20 pp |
| Q6 | 14/20 | 70% | 10/10 | 4/10 | -20 pp |
| Q4 | 14/20 | 70% | 8/10 | 6/10 | -20 pp |
| Q2 | 0/20 | 0% | 0/10 | 0/10 | -90 pp |

- Non-increasing, but not strictly decreasing: Q8, Q6 and Q4 tie at 70%.
- No quantized variant solved a turn FP16 missed.
- Q2 produced no usable math answers.

## Slide 5 — The follow-up turn is the weak spot

Use `figures/turn_accuracy.png` and, if time, `figures/paired_fp16.png`.

- FP16 drops 10/10 → 8/10 from turn 1 to turn 2.
- Q8 9/10 → 5/10; Q6 10/10 → 4/10; Q4 8/10 → 6/10.
- Paired vs FP16: each of Q8/Q6/Q4 keeps 14 of FP16's 18 correct turns, loses
  exactly 4 and gains 0.
- Q6 is the warning: perfect first turns, weakest follow-ups.
- Not all follow-up failures are propagation: FP16's two turn-2 misses came
  after correct first answers; Q4 recovered one follow-up after a wrong first
  answer.

## Slide 6 — One illustrative error: 117 turn 2

**Question:** How many integers satisfy `|x + 10| < 5`?

**Key:** `-15 < x < -5` → integers −14…−6 → **9**.

- Every working model found the range correctly.
- Every working model then counted **4 or 5** integers.
- Example: one response lists `-14, -13, -12, -11` and answers 4.
- This is a counting slip, not a precision effect: FP16 makes it too.

Optional second example for questions: 115 turn 2 ($100 vs $50 vs $76) or
111 turn 2 (FP16 correct 5π; Q8/Q6/Q4 computed 5π/2). The latter is useful
because it shows the larger budget fixed truncation but not the mathematics.

## Slide 7 — Takeaway and limitation

- FP16 is the accuracy reference (**90%**).
- Q8/Q6/Q4 tie at **70%**; Q4 is the best storage compromise among them
  (~3.2× smaller than FP16) but carries the same 20-point accuracy cost.
- Q2 is unusable for math in this setup.
- Follow-up turns are consistently harder; quantization never gained a turn.
- **Limitation:** 10 conversations, dependent turns, one pass, one model
  family — not statistical evidence that Q4 equals Q6 in general, and no
  speed/memory claims here.
- Handoff: “Person 2 will explain what quantization is doing under the hood and
  cover the coding results.”

## Spoken script (~400 words, 3 minutes)

> Quantization is one of the easiest ways to make a local model smaller. The
> question I am asking is what that costs on math. We took Qwen2.5 3B Instruct —
> the same instruction-tuned model — and compared five Ollama weight precisions:
> FP16 at six point two gigabytes, Q8, Q6, Q4, and Q2 at one point three. The
> hypothesis is straightforward: less precision should mean less storage and
> memory, possibly faster inference, but accuracy need not decrease
> monotonically.
>
> To measure that, we used the math subset of MT-Bench — ten conversations,
> IDs 111 through 120, two turns each. That is twenty scored turns per model
> and one hundred responses across the five conditions. Each conversation
> starts empty. Turn two receives the model’s actual turn-one answer, not the
> reference answer, so it measures end-to-end behavior including error
> propagation. The references were never sent to a model. Settings were fixed:
> temperature zero, seed forty-two, an 8192-token context, a 4096-token output
> limit, all layers on the GPU, one model loaded at a time. The larger output
> budget follows a preliminary 1024-token pilot that cut off long derivations;
> it is not a separate comparison study. Grading is binary per turn against a
> frozen answer key, blind to the model tag, and is currently a provisional
> first pass pending review. One turn is five percentage points.
>
> Here is what happened. FP16 solved eighteen of twenty turns, ninety percent.
> Q8, Q6 and Q4 each solved fourteen, seventy percent — a twenty-point drop.
> Q2 produced no valid math answers at all. Two things to notice: the loss is
> not gradual, and no quantized variant solved a turn that FP16 missed. Each of
> Q8, Q6 and Q4 keeps fourteen of FP16’s eighteen correct turns, loses four, and
> gains zero. The ordering is non-increasing, but it is not strictly decreasing,
> because the three intermediate formats tie.
>
> The follow-up turn is where it shows. FP16 drops from ten of ten first turns
> to eight of ten. Q8 goes nine to five; Q6 goes ten to four; Q4 goes eight to
> six. Q6 is the clearest warning: perfect first turns, then the weakest
> follow-ups. But not every follow-up miss is propagation — FP16’s two misses
> came after correct first answers.
>
> One error that repeats: question 117 turn two. Every working model solved the
> inequality correctly — x between negative fifteen and negative five — and then
> counted four or five integers instead of nine. That is a counting slip, not a
> bit-width problem; FP16 makes it too.
>
> The larger budget did change one thing. Question 111 turn two used to be
> truncated; now FP16 completes it and correctly answers five pi. Q8, Q6 and Q4
> also complete it, but compute five pi over two. So the budget fixed the
> cutoff, not the quantization-sensitive geometry error.
>
> So the accuracy result: FP16 is the reference. Q4 is the best storage
> compromise among the tied variants, about three point two times smaller than
> FP16 for the same seventy percent as Q8 and Q6, but with a twenty-point
> accuracy cost. Q2 is unusable for math here.
>
> The limitation is sample size: ten conversations, dependent turns, one pass,
> one model family. I am not claiming statistical significance. Person 2 will
> explain what quantization is doing under the hood and cover the coding
> results.

## If you only have 2 minutes

Keep slides 1–4 and 7, drop the 117 error to one sentence (“even the working
models miss follow-ups and make counting slips”), and hand off.

## Q&A backup

- **Why do Q8/Q6/Q4 tie?** Twenty dependent turns, one pass, 5 pp per turn. Not
  evidence of equality; a larger held-out set is the next step.
- **Why is Q2 zero?** All 20 turns were aborted by Ollama’s hardcoded
  token-repeat guard. No valid final answer, so the rubric scores 0. This is
  degeneration, not a fair test of Q2’s reasoning.
- **Why $100 for 115 turn 2?** The upstream reference counts all 50 boardings
  (38 + 4 + 8) at $2 → $100. The $50 reading (25 riders at the third stop) is
  documented as ambiguous. Accepting it would move Q4 and Q6 to 15/20, break
  the three-way tie and put them above Q8; FP16 would still lead at 18/20.
- **Why not the official MT-Bench judge?** The math turns have checkable
  answers, so we use a frozen binary key rather than a second LLM judge. This
  is a math-only adaptation, not an official MT-Bench score.
- **Does FP16 fit at 8192?** Yes, but tightly: about 7.24 of 8 GiB, leaving
  roughly 0.5 GiB with the desktop running. All layers were on the GPU; no CPU
  offloading.
- **What about the 4096 output limit?** No non-Q2 response hit it, and no
  response came near the 8192 context limit. The old 111.2 truncation is gone.
- **What about speed and memory?** Separate team experiments; this section is
  accuracy only. Q4 is ~3.2× smaller than FP16 by nominal weight size, not
  measured VRAM.
- **Single grader?** The current pass is provisional and AI-assisted; author
  review is pending. Borderline cases are documented in `scores.csv`.

## Rehearsal checklist

- [ ] Open the accuracy chart and turn chart full-screen; know which is which.
- [ ] Say the headline in one sentence before the table: “FP16 90%, Q8/Q6/Q4
      70%, Q2 0.”
- [ ] Do not say “Q4 is more accurate than Q6”; they tie.
- [ ] Do not claim statistical significance or speed/memory results.
- [ ] Say “provisional grading” if the review has not happened yet.
- [ ] Time the script; target 2:50–3:05.
- [ ] End on the handoff line so Person 2 can start.
