# LLM Quantization: Accuracy and Efficiency

A four-person investigation of how quantization affects **Qwen2.5-3B-Instruct**, running locally through **Ollama and Python**.

**Status:** Speed (Micah), code correctness (Kevin), and math accuracy (Andrew) experiments complete. The math grading is a first pass that Andrew is still reviewing. The resource experiment (Elizabeth) is pending.

**[Speed comparison](results/speed/README.md) · [PDF report](results/speed/Micah-Speed-Report.pdf) · [Measurements](results/speed/measurements.csv) · [Coding results](experiments/coding/README.md)**

**Presentation:** Video link pending. Add the final 10–15-minute recording here before submission.

## 1. Purpose and background

How do lower-precision model weights affect math accuracy, code correctness, generation speed, memory use, and storage? We will compare five variants of the same checkpoint and identify useful accuracy–efficiency trade-offs on our hardware.

Quantization represents weights with fewer bits. It reduces weight storage, but its effects on accuracy and speed depend on the quantization method, runtime, and hardware. Connections to the course include model representation, inference, evaluation design, and deployment constraints. Expand the background review using [sources and citations](docs/sources.md).

## 2. Methods

| Condition | Weight representation | Speed test on RTX 5070 Ti |
| --- | --- | --- |
| FP16 | 16-bit floating point | 240 of 240 returned |
| Q8_0 | 8-bit quantization | 240 of 240 returned |
| Q6_K | 6-bit K-quantization | 240 of 240 returned |
| Q4_K_M | Mixed quantization using predominantly 4-bit weights | 240 of 240 returned |
| Q2_K | 2-bit K-quantization | 135 of 240 returned |

**Quantization background.** Quantization means storing the model's numbers with fewer bits so the model takes up less space, kind of like saving a photo at a lower quality. All five versions were shrunk ahead of time and saved in a file type called GGUF, which Ollama runs. Q8 uses a simple method, while Q6, Q4, and Q2 use a newer method that keeps some of the most important parts of the model more accurate. Using fewer bits makes the model smaller and usually faster, but it also adds more rounding error. Earlier research found that 8 bits is almost as good as the original, around 4 bits loses a little quality, and 2 to 3 bits gets much worse. The full explanation and sources are in [docs/quantization-theory.md](docs/quantization-theory.md).

Exact Ollama tags, published manifest/model-layer hashes, and source links are recorded in [configs/models.json](configs/models.json). All five are Qwen2.5 3B Instruct variants with matching registry template/system/license layers; the speed runner checks installed digests and model metadata. The upstream checkpoint revision and conversion-tool version are not established by the registry. Effective bits per weight include metadata and may differ from the label. Do not treat `ollama pull qwen2.5:3b` as downloading all five variants.

## 3. Evaluation

| Owner | Investigation | Evaluation plan |
| --- | --- | --- |
| Andrew | Math | The 10 MT-Bench math conversations (20 questions), each answer graded right or wrong against a fixed answer key (results in section 4.1) |
| Kevin | Coding | HumanEval (164 coding problems with tests), percent of problems solved, and a comparison against FP16 on each problem ([details](experiments/coding/README.md)) |
| Micah | Speed | All 80 MT-Bench first-turn prompts, three repetitions per condition |
| Elizabeth | Resources | Model file size, inference RAM and GPU memory; coordinate prompts with Micah |

Every experiment must reuse its selected questions across all five variants. The team can use different datasets for different tasks. MT-Bench has only 10 math and 10 coding questions; GSM8K and HumanEval are possible supplements. Dataset choices must be fixed before collecting final results.

Micah timed **80 prompts × 5 versions × 3 repetitions = 1,200 scheduled requests** on one RTX 5070 Ti. The benchmark used first-turn MT-Bench prompts as a timing workload. We tracked token generation rate, client request time, output length and completion. The 40-request pilot and warm-ups are separate.

See the [shared protocol](docs/experiment-protocol.md) before collecting results.

## Setup

