# Math accuracy

This experiment tests how well each version of Qwen2.5-3B-Instruct solves math problems, including follow-up questions that build on the model's own first answer. All five versions answered the same 20 questions, for 100 graded answers in total.

## Method

**Questions.** The test uses the 10 math conversations from MT-Bench (question IDs 111–120), taken from FastChat commit `b494d0c6b4e7935f1764f8439e75da3e66beccc7`. Each conversation has a first question and a follow-up question, which gives 20 questions per version. The questions and the answer key are stored in [data/math_questions.json](../../data/math_questions.json).

**Answer key.** Every question was solved independently before grading, and the key lists the accepted equivalent forms of each answer (for example 19%, 0.19 and 19/100). Only the question text is ever sent to a model.

**Conversations.** Each conversation starts empty. The follow-up question is sent after the model's own first answer, not the answer key, so a wrong first answer can carry into the follow-up.

**Settings.** Every version used the system message "Solve the mathematical problem and clearly state your final answer.", temperature 0, seed 42, an 8,192-token context, a limit of 4,096 output tokens, and all layers on the GPU (`num_gpu` 99). One model was loaded at a time. The output limit is 4,096 tokens because a 1,024-token limit cut off some long answers in early testing.

**Computer.** The run used Arch Linux, an AMD Ryzen 5 5500, 16 GB of RAM, an NVIDIA RTX 5060 with 8 GB of memory (driver 620.85.02), and Ollama 0.40.21. FP16 at an 8,192-token context nearly filled the card's memory, so 8,192 was the largest context all five versions could share. Ollama reported every version fully on the GPU.

**Grading.** Each answer scored 1 if its final answer was correct in any accepted form and 0 otherwise. A correct intermediate step with a wrong final answer scored 0. The answers were graded from a shuffled sheet without version names, so the grader did not know which version wrote each answer. Each wrong answer was sorted into one error type: arithmetic, algebra or logic, misuse of the first answer, incomplete, or unclear question. Q2 answers that Ollama stopped for repetition count as wrong (incomplete).

**Measures.** The analysis reports accuracy out of 20, first-question and follow-up accuracy out of 10 each, the number of conversations with both answers right, the change from FP16 in percentage points, a question-by-question comparison with FP16, error types, and how each answer ended. With 20 related questions per version, the results are descriptive and no significance test was run.

## How to run

