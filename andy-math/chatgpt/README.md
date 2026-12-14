# ChatGPT discussion bundle — math accuracy experiment

This folder is a curated snapshot of the main artifacts from Person 1's
math-accuracy experiment for the DS 5690 final project. It is meant to be
uploaded to ChatGPT so you can discuss and understand the study without also
sending code, tests, virtual environments or presentation build files.

Everything here comes from final run `math-20261212` in
`~/Code/vanderbilt/GenAI/final`. The authoritative versions live in `math/`;
this is a convenience copy regenerated on 2026-12-12.

## The study in one paragraph

The experiment asks whether weight quantization changes mathematical
correctness. Five Ollama tags of the **same** instruction-tuned model,
Qwen2.5 3B Instruct, are compared: FP16 (baseline), Q8, Q6, Q4 and Q2. The
questions are the math subset of MT-Bench (IDs 111–120): 10 conversations with
two turns each, so 20 scored turns per model and 100 responses total. Each
conversation starts empty, and turn 2 receives the model's **actual turn-1
answer**, never the reference answer. Generation used temperature 0, seed 42,
an 8192-token context, a 4096-token output limit, and one loaded model at a
time. A human graded each final answer as correct or incorrect against a frozen
answer key, blind to the model tag.

**Grading status:** the 100 scores are a **provisional AI-assisted first pass**
against the frozen key. Every row is marked `PROVISIONAL`; author review is
pending. Do not describe these scores as human-verified.

## Headline result

| Condition | Correct / 20 | Overall | Turn 1 | Turn 2 | Both turns / 10 | vs FP16 |
|---|---:|---:|---:|---:|---:|---:|
| FP16 (baseline) | 18 | 90% | 10/10 | 8/10 | 8 | — |
| Q8 | 14 | 70% | 9/10 | 5/10 | 5 | −20 pp |
| Q6 | 14 | 70% | 10/10 | 4/10 | 4 | −20 pp |
| Q4 | 14 | 70% | 8/10 | 6/10 | 5 | −20 pp |
| Q2 | 0 | 0% | 0/10 | 0/10 | 0 | −90 pp |

Overall: **60/100 turns correct**. The ordering is non-increasing but not
strictly decreasing — Q8, Q6 and Q4 tie at 14/20 — and no quantized variant
solved a turn that FP16 missed. Follow-up turns are weaker for every working
model. Q2 produced no usable answers: all 20 turns were aborted by Ollama's
token-repeat guard.

## Read these first

| File | What it is |
|---|---|
| `01_Math_Accuracy_Report.pdf` | 21-page paper-style report: abstract, methods, results, discussion, limitations, full question list and appendices. **Start here if you only open one file.** |
| `02_RESULTS.md` | The shorter results write-up: headline table, observations, error analysis, conditional turn-2 table, limitations, reproduction commands. |
| `03_PRESENTATION.md` | The 3-minute presentation script, seven slide contents, a 2-minute cut and Q&A backup. |
| `04_DESIGN_team_protocol.md` | The full four-person team protocol. Sections 4–7 define the math experiment; the rest explains how it fits the group project. Optional context. |

## Data tables

| File | What it contains |
|---|---|
| `05_summary_by_model.csv` | Per-model attempted/missing counts, overall, turn-1, turn-2 and both-turn accuracy, and change from FP16. |
| `06_paired_vs_fp16.csv` | Paired outcomes for each variant versus FP16: both correct, only FP16, only variant, neither. |
| `07_error_categories.csv` | Counts of incorrect turns by category (arithmetic, algebra/logic, context carryover, incomplete answer, ambiguous answer). |
| `08_scores_by_turn.csv` | All 100 model-turn scores with the model tag, digest, error category and provisional grader note. |
| `09_responses_and_scores.csv` | All 100 rows with the question, reference answer, provisional score, grader note, completion status and the model's **full answer**. This is the file to use when asking "why did this particular turn fail?" |
| `10_math_questions_and_key.json` | The frozen dataset and answer key: 10 conversations, 20 turns, reference answers, accepted forms and grader notes. Only the `question` fields were ever sent to the model; answers and notes are grading material. |
| `11_config.json` | The model tags, system message and sampling settings used for the run. |
| `12_environment.json` | Host, CPU, RAM, GPU, driver, Ollama/CUDA/Python versions, each model's digest/size/details and `/api/ps` runtime placement. |

## Figures

| File | What it shows |
|---|---|
| `13_accuracy_by_model.png` | Overall accuracy for the five conditions. |
| `14_turn_accuracy.png` | Turn-1 versus turn-2 accuracy side by side. |
| `15_correctness_heatmap.png` | Per-turn correctness for every question and model. |
| `16_paired_fp16.png` | Paired outcome counts relative to FP16. |
| `17_accuracy_vs_size.png` | Accuracy versus nominal model file size, not measured VRAM. |

