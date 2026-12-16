# LLM Quantization: Accuracy and Efficiency

A four-person comparison of five versions of **Qwen2.5-3B-Instruct**, from the original 16-bit model down to 2-bit quantization, run locally through **Ollama and Python**: how much accuracy each version keeps on math and coding, and how much speed, memory, and storage it saves.

**Presentation video:** 

**[Math](experiments/math/README.md) · [Coding](experiments/coding/README.md) · [Speed](results/speed/README.md) · [Memory and storage](experiments/memory/README.md) · [Sources and licenses](docs/sources.md) · [Team contributions](CONTRIBUTIONS.md)**

*AI assistants helped write the code and documentation and made a first pass at grading the math answers. Every math grade was then checked by hand.*

## 1. Purpose and background

Quantization stores a model's weights with fewer bits. It makes a model smaller and often faster, which is what lets language models run on ordinary laptops and desktop GPUs, but every bit removed adds rounding error that can lower answer quality. This project measures that trade-off for one small open model. Five versions of the same checkpoint were compared on math accuracy, code correctness, generation speed, memory use, and storage to find which version offers the best balance between accuracy and efficiency on consumer hardware.

Earlier work shows why the answer is not obvious. A survey of quantization methods (Gholami et al., 2021) describes the general trade-off between precision and efficiency. LLM.int8() (Dettmers et al., 2022) showed that 8-bit weights can match full precision when a few very large values in the activations (the numbers passed between layers) are kept at 16 bits, and GPTQ (Frantar et al., 2023) and AWQ (Lin et al., 2024) made 4-bit weights practical by correcting or protecting the weights that matter most. A study of k-bit scaling (Dettmers and Zettlemoyer, 2023) found 4 bits to be close to optimal for a given memory budget, with quality dropping at 3 bits and below. Most of these results come from larger models and general benchmarks, so this project tests whether the same pattern holds for a 3-billion-parameter model on math, code, and resource use. The full theory and references are in [docs/quantization-theory.md](docs/quantization-theory.md), and all model and data sources are in [docs/sources.md](docs/sources.md).

## 2. Methods

| Version | Ollama tag | Weight format | File size (GB) | Measured bits per weight |
| --- | --- | --- | --- | --- |
| FP16 | `qwen2.5:3b-instruct-fp16` | 16-bit floating point, not quantized | 6.178 | 16.02 |
| Q8_0 | `qwen2.5:3b-instruct-q8_0` | 8-bit weights in groups of 32, one scale per group | 3.285 | 8.52 |
| Q6_K | `qwen2.5:3b-instruct-q6_K` | 6-bit K-quant for almost every layer | 2.538 | 6.58 |
| Q4_K_M | `qwen2.5:3b-instruct-q4_K_M` | Mostly 4-bit K-quant, with some layers kept at 6 bits | 1.930 | 5.00 |
| Q2_K | `qwen2.5:3b-instruct-q2_K` | Mostly 2-bit K-quant, with a few layers kept at higher precision | 1.275 | 3.30 |

The rest of this report also uses the short names FP16, Q8, Q6, Q4, and Q2.

**Quantization background.** Quantization rounds each weight to one of a small set of values and stores a scale that turns it back into a number close to the original. All five versions are GGUF files, the format Ollama runs with llama.cpp. Q8 gives each group of 32 weights one scale, while Q6, Q4, and Q2 use llama.cpp's K-quant method, which nests small groups inside blocks of 256 weights; Q4 and Q2 also keep some layers at higher precision. Because the methods differ, the comparison is between five real files people download, not one method at five bit widths. The full explanation is in [docs/quantization-theory.md](docs/quantization-theory.md).

**Models.** All five versions come from the official Ollama library. Their exact tags, published hashes, and source links are in [configs/models.json](configs/models.json), and the speed and memory runners check the installed hashes before measuring. All five share the same chat template, system prompt, and license. The registry does not record which upstream checkpoint revision or conversion tool produced each file.