The math experiment uses its own Python 3.13 environment managed by [uv](https://docs.astral.sh/uv/). From the repository root:

```bash
cd experiments/math
uv sync
uv run pytest -q
```

Rebuild the tables, figures and validation check from the saved answers and grades. This needs no GPU or Ollama and writes to a new `build/math/` folder:

```bash
uv run python grade.py join --out ../../build/math/scores.csv
uv run python analyze.py --run-id math-20261212 --results-dir ../../build/math --figures-dir ../../build/math/figures
uv run python validate_run.py --run-id math-20261212 --out ../../build/math/validation.json
```

To collect a new set of answers, start Ollama, install the five models (`python experiments/speed/setup_models.py --pull` from the repository root), and run:

```bash
uv run python run_benchmark.py --model qwen2.5:3b-instruct-q4_K_M --limit 1 --results-dir ../../build/math-check
uv run python run_benchmark.py --run-id NEW_RUN_ID --results-dir ../../build/math-new
uv run python grade.py export --run-id NEW_RUN_ID --raw ../../build/math-new/raw_responses.jsonl --sheet ../../build/math-new/grading_sheet.json --map ../../build/math-new/grading_map.json
```

The first command runs one conversation as a quick check. The runner unloads each model before loading the next, and running it again with the same `--run-id` resumes without repeating answers. Grade each answer in the exported sheet (`correct`, `error_category` and `grader_notes`), then run `grade.py join` with the same file paths to write the scores.

## Results

![Math accuracy by version](../../figures/math/accuracy_by_model.png)

| Version | Correct out of 20 | Accuracy | First question | Follow-up question | Both right (out of 10) | Change from FP16 |
| --- | --- | --- | --- | --- | --- | --- |
| FP16 | 18 | 90% | 10/10 | 8/10 | 8 | Baseline |
| Q8_0 | 14 | 70% | 9/10 | 5/10 | 5 | −20 points |
| Q6_K | 14 | 70% | 10/10 | 4/10 | 4 | −20 points |
| Q4_K_M | 14 | 70% | 8/10 | 6/10 | 5 | −20 points |
| Q2_K | 0 | 0% | 0/10 | 0/10 | 0 | −90 points |

Across all five versions, 60 of the 100 answers were correct. One question is worth 5 points of the 20-question score and 10 points of the first-question or follow-up score.

![First question compared to follow-up question](../../figures/math/turn_accuracy.png)

**Compared with FP16, question by question**

| Version | Both right | Only FP16 right | Only this version right | Both wrong |
| --- | --- | --- | --- | --- |
| Q8_0 | 14 | 4 | 0 | 2 |
| Q6_K | 14 | 4 | 0 | 2 |
| Q4_K_M | 14 | 4 | 0 | 2 |
| Q2_K | 0 | 18 | 0 | 2 |

![Paired results compared to FP16](../../figures/math/paired_fp16.png)

**How the follow-up depended on the first answer**

| Version | First right, follow-up right | First right, follow-up wrong | First wrong, follow-up right | Both wrong |
| --- | --- | --- | --- | --- |
| FP16 | 8 | 2 | 0 | 0 |
| Q8_0 | 5 | 4 | 0 | 1 |
| Q6_K | 4 | 6 | 0 | 0 |
| Q4_K_M | 5 | 3 | 1 | 1 |
| Q2_K | 0 | 0 | 0 | 10 |

**Types of mistakes (wrong answers only)**

| Version | Arithmetic | Algebra or logic | Misused the first answer | Incomplete | Unclear question |
| --- | --- | --- | --- | --- | --- |
| FP16 | 1 | 0 | 1 | 0 | 0 |
| Q8_0 | 1 | 4 | 1 | 0 | 0 |
| Q6_K | 1 | 4 | 0 | 0 | 1 |
| Q4_K_M | 2 | 3 | 0 | 0 | 1 |
| Q2_K | 0 | 0 | 0 | 20 | 0 |

**Where the mistakes happened**

- **Question 111 follow-up (circle around a triangle).** FP16 answered 5π. Q8, Q6 and Q4 all answered 5π/2 because they used the wrong radius (√10/2 instead of √5).
- **Question 115 follow-up (bus fare).** No working version gave the answer key's $100. Q4 and Q6 answered $50, and FP16 and Q8 answered $76, counting only the 38 riders from their first answer.
- **Question 117 follow-up (counting whole numbers).** Every working version found the right range, −15 < x < −5, but counted 4 or 5 numbers instead of 9.
- **Question 114 follow-up (dice).** FP16 answered 1, while Q8 gave 17/18, Q6 gave 5/6 and Q4 gave 1/4.
- **Question 113 follow-up (probability).** FP16 and Q4 answered 0, while Q8 gave 19/45 and Q6 gave 23%.
- **Other single mistakes.** Q8 missed question 114's first part (17/18 instead of 35/36), Q4 missed question 115's first part (25 instead of 38), Q6 gave question 116's follow-up in terms of z instead of y, and Q4 missed question 120's first part (6 instead of 0).
- **Q2.** Ollama stopped all 20 Q2 answers with its token repeat limit, so no text came back.

![Each version's result on every question](../../figures/math/correctness_heatmap.png)

**How the answers ended**

| Version | Finished normally | Hit the length limit | Stopped for repeating | Average length (tokens) | Longest (tokens) |
| --- | --- | --- | --- | --- | --- |
| FP16 | 20 | 0 | 0 | 361 | 1,163 |
| Q8_0 | 20 | 0 | 0 | 399 | 1,182 |
| Q6_K | 20 | 0 | 0 | 357 | 955 |
| Q4_K_M | 20 | 0 | 0 | 321 | 646 |
| Q2_K | 0 | 0 | 20 | 0 | 0 |

The longest prompt (496 tokens) plus the longest answer (1,182 tokens) is well inside the 8,192-token context.

![Accuracy compared to file size](../../figures/math/accuracy_vs_size.png)

## Discussion

FP16 was the most accurate version, and no quantized version answered a question correctly that FP16 missed. Accuracy never rose as the model became smaller, but it also did not fall step by step. Q8, Q6 and Q4 tied at 14 of 20, and each missed 4 questions that FP16 answered correctly, but not the same 4: only the follow-ups to questions 111 and 114 were missed by all three. With only 20 questions, one question is worth 5 points, so this test cannot tell Q8, Q6 and Q4 apart. Because they tie, Q4 is the most practical of the three: its file is less than a third the size of FP16's and about 60% the size of Q8's.

Follow-up questions were harder for every working version. Q6 answered all 10 first questions correctly but missed 6 follow-ups. Not every follow-up miss came from a wrong first answer: FP16 missed two follow-ups after answering the first part correctly, and Q4 answered one follow-up correctly after missing the first part. The drop is therefore not only caused by mistakes carrying over.

The bus fare follow-up (question 115) has two reasonable readings. The answer key's $100 counts everyone who got on the bus, while $50 counts only the riders going to the third stop. If $50 were accepted, Q6 and Q4 would each rise to 15 of 20, Q8 would stay at 14, and FP16 would stay first at 18. That would break the three-way tie.

The 4,096-token limit mattered for question 111: with room to finish, FP16 answered it correctly, while Q8, Q6 and Q4 finished but used the wrong radius. Q2 never gave a usable answer. The same Ollama Q2 file also produced repeated digits in the coding, speed and memory tests, so its result most likely reflects a broken file rather than the real effect of 2-bit weights.

## Limitations

- There are only 10 conversations and 20 questions per version, and the two questions in each conversation depend on each other. One question changes the score by 5 points, so no significance test was run.
- One person checked every grade. The scoring is a simple right-or-wrong check, not the official MT-Bench score.
- The bus fare question has two reasonable answers, and the choice changes the ranking of Q8, Q6 and Q4.
- Each question was answered once per version. Temperature 0 and a fixed seed reduce variation, but another Ollama version or GPU could give different text.
- MT-Bench is public, so Qwen may have seen these questions in training.
- The quantized versions differ in method as well as bit width (Q8 uses a simple method, while Q6, Q4 and Q2 use llama.cpp's K-quant method), and all results come from one computer.

## Files

| File | Contents |
| --- | --- |
| [results/math/raw_responses.jsonl](../../results/math/raw_responses.jsonl) | All 100 answers with token counts, timing and stop reason |
| [results/math/failures.jsonl](../../results/math/failures.jsonl) | Connection and server failures (none in this run; Q2's stopped answers are saved with the other answers) |
| [results/math/environment.json](../../results/math/environment.json) | Computer, Ollama version, model hashes and settings |
| [results/math/grading_sheet.json](../../results/math/grading_sheet.json) | Shuffled answers without version names, with the answer key and the grades |
| [results/math/grading_map.json](../../results/math/grading_map.json) | Links each shuffled answer back to its version |
| [results/math/scores.csv](../../results/math/scores.csv) | One grade per answer, with notes |
| [results/math/summary.csv](../../results/math/summary.csv) | Accuracy per version |
| [results/math/paired_fp16.csv](../../results/math/paired_fp16.csv) | Each version compared with FP16 on the same questions |
| [results/math/turn2_conditional.csv](../../results/math/turn2_conditional.csv) | Follow-up results split by whether the first answer was right |
| [results/math/error_categories.csv](../../results/math/error_categories.csv) | Wrong answers by error type |
| [results/math/run_stats.csv](../../results/math/run_stats.csv) | How answers ended and their length in tokens |
| [results/math/question_level.csv](../../results/math/question_level.csv) | Correct answers per question |
| [results/math/validation.json](../../results/math/validation.json) | Output of `validate_run.py` (passed with no errors or warnings) |
| [figures/math/](../../figures/math/) | The five charts |