## How to upload

- **Minimal:** upload `01_Math_Accuracy_Report.pdf`. It is self-contained.
- **Full discussion:** upload the PDF plus `02_RESULTS.md`,
  `03_PRESENTATION.md`, `09_responses_and_scores.csv`,
  `05_summary_by_model.csv` and the five figures.
- **ChatGPT Project:** add the whole folder (about 1.4 MB). The report and
  Markdown files give the narrative; the CSVs let ChatGPT check individual
  turns instead of relying only on the summary.

`.docx`, `.odt`, the PPTX, the raw JSONL API log, the Python code and the tests
are deliberately not included. If you need the full raw API records, they are
in the repository at `math/results/raw_responses.jsonl`; the flattened
`09_responses_and_scores.csv` here contains every answer and score.

## Caveats worth keeping in mind

- **Small sample.** 10 conversations and 20 dependent turns per model. On the
  overall 20-turn score, one turn is 5 percentage points; turn-level
  percentages have a denominator of 10, so one turn there is 10 points. No
  significance test is claimed.
- **Provisional grading.** The 100 decisions are an AI-assisted first pass
  against the frozen key; author review is pending. A second independent grader
  was not used.
- **Q2's zero is not a clean measure of Q2's reasoning.** All 20 turns were
  aborted by Ollama's hardcoded token-repeat guard; there was no valid final
  answer to grade. The fair claim is "Q2 produced no usable math answers in
  this setup."
- **Question 115 turn 2 is genuinely ambiguous.** The key uses the upstream
  $100 reading (50 boardings at $2). The $50 reading (25 riders) is documented
  as ambiguous and scored 0. If $50 were accepted, Q6 and Q4 would each rise to
  15/20 (75%), breaking the three-way tie and moving above Q8; FP16 would
  remain first at 18/20.
- **Question 111 turn 2 is the output-budget result.** The larger 4096-token
  budget removed the old truncation: FP16 answered `5π` correctly in 1,163
  tokens. Q8, Q6 and Q4 also completed the turn but computed `5π/2`. The budget
  fixed the cutoff, not the quantization-sensitive geometry error.
- **No non-Q2 truncation.** No non-Q2 response hit the 4096-token output limit
  or came near the 8192-token context limit. The largest completion was 1,182
  tokens.
- **One pass, one model family.** Temperature 0 and a fixed seed reduce
  variation but do not guarantee identical output across backends or versions.
  Results do not generalize to other Qwen sizes, architectures or machines.
- **Accuracy only.** This repository does not measure speed or runtime memory;
  those are separate team experiments. Nominal file size is not measured VRAM.
  Q4 is the smallest of the tied variants (about 3.2× smaller than FP16 by
  nominal weight size), but the accuracy cost is the same as Q6 and Q8.

## Ready-to-paste first message

> I've attached the main files from my DS 5690 research project on quantization
> and math accuracy. Please act as a patient research-methods tutor. Start with
> `01_Math_Accuracy_Report.pdf` and give me a 5-minute walkthrough of the
> research question, design, headline result, and the three biggest
> limitations. Then wait for my questions, and do not invent numbers that are
> not in the files.

## Good questions to ask ChatGPT

1. Explain this experiment to me like I am new to quantization. What is being
   held constant, and what is actually changing?
2. Why is the result called "non-increasing with ties" rather than "strictly
   decreasing"? What would a strictly decreasing result have looked like?
3. Why do Q8, Q6 and Q4 all tie at 14/20? Is that evidence they are equally
   accurate, or a sample-size artifact?
4. Walk me through question 117 turn 2. Every working model got the inequality
   right and then counted 4 or 5 instead of 9. What does that tell us?
5. Explain what happened on question 111 turn 2 and why the larger output
   budget did not fix the quantized models' answers.
6. How should I explain Q2's 0/20 without overclaiming that Q2 is "bad at
   math"?
7. What is the strongest criticism a grader could make of this study, and how
   should I answer it?
8. Explain the 115 turn 2 ambiguity and the $50 sensitivity in plain language.
   What should I say if someone asks?
9. What claims can I make from these data, and what claims should I avoid?
10. Help me turn the 3-minute script into a 60-second explanation and a
    30-second answer for Q&A.

## Provenance

Copied from `~/Code/vanderbilt/GenAI/final` after final run
`math-20261212` on 2026-12-12. The derived tables `08_scores_by_turn.csv` and
`09_responses_and_scores.csv` were generated from `math/results/scores.csv`,
`math/results/raw_responses.jsonl`, `math/results/environment.json` and
`math/data/math_questions.json`; no scores or answers were changed. The
figures and report are the regenerated artifacts. Image links in the copied
Markdown files point to the flat figure filenames. The 100 scores are
provisional and awaiting author review.