**Where each experiment ran.** Each experiment compared all five versions on one computer with fixed settings, and the computers differ between experiments.

| Experiment | Computer | Ollama |
| --- | --- | --- |
| Math | Arch Linux, AMD Ryzen 5 5500, NVIDIA RTX 5060 (8 GB), 16 GB RAM | 0.40.21 |
| Coding | Apple M1 Pro laptop (16 GB) | 0.34.3 |
| Speed | Windows 11, NVIDIA RTX 5070 Ti (16 GB), 32 GB RAM | 0.40.22 |
| Memory and storage | Windows 11 laptop, NVIDIA RTX 5070 Ti Laptop GPU (12 GB), 32 GB RAM | 0.40.22 |

**Connection to the course.** The project connects to the course through model representation (how a transformer's weights are stored and how precision changes the numbers it computes), inference (a model generates one token at a time and reads every weight for each one, and its KV cache grows with the context), and evaluation design (fixed benchmarks, a full-precision baseline, and paired comparisons). It also deals with the deployment limits that decide which models people can run locally.

## 3. Evaluation

| Experiment | Data | Main measure | Comparison with FP16 |
| --- | --- | --- | --- |
| Math | The 10 MT-Bench math conversations (20 questions) | Each answer graded right or wrong against a fixed answer key | Same questions, question by question |
| Coding | HumanEval (164 Python problems with tests) | pass@1: the share of problems whose first answer passes every test | Same problems, with McNemar's test |
| Speed | All 80 MT-Bench first-turn prompts, 3 repetitions | Tokens generated per second and request time | Paired speed ratio per prompt, with bootstrap intervals |
| Memory and storage | The five weight files, and 8 MT-Bench prompts at five context lengths, 3 rounds | File size, peak GPU memory, and RAM | Same prompts and settings |

Within each experiment, all five versions answered the same questions with the same settings and with randomness turned off (temperature 0). The math, speed, and memory scripts also loaded one model at a time. Math uses the 10 MT-Bench math conversations with an answer key written for this project. Coding uses HumanEval instead of MT-Bench because MT-Bench has only 10 coding questions and they have no tests.

## 4. Results

Each experiment's full data is in [results/](results/README.md), and its charts are in [figures/](figures/README.md).

### 4.1 Math accuracy

Each of the 10 MT-Bench math conversations has a first question and a follow-up question that builds on the model's own first answer, which gives 20 questions per version. An answer counted only if its final answer matched the answer key, and the grader did not know which version wrote each answer. Answers could be up to 4,096 tokens long, and all five versions ran fully on the GPU.

![Math accuracy by version](figures/math/accuracy_by_model.png)

| Version | File size | Correct out of 20 | Accuracy | First question | Follow-up question | Both right (out of 10) | Change from FP16 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 18 | 90% | 10/10 | 8/10 | 8 | Baseline |
| Q8_0 | 3.3 GB | 14 | 70% | 9/10 | 5/10 | 5 | −20 points |
| Q6_K | 2.5 GB | 14 | 70% | 10/10 | 4/10 | 4 | −20 points |
| Q4_K_M | 1.9 GB | 14 | 70% | 8/10 | 6/10 | 5 | −20 points |
| Q2_K | 1.3 GB | 0 | 0% | 0/10 | 0/10 | 0 | −90 points |

Across all five versions, 60 out of 100 answers were correct.

<details>
<summary>Detailed math results by question, follow-up, and error type</summary>

![First question compared to follow-up question](figures/math/turn_accuracy.png)

**Compared with FP16, question by question**

| Version | Both right | Only FP16 right | Only this version right | Both wrong |
| --- | --- | --- | --- | --- |
| Q8_0 | 14 | 4 | 0 | 2 |
| Q6_K | 14 | 4 | 0 | 2 |
| Q4_K_M | 14 | 4 | 0 | 2 |
| Q2_K | 0 | 18 | 0 | 2 |

![Paired results compared to FP16](figures/math/paired_fp16.png)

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

- **Question 111 follow-up (circle around a triangle).** FP16 answered 5π. Q8, Q6, and Q4 all answered 5π/2 because they used the wrong radius, and Q2 was stopped.
- **Question 115 follow-up (bus fare).** No working version gave the answer key's $100. Q4 and Q6 answered $50, and FP16 and Q8 answered $76, counting only the 38 riders from their first answer.
- **Question 117 follow-up (counting whole numbers).** Every working version found the right range of −15 < x < −5 but counted 4 or 5 numbers instead of 9.
- **Question 114 follow-up (dice).** FP16 answered 1, while Q8 gave 17/18, Q6 gave 5/6, and Q4 gave 1/4.
- **Question 113 follow-up (probability).** FP16 and Q4 answered 0, while Q8 gave 19/45 and Q6 gave 23%.
- **Other single mistakes.** Q8 missed question 114's first part (17/18 instead of 35/36), Q4 missed question 115's first part (25 instead of 38), Q6 gave question 116's follow-up in terms of z instead of y, and Q4 missed question 120's first part (6 instead of 0).

![Each version's result on every question](figures/math/correctness_heatmap.png)

**How the answers ended**

| Version | Finished normally | Hit the length limit | Stopped for repeating | Average length (tokens) | Longest (tokens) |
| --- | --- | --- | --- | --- | --- |
| FP16 | 20 | 0 | 0 | 361 | 1,163 |
| Q8_0 | 20 | 0 | 0 | 399 | 1,182 |
| Q6_K | 20 | 0 | 0 | 357 | 955 |
| Q4_K_M | 20 | 0 | 0 | 321 | 646 |
| Q2_K | 0 | 0 | 20 | 0 | 0 |

![Accuracy compared to file size](figures/math/accuracy_vs_size.png)

</details>

[Full write-up](experiments/math/README.md) · [Answers, grades, and tables](results/math/) · [Charts](figures/math/)

### 4.2 Code correctness

![HumanEval pass@1](figures/coding/pass_at_1.png)

| Version | File size | Problems solved | Likely range | Lost / gained compared to FP16 |
| --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 67.7% (111/164) | 60.2–74.4% | Baseline |
| Q8_0 | 3.3 GB | 69.5% (114/164) | 62.1–76.0% | 1 / 4 (p = 0.38) |
| Q6_K | 2.5 GB | 69.5% (114/164) | 62.1–76.0% | 6 / 9 (p = 0.61) |
| Q4_K_M | 1.9 GB | 67.1% (110/164) | 59.6–73.8% | 13 / 12 (p = 1.00) |
| Q2_K | 1.3 GB | 0.0% (0/164) | 0.0–2.3% | 111 / 0 (p < 0.001) |

Each model had one attempt per problem, with a 512-token length limit. The failure breakdown and run instructions are in [experiments/coding/README.md](experiments/coding/README.md).

### 4.3 Generation speed

The speed test timed **80 prompts × 5 versions × 3 repetitions = 1,200 scheduled requests**, using the first-turn MT-Bench prompts as a timing workload. It recorded token generation rate, client request time, output length, and whether each request returned a response. A 40-request pilot and the warm-up requests were run separately and are not part of the results.

On the 45 prompts where every version returned a response in all three repetitions, **Q4 generated tokens at 2.19 times the FP16 rate**. Mean request time fell from 3.99 to 2.93 seconds. Without a fixed 2-second connection delay that every request included ([explained in the speed analysis](results/speed/README.md#measurement-and-limits)), it fell from 1.94 to 0.88 seconds, a 54.5% reduction.

![Mean generation speed on 45 common prompts and responses returned out of 240 per version](figures/speed/speed-and-completion.png)

| Version | Tokens/s | Mean speedup vs. FP16 | Mean request time | Responses returned |
| --- | ---: | ---: | ---: | ---: |
| FP16 | 114.95 | 1.00× | 3.99 s | 240/240 |
| Q8_0 | 180.45 | 1.57× | 3.30 s | 240/240 |
| Q6_K | 216.32 | 1.88× | 3.12 s | 240/240 |
| **Q4_K_M** | **252.28** | **2.19×** | **2.93 s** | **240/240** |
| Q2_K | 282.96 | 2.47× | 3.00 s | 135/240 |

Timing uses 135 responses per version. Completion includes every scheduled request. The three repetitions were averaged within each prompt, and the paired speed ratios against FP16 were then averaged across prompts. Error bars show 95% intervals from 2,000 bootstrap samples of prompts.

[Full analysis](results/speed/README.md) · [Measurements](results/speed/measurements.csv) · [Comparison tables](results/speed/comparisons.csv) · [Completion rates](results/speed/completion.csv) · [Run metadata](results/speed/run.json)

### 4.4 RAM, GPU memory, and storage

Each version was loaded at five context lengths (2,048 to 32,768 tokens) and answered 8 MT-Bench prompts, one per category, with the speed test's settings. Each version and context length was measured 3 times, for 75 loads in total. GPU memory is the whole card's use minus the reading immediately before loading, and RAM is the memory used by Ollama's model process. Every load ran fully on the GPU. Sizes are in GB (10⁹ bytes).

![Weight file size per version](results/memory/full-20261214T162221Z/analysis/storage.png)

| Version | Weight file (GB) | Share of FP16 | Bits per weight | GPU memory at 2,048 tokens (GB) | GPU memory at 32,768 tokens (GB) | RAM at 2,048 tokens (GB) |
| --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.178 | 100% | 16.02 | 6.57 | 7.85 | 1.28 |
| Q8_0 | 3.285 | 53% | 8.52 | 3.63 | 4.92 | 0.90 |
| Q6_K | 2.538 | 41% | 6.58 | 2.89 | 4.17 | 0.82 |
| Q4_K_M | 1.930 | 31% | 5.00 | 2.28 | 3.56 | 0.84 |
| Q2_K | 1.275 | 21% | 3.30 | 1.63 | 2.91 | 0.84 |

GPU memory and RAM are the highest reading from loading through answering. The GPU numbers were identical in all three rounds, and RAM changed by less than 0.01 GB between rounds. All five weight files together take 15.21 GB.

![GPU memory by context length](results/memory/full-20261214T162221Z/analysis/context_scaling.png)

Going from 2,048 to 32,768 tokens added 1.28 GB of GPU memory to every version, and RAM grew by about 0.08 GB.

[Full analysis](experiments/memory/README.md) · [Report](results/memory/full-20261214T162221Z/analysis/report.md) · [Summary table](results/memory/full-20261214T162221Z/analysis/summary.csv) · [Ollama memory log](results/memory/full-20261214T162221Z/ollama_memory_log.txt)

## 5. Discussion

### 5.1 Math

FP16 was the most accurate version, and no quantized version answered a question correctly that FP16 missed. Accuracy never went up as the model became smaller, but it also did not drop step by step. Q8, Q6, and Q4 tied at 14 out of 20, and each one missed 4 questions that FP16 answered correctly, but not the same 4: only the follow-ups to questions 111 and 114 were missed by all three. With only 20 questions, one question is worth 5 points, so this test cannot tell Q8, Q6, and Q4 apart. Because they tie, Q4 is the most practical of the three: its file is less than a third the size of FP16's and about 60% the size of Q8's.

Follow-up questions were harder for every working version. Q6 answered all 10 first questions correctly but missed 6 of the follow-ups. Not every follow-up miss came from a wrong first answer: FP16 missed two follow-ups after answering the first part correctly, and Q4 answered one follow-up correctly after missing the first part. The drop is therefore not only caused by mistakes carrying over.

The bus fare follow-up (question 115) can be read two ways. The answer key says $100, which counts everyone who got on the bus, but $50 is also a reasonable answer if only the riders going to the third stop are counted. If $50 were accepted, Q6 and Q4 would each rise to 15 out of 20, Q8 would stay at 14, and FP16 would stay first at 18. That would break the three-way tie.

The output limit mattered for question 111. In early testing with a 1,024-token limit, some long answers were cut off, including FP16's answer to question 111. With the final 4,096-token limit, FP16 finished and answered correctly, while Q8, Q6, and Q4 finished but answered incorrectly. Q2 never gave a usable answer: Ollama stopped all 20 of its answers with its token repeat limit, so no text came back. This matches the Q2 failure seen in the coding, speed, and memory tests.

### 5.2 Code

Quantizing the model down to Q4 did not measurably reduce its coding accuracy. Q8, Q6, and Q4 all scored within about 2 points of FP16, and none of the differences was statistically significant. Q4 scored almost the same while being less than a third of the size. A similar score does not mean the models behave the same: Q4 missed 13 problems that FP16 solved and solved 12 that FP16 missed. Q2 failed completely and scored 0%, writing repeated digits such as "4333333" instead of code. The same file also failed on simple questions unrelated to code, while Qwen's own Q2 file answered normally. The Q2 result is therefore most likely caused by a broken file rather than by the effect of 2-bit quantization.

### 5.3 Speed

Q2 generated tokens fastest, yet only **56.25%** of its requests returned a response. The same 35 prompts hit Ollama's repeat limit in all three repetitions, even after a retry. Every Q2 response that came back reached the 256-token cap. For example, when asked to draft an email, [Q2 produced repeated digits](results/speed/README.md#what-q2-returned-on-an-email-task). A returned response can still be unusable.

Excluding those 35 prompts changed the mix of tasks, especially coding and extraction. The analysis was therefore repeated on all 80 prompts for the four versions with complete coverage. Q4 generated tokens faster than FP16 on all 80 and finished sooner on 79. It saved **1.01 seconds per request** on average (95% paired interval of 0.91–1.10 seconds).

![Average time saved relative to FP16 across all 80 prompts, with paired 95% intervals](figures/speed/latency-savings.png)

### 5.4 Resources

The biggest saving is FP16 → Q8, which cuts about 2.9 GB of both disk and GPU memory. Each step after that saves only 0.6–0.75 GB. The quantized versions all use more bits per weight than their names suggest, Q2 the most (3.30 instead of 2), because the files store scaling numbers alongside the weights, and Q4 and Q2 also keep some weights at higher precision.

At 2,048 tokens, every version needs about 0.35 GB more GPU memory than its file size (0.39 GB for FP16). For Q4, Ollama's log lists 1.92 GB for the model weights (about the file size), 0.08 GB for the KV cache (saved keys and values for every token in the context), and 0.09 GB of working space for the calculations. The remaining 0.19 GB is not listed.

Longer contexts cost the same 1.28 GB for every version because the KV cache is not quantized: Ollama stores it as 16-bit numbers in every version, and the growth matches the log to within 0.001 GB. As a result, quantization saves less at longer contexts: Q4 needs 35% of FP16's GPU memory at 2,048 tokens and 45% at 32,768. Ollama reserves this memory when it loads the model, so the numbers show what each version reserves for that context, not what the short prompts filled.

RAM stays small because every version fit on the GPU. It holds a copy of the word table (the embedding table, which turns word pieces into numbers), a small working space, and Ollama's own program. Q6, Q4, and Q2 all store the word table at 6 bits, so their RAM use is nearly the same.

Memory use does not depend on answer quality. Q2 is the smallest version, but all 120 of its answers in this test were unusable: Ollama stopped 45 for endless repetition, and the other 75 ran to the 256-token limit and were 90% digits, with some commas, line breaks, and other symbols. This matches the Q2 failure seen in the math, coding, and speed tests.

### 5.5 Combined trade-offs

| Version | File size (GB) | GPU memory at 2,048 tokens (GB) | Speed vs. FP16 | Math (out of 20) | Coding (HumanEval) |
| --- | --- | --- | --- | --- | --- |
| FP16 | 6.178 | 6.57 | 1.00× | 18 | 67.7% |
| Q8_0 | 3.285 | 3.63 | 1.57× | 14 | 69.5% |
| Q6_K | 2.538 | 2.89 | 1.88× | 14 | 69.5% |
| **Q4_K_M** | **1.930** | **2.28** | **2.19×** | **14** | **67.1%** |
| Q2_K | 1.275 | 1.63 | 2.47× (135 of 240 returned) | 0 | 0.0% |

**Q4_K_M gives the best balance.** Compared with FP16, it needs 31% of the storage and 35% of the GPU memory at 2,048 tokens, generates tokens 2.19 times as fast, and scores about the same on coding (67.1% against 67.7%, p = 1.00). Its one measured cost is math: 14 of 20 questions instead of 18, a gap too small to be certain on a 20-question test.

**Q8_0 and Q6_K do not earn their extra size.** Neither scored higher than Q4 on math, where all three answered 14 of 20, and neither differed from FP16 on coding by more than chance. Both need more memory than Q4 and generate tokens more slowly.

**FP16 is the most accurate but the most expensive.** It was the only version to answer 18 of 20 math questions, but it needs about 2.9 times the GPU memory of Q4 and generates tokens at less than half of Q4's rate.

**Ollama's Q2_K file is not usable.** It is the smallest file (21% of FP16) and generated tokens fastest when it returned anything, but it answered no math or coding question correctly, and 105 of its 240 speed requests failed. All four experiments saw the same failure on four different computers and three Ollama versions (repeated digits, or answers that Ollama stopped with its token repeat limit), and Qwen's own Q2_K file answered normally in a small check, so this result most likely reflects a broken file rather than the limit of 2-bit weights.

**Savings shrink at long contexts.** The KV cache is stored at 16 bits in every version, so going from 2,048 to 32,768 tokens adds the same 1.28 GB to each one, and Q4's share of FP16's GPU memory rises from 35% to 45%.

These conclusions combine experiments run on four different computers. Each experiment compared the five versions on one computer, so the rankings within an experiment are fair comparisons, but absolute numbers such as tokens per second or gigabytes apply only to the computer that measured them.

## 6. Limitations and conclusions

### Per-experiment limitations

- **Math.** There were only 10 conversations and 20 questions per version, and the two questions in each conversation depend on each other. One question changes the score by 5 points, so no significance test was run. One person checked every grade, and the scoring is a simple right or wrong check, not the official MT-Bench score. The bus fare question has two reasonable answers. MT-Bench is public, so Qwen may have seen these questions in training. Everything was run on one computer.
- **Code.** Each model had one attempt per problem, so each score has a likely range of about 7 points in either direction. Qwen may have seen these problems during training. The code is extracted from each answer automatically, the Q2 file is most likely broken, the versions use slightly different quantization methods, and everything was run on one laptop.
- **Speed.** The results apply to warm, single-request inference with Qwen2.5-3B-Instruct, Ollama 0.40.22, and a 256-token output limit. Timing excludes failed attempts and recovery. Request times include a fixed 2-second connection delay on Windows, which does not affect token rates or the seconds saved. A different GPU, model conversion, runtime, or output length could change the ranking. The experiment cannot isolate the cause of Q2's failures.
- **Resources.** Everything was measured on one laptop with Ollama 0.40.22 and its default settings, so other hardware, other runtimes, or a lower-precision KV cache could give different numbers. GPU memory is the whole card's use minus a baseline, so other programs add some noise; loads where their use changed by more than 100 MiB would have been set aside, and none were. Readings were taken every 0.1 seconds and can miss shorter spikes. The long-context numbers show what Ollama reserves, not what short prompts fill. A GPU too small for a version, where Ollama splits the model between the GPU and RAM, was not tested.

### Shared limitations

All four experiments use one model family at one size, fixed settings, and public benchmarks that Qwen may have seen during training. The quantized versions differ in method as well as bit width, and the experiments ran on different computers and Ollama versions. The speed and memory tests use first-turn prompts and short answers, so they do not measure long answers, multi-turn conversations, or long-context quality.

### Conclusions and next steps

For Qwen2.5-3B-Instruct running in Ollama on consumer hardware, **Q4_K_M offers the best balance between accuracy and efficiency**. It keeps FP16's coding accuracy, matches Q8 and Q6 on math, generates tokens about twice as fast as FP16, and needs about a third of FP16's memory and storage. FP16 is worth its extra cost only when the highest math accuracy matters, and its 4-question lead needs a larger test to confirm. Ollama's Q2_K file for this model should not be used.

Quantization also saves less than the names suggest. Every quantized file uses more bits per weight than its label, and the KV cache and Ollama's working space are not quantized, so the memory savings shrink as the context grows.

**Connection to the course.** The results follow from how a transformer generates text. Each new token requires reading every weight, so smaller weights made generation faster, while the KV cache, which grows with the context and is not quantized, became a larger share of memory as the weights shrank. The project also shows why evaluation design matters: similar overall scores hid differences in which problems each version solved, and only the question-by-question comparisons with FP16 revealed them.

Next steps:

- Test a working 2-bit file, such as Qwen's official Q2_K GGUF, to measure the real effect of 2-bit weights.
- Use a larger math set, such as GSM8K, to confirm FP16's lead and separate Q8, Q6, and Q4.
- Run all four experiments on one computer and Ollama version, with repeated runs.
- Try a quantized KV cache to reduce memory at long contexts.
- Repeat the comparison on a larger model, where memory limits matter more.

## Reproducing the results

Install Python 3.10+, Git, and [Ollama](https://ollama.com/download).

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

Then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

The math experiment uses its own Python 3.13 environment; its steps are in [experiments/math/README.md](experiments/math/README.md).

### Rebuild the published results without a GPU

These commands read the saved measurements, need no GPU or Ollama, and write to a new `build/` folder:

```bash
python experiments/speed/reproduce.py --output build/speed
python experiments/memory/analyze_memory.py results/memory/full-20261214T162221Z --output build/memory
```

The math tables and figures are rebuilt with the commands in [experiments/math/README.md](experiments/math/README.md#how-to-run), and the coding scores with the commands in [experiments/coding/README.md](experiments/coding/README.md#how-to-run).

### Collect new measurements

Each experiment's README explains how to download the five models and run the experiment: [math](experiments/math/README.md#how-to-run), [coding](experiments/coding/README.md#how-to-run), [speed](experiments/speed/README.md), and [memory](experiments/memory/README.md#how-to-run). The MT-Bench prompt files can be rebuilt from the pinned FastChat commit with `python scripts/prepare_prompts.py`.

### Software tests

These tests use fake responses to check the code, not to measure models:

```bash
python -m unittest discover -s experiments/speed -p "test_*.py"
python -m unittest discover -s experiments/memory -p "test_*.py"
```

The math tests run with `uv run pytest -q` from `experiments/math/`.

## Repository guide

- [CONTRIBUTIONS.md](CONTRIBUTIONS.md): each team member's role and contributions.
- [experiments/](experiments/): code and write-ups for the [math](experiments/math/README.md), [coding](experiments/coding/README.md), [speed](experiments/speed/README.md), and [memory](experiments/memory/README.md) experiments.
- [results/](results/README.md) and [figures/](figures/README.md): measurements and charts for all four experiments.
- [data/](data/README.md): MT-Bench prompts, the math questions and answer key, HumanEval, and their sources and licenses.
- [configs/](configs/models.json): exact model tags, hashes, and shared settings.
- [docs/quantization-theory.md](docs/quantization-theory.md): quantization theory, methods, and references.
- [docs/sources.md](docs/sources.md): model and data sources, licenses, and citations.
- [scripts/prepare_prompts.py](scripts/prepare_prompts.py): rebuilds the MT-Bench prompt files.
- [RUN-ME.cmd](RUN-ME.cmd): one-click Windows launcher for the speed experiment.

Model weights are not stored in this repository. Third-party data and tools keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [docs/sources.md](docs/sources.md). The repository does not include a license for the team's original code.