Install Python 3.10+, Git, and [Ollama](https://ollama.com/download). GPU measurements run on the team's own computers; this repository does not provision a GPU.

```bash
git clone https://github.com/Micah-vandy/LLM-Quantization.git
cd LLM-Quantization
python -m venv .venv
```

Activate the environment in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```bash
source .venv/bin/activate
```

Then install the starting dependencies:

```bash
python -m pip install -r requirements.txt
```

For new experiments, save the installed versions with `python -m pip freeze > results/python-environment.txt` and record the Ollama version. The [speed run metadata](results/speed/run.json) lists the versions used for the published measurements.

## Data and execution status

The repository includes [80 first-turn prompts](data/mt_bench_first_turn.jsonl), the unchanged upstream question file, and a provenance manifest with the source commit and SHA-256 hashes. To reproduce the extraction:

```bash
python scripts/prepare_prompts.py
```

This command uses Python's standard library and downloads from a fixed FastChat commit. It does not run a model.

### Reproduce the speed figures from the saved results

After installing the dependencies, run this command from the repository root. It works without a GPU or Ollama and writes to a new directory.

```bash
python experiments/speed/reproduce.py --output build/speed
```

See the [report and data guide](results/speed/README.md#reproduce-the-figures) for definitions and file links.

### Run Micah's speed experiment

Follow the [laptop setup and full protocol](experiments/speed/README.md), then use these commands with your virtual environment's Python:

```bash
python experiments/speed/run_local.py --pull
python experiments/speed/run_local.py --full
```

The first command downloads the five models and runs a 40-request pilot with automatic graphs. Review that pilot before the second command, which runs all 1,200 measured requests and generates tables, four figures, and a Markdown results report in `results/speed/full-TIMESTAMP/analysis/`. Add `--notes` to record laptop power/performance mode. Measurements run on the computer executing the command; these scripts do not remotely access a laptop from a cloud workspace.

Software validation:

```bash
python -m unittest discover -s experiments/speed -p "test_*.py" -v
```

These tests use synthetic responses to validate software behavior, not to measure model performance. The other experiment folders still contain plans awaiting their owners' implementations.

## 4. Results

Put measured records in [results/](results/README.md) and plots in [figures/](figures/README.md). Report variability, sample counts, and failures.

### 4.1 Math accuracy

This test used the 10 math conversations from MT-Bench. Each conversation has a first question and a follow-up question that builds on the model's own first answer, which gives 20 questions per version. Each answer was graded as right or wrong against a fixed answer key, and an answer only counted if the final answer was correct. The grader did not know which version wrote each answer. Answers could be up to 4096 tokens long with randomness turned off. Everything was run on an NVIDIA RTX 5060 with 8 GB of memory using Ollama 0.40.21, and all five versions ran fully on the GPU. The grading is a first pass done with AI help and is still being reviewed by Andrew.

![Math accuracy by version](andy-math/math/figures/accuracy_by_model.png)

| Version | File size | Correct out of 20 | Accuracy | First question | Follow-up question | Both right (out of 10) | Change from FP16 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 18 | 90% | 10/10 | 8/10 | 8 | Baseline |
| Q8_0 | 3.3 GB | 14 | 70% | 9/10 | 5/10 | 5 | −20 points |
| Q6_K | 2.5 GB | 14 | 70% | 10/10 | 4/10 | 4 | −20 points |
| Q4_K_M | 1.9 GB | 14 | 70% | 8/10 | 6/10 | 5 | −20 points |
| Q2_K | 1.3 GB | 0 | 0% | 0/10 | 0/10 | 0 | −90 points |

Across all five versions, 60 out of 100 answers were correct.

![First question compared to follow-up question](andy-math/math/figures/turn_accuracy.png)

**Compared to FP16 question by question**

| Version | Both right | Only FP16 right | Only this version right | Both wrong |
| --- | --- | --- | --- | --- |
| Q8_0 | 14 | 4 | 0 | 2 |
| Q6_K | 14 | 4 | 0 | 2 |
| Q4_K_M | 14 | 4 | 0 | 2 |
| Q2_K | 0 | 18 | 0 | 2 |

![Paired results compared to FP16](andy-math/math/figures/paired_fp16.png)

**How the follow-up depended on the first answer**

| Version | First right, follow-up right | First right, follow-up wrong | First wrong, follow-up right | Both wrong |
| --- | --- | --- | --- | --- |
| FP16 | 8 | 2 | 0 | 0 |
| Q8_0 | 5 | 4 | 0 | 1 |
| Q6_K | 4 | 6 | 0 | 0 |
| Q4_K_M | 5 | 3 | 1 | 1 |
| Q2_K | 0 | 0 | 0 | 10 |

**Types of mistakes (wrong answers only)**

| Version | Arithmetic | Algebra or logic | Carried over from first answer | Incomplete | Unclear question |
| --- | --- | --- | --- | --- | --- |
| FP16 | 1 | 0 | 1 | 0 | 0 |
| Q8_0 | 1 | 4 | 1 | 0 | 0 |
| Q6_K | 1 | 4 | 0 | 0 | 1 |
| Q4_K_M | 2 | 3 | 0 | 0 | 1 |
| Q2_K | 0 | 0 | 0 | 20 | 0 |

**Where the mistakes happened**

- **Question 111 follow-up (circle around a triangle)** FP16 got 5π. Q8, Q6, and Q4 all got 5π/2 because they used the wrong radius, and Q2 was stopped.
- **Question 115 follow-up (bus fare)** No working version got the answer key's $100. Q4 and Q6 answered $50, and FP16 and Q8 answered $76.
- **Question 117 follow-up (counting whole numbers)** Every working version found the right range of −15 < x < −5 but counted 4 or 5 numbers instead of 9.
- **Question 114 follow-up (dice)** FP16 answered 1, while Q8 gave 17/18, Q6 gave 5/6, and Q4 gave 1/4.
- **Question 113 follow-up (probability)** FP16 and Q4 answered 0, while Q8 gave 19/45 and Q6 gave 23%.
- **Other single mistakes** Q8 missed question 114's first part (17/18 instead of 35/36), Q4 missed question 115's first part (25 instead of 38), Q6 left question 116's follow-up unfinished, and Q4 missed question 120's first part (6 instead of 0).

![Each version's result on every question](andy-math/math/figures/correctness_heatmap.png)

**How the answers ended**

| Version | Finished normally | Hit the length limit | Stopped for repeating | Average length (tokens) | Longest (tokens) |
| --- | --- | --- | --- | --- | --- |
| FP16 | 20 | 0 | 0 | 361 | 1,163 |
| Q8_0 | 20 | 0 | 0 | 399 | 1,182 |
| Q6_K | 20 | 0 | 0 | 357 | 955 |
| Q4_K_M | 20 | 0 | 0 | 321 | 646 |
| Q2_K | 0 | 0 | 20 | 0 | 0 |

![Accuracy compared to file size](andy-math/math/figures/accuracy_vs_size.png)

The code, questions, answer key, raw answers, and grading sheets are kept in [andy-math/](andy-math/).

### 4.2 Code correctness

![HumanEval pass@1](figures/coding/pass_at_1.png)

| Version | File size | Problems solved | Likely range | Lost / gained compared to FP16 |
| --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 67.7% (111/164) | 60.2–74.4% | Baseline |
| Q8_0 | 3.3 GB | 69.5% (114/164) | 62.1–76.0% | 1 / 4 (p = 0.38) |
| Q6_K | 2.5 GB | 69.5% (114/164) | 62.1–76.0% | 6 / 9 (p = 0.61) |
| Q4_K_M | 1.9 GB | 67.1% (110/164) | 59.6–73.8% | 13 / 12 (p = 1.00) |
| Q2_K | 1.3 GB | 0.0% (0/164) | 0.0–2.3% | 111 / 0 (p < 0.001) |

Each model got one try per problem with randomness turned off and a length limit of 512 tokens. Everything was run on an Apple M1 Pro with 16 GB of memory using Ollama 0.34.3. The failure breakdown and run instructions are in [experiments/coding/README.md](experiments/coding/README.md).

### 4.3 Generation speed

On the 45 prompts where every version returned a response in all three repetitions, **Q4 generated tokens at 2.19 times the FP16 rate**. Mean client request time fell from 3.99 to 2.93 seconds, a 26.5% reduction.

![Mean generation speed on 45 common prompts and responses returned out of 240 per version](figures/speed/speed-and-completion.png)

| Version | Tokens/s | Mean speedup vs. FP16 | Mean request time | Responses returned |
| --- | ---: | ---: | ---: | ---: |
| FP16 | 114.95 | 1.00× | 3.99 s | 240/240 |
| Q8 | 180.45 | 1.57× | 3.30 s | 240/240 |
| Q6 | 216.32 | 1.88× | 3.12 s | 240/240 |
| **Q4** | **252.28** | **2.19×** | **2.93 s** | **240/240** |
| Q2 | 282.96 | 2.47× | 3.00 s | 135/240 |

Timing uses 135 responses per version. Completion includes every scheduled request. We averaged the three repetitions within each prompt, then averaged the paired speed ratios against FP16. Error bars show 95% intervals from 2,000 bootstrap samples of prompts.

[Full analysis](results/speed/README.md) · [PDF](results/speed/Micah-Speed-Report.pdf) · [Comparison tables](results/speed/comparisons.csv) · [Completion rates](results/speed/completion.csv) · [Run metadata](results/speed/run.json)

### 4.4 RAM, GPU memory, and storage

Pending.

## 5. Discussion

### 5.1 Math

FP16 was the most accurate version, and none of the shrunken versions beat it on any question. Accuracy never went up as the model got smaller, but it also did not drop step by step. Q8, Q6, and Q4 tied at 14 out of 20, and each one missed the same 4 questions that FP16 got right. With only 20 questions, one question is worth 5 points, so this test cannot tell Q8, Q6, and Q4 apart. Because they tie, Q4 is the most attractive of the three since it is about 3 times smaller than FP16 and almost 2 times smaller than Q8.

Follow-up questions were harder for every version. Q6 got all 10 first questions right but missed 6 of the follow-ups. Not every follow-up miss came from a wrong first answer though. FP16 missed two follow-ups after getting the first part right, and Q4 got one follow-up right after getting the first part wrong. So the drop is not only caused by mistakes carrying over.

The bus fare follow-up (question 115) can be read two ways. The answer key says $100, which counts everyone who got on the bus, but $50 is also a reasonable answer if you only count the riders going to the third stop. If $50 were accepted, Q6 and Q4 would each rise to 15 out of 20, Q8 would stay at 14, and FP16 would stay first at 18. That would break the three-way tie.

An early test that only allowed 1024 tokens cut off some long answers, including FP16's answer to question 111. Raising the limit to 4096 let FP16 finish and get it right, while Q8, Q6, and Q4 finished but still got it wrong. Q2 never gave a usable answer, since Ollama stopped all 20 of its answers because it kept repeating digits and symbols. This matches the broken Q2 file seen in the coding and speed tests.

### 5.2 Code

Shrinking the model all the way down to Q4 did not make it any worse at coding. Q8, Q6, and Q4 all scored within about 2 points of the original, and none of those differences were big enough to be more than random chance. Q4 got the same score while being less than a third of the size. Getting the same score does not mean the models act exactly the same though, since Q4 missed 13 problems that FP16 solved and solved 12 that FP16 missed. Q2 failed completely and scored 0%, writing repeated numbers like "4333333" instead of code. This same file also failed on simple questions that had nothing to do with code, while Qwen's official Q2 file answered normally. Micah saw the same thing on a different computer with a newer version of Ollama, where Q2 also wrote repeated digits. Because of this, the Q2 result is most likely caused by a broken file and not by the real effect of shrinking to 2 bits.

### 5.3 Speed

Q2 generated tokens fastest, yet only **56.25%** of its requests returned a response. The same 35 prompts hit Ollama’s repeat limit in all three repetitions, even after a retry. Every Q2 response that came back reached the 256-token cap. For example, when asked to draft an email, [Q2 produced repeated digits](results/speed/README.md#what-q2-returned-on-an-email-task). A returned response can still be unusable.

Excluding those 35 prompts changed the mix of tasks, especially coding and extraction. We therefore repeated the analysis on all 80 prompts for the four versions with complete coverage. Q4 generated tokens faster than FP16 on all 80 and finished sooner on 79. It saved **1.01 seconds per request** on average (95% paired interval of 0.91–1.10 seconds).

![Average time saved relative to FP16 across all 80 prompts, with paired 95% intervals](figures/speed/latency-savings.png)

### 5.4 Resources

Pending.

### 5.5 Combined trade-offs

Pending.

## 6. Limitations and conclusions

### Per-experiment limitations

- **Math** There were only 10 conversations and 20 questions per version, and the two questions in each conversation depend on each other. One question changes the score by 5 points, so no significance test was run. The grading is still a first pass done with AI help by one grader. The scoring is a simple right or wrong check and not the official MT-Bench score. The bus fare question has two reasonable answers. MT-Bench is public, so Qwen may have seen these questions in training. Everything was run on one computer.
- **Code** Each model only got one try per problem, so each score could be off by about 7 points. Qwen may have seen these problems during training. The code is pulled out of each answer automatically, the Q2 file is most likely broken, the versions use slightly different shrinking methods, and everything was run on one laptop.
- **Speed** **Q4 offered the best combination of speed and completion on this machine.** That conclusion applies to warm, single-request inference with Qwen2.5-3B-Instruct, Ollama 0.40.22 and a 256-token output limit. Timing excludes failed attempts and recovery. A different GPU, model conversion, runtime or output length could change the ranking. The experiment cannot isolate the cause of Q2’s failures. The team’s overall recommendation also depends on Andrew’s math accuracy, Kevin’s code correctness and Elizabeth’s resource measurements.
- **Resources** Pending.

### Shared limitations

One model family and size, limited tasks, hardware dependence, benchmark familiarity, mixed quantization schemes, and a fixed output cap. First-turn timing does not establish multi-turn conversation quality or long-context performance.

### Conclusions and next steps

Pending. Conclusions must follow the observed evidence.

## Repository guide

- [CONTRIBUTIONS.md](CONTRIBUTIONS.md): ownership and completed-work log.
- [configs/](configs/models.json): exact model records and shared settings.
- [data/](data/README.md): prompts and provenance.
- [experiments/](experiments/speed/README.md): four experiment folders.
- [docs/sources.md](docs/sources.md): sources, licenses, and citations.
- [docs/presentation.md](docs/presentation.md): presentation and submission checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md): team Git workflow.

Model weights are excluded from Git. Third-party assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The team has not yet selected a license for its original code.

## Team and roles

| Member | Experiment | Other responsibility | What they did |
| --- | --- | --- | --- |
| Andrew | Math accuracy | Introduction and background research | Tested all five versions on the 10 MT-Bench math conversations, graded the answers against a fixed answer key, and wrote the math results, charts, report, and presentation section ([andy-math/](andy-math/)) |
| Kevin | Code correctness | Quantization theory and technical citations | Tested all five versions on the 164 HumanEval coding problems, ran each answer against its tests, found that Ollama's Q2 file is broken, wrote the quantization theory section ([docs/quantization-theory.md](docs/quantization-theory.md)), and organized the README's results by experiment ([experiments/coding/](experiments/coding/README.md)) |
| Micah | Generation speed | Repository organization and setup instructions | Set up the repository and shared prompts, timed 1,200 requests across all five versions, and wrote the speed report, charts, and run instructions ([experiments/speed/](experiments/speed/README.md)) |
| Elizabeth | RAM, GPU memory, and storage | Sources, licenses, and presentation organization | Measures how much RAM, GPU memory, and storage each of the five versions needs |

The full dated log of who did what is in [CONTRIBUTIONS.md](CONTRIBUTIONS.md).
