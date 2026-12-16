# Code correctness

This experiment tests how well each version of Qwen2.5-3B-Instruct writes Python code that passes its tests. All five versions attempted all 164 problems. Everything was run on an Apple M1 Pro laptop with 16 GB of memory using Ollama 0.34.3.

## Method

The experiment uses [HumanEval](https://github.com/openai/human-eval) (Chen et al., 2021), a set of 164 Python problems. Each problem gives the model the name and description of a function, and the model has to write the function. Each problem comes with tests, so every answer is checked by running it rather than by reading it. The problem set is pinned to one commit so it does not change. The MT-Bench coding questions were not used for scoring because there are only 10 of them and they do not come with tests.

The test covers the same five versions as the rest of the project, which are FP16, Q8, Q6, Q4, and Q2. All five were downloaded from Ollama, and their exact tags are listed in [config.json](config.json). During testing, Ollama's Q2 file returned only repeated digits such as "4333333" or random symbols. It did this even for a simple question such as "What is the capital of France?" Qwen's own Q2 file (`hf.co/Qwen/Qwen2.5-3B-Instruct-GGUF:Q2_K`) answered the same question correctly. The team kept Ollama's file so that every experiment tested the same five files. As a result, the Q2 results may reflect a broken file rather than the effect of 2-bit quantization.

Every model received the same instructions and the same problems in the same format. The temperature was set to 0 so that each model gives the same answer every time, and each model had one attempt per problem. Each answer could be up to 512 tokens long, roughly 400 words. Before each model started, it answered one warm-up question so that loading time would not affect the first problem.

To extract the code from each answer, the script looks for the code block that contains the function. If the model wrote only the body of the function, the script adds the missing function header so the code can run. The script records which of these cases applied to each answer.

Each answer runs as a separate process in its own temporary folder, with a 10-second time limit and, on macOS and Linux, a memory limit. This keeps the model's code from affecting the rest of the computer, but it is not a full security sandbox.

The main score is pass@1: the percentage of the 164 problems where the model's single attempt passed every test. Each score has a 95% confidence interval (Wilson interval), which is the range the score would likely fall in if the test were repeated with different problems of the same kind. Every failure is sorted into one of five types.

- **Wrong answer** means the code ran but gave the wrong result.
- **Runtime error** means the code crashed while running.
- **Syntax error** means the code was not valid Python and could not run at all.
- **Timeout** means the code took longer than 10 seconds.
- **Generation error** means Ollama stopped the model before it finished its answer.

Answers that reached the 512-token limit are also marked as cut off. To compare each version with FP16, the analysis counts the problems it solved that FP16 missed and the problems it missed that FP16 solved, then uses McNemar's test to check whether the difference is larger than chance would explain.

## How to run

Run these from the repository root with the virtual environment activated and Ollama running.

```bash
python experiments/coding/prepare_humaneval.py          # downloads the problems (only needed once)
for t in fp16 q8_0 q6_K q4_K_M q2_K; do ollama pull qwen2.5:3b-instruct-$t; done

python experiments/coding/generate.py --limit 5 --run-id pilot   # quick test with 5 problems
python experiments/coding/generate.py --run-id final             # full run; resumes if interrupted
python experiments/coding/evaluate.py results/coding/final
python experiments/coding/plot.py results/coding/final
```

The answers and scores are saved in `results/coding/<run_id>/`, and the charts are saved in `figures/coding/`. The published run is in [results/coding/final/](../../results/coding/final/).

## Results

![pass@1 by condition](../../figures/coding/pass_at_1.png)

| Version | File size | Problems solved | Score | Likely range | Wrong answer | Runtime error | Syntax error | Timeout | Generation error | Cut off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 111/164 | **67.7%** | 60.2–74.4% | 44 | 7 | 2 | 0 | 0 | 3 |
| Q8 | 3.3 GB | 114/164 | **69.5%** | 62.1–76.0% | 42 | 7 | 1 | 0 | 0 | 2 |
| Q6 | 2.5 GB | 114/164 | **69.5%** | 62.1–76.0% | 43 | 7 | 0 | 0 | 0 | 0 |
| Q4 | 1.9 GB | 110/164 | **67.1%** | 59.6–73.8% | 47 | 7 | 0 | 0 | 0 | 3 |
| Q2 | 1.3 GB | 0/164 | **0.0%** | 0.0–2.3% | 34 | 0 | 58 | 0 | 72 | 92 |

The table below compares each version to FP16 on the same 164 problems. A p-value above 0.05 means the difference is not statistically significant. The full list of problems is in [paired_vs_fp16.csv](../../figures/coding/paired_vs_fp16.csv).

| Version | Problems lost compared to FP16 | Problems gained compared to FP16 | p-value |
| --- | --- | --- | --- |
| Q8 | 1 | 4 | 0.38 |
| Q6 | 6 | 9 | 0.61 |
| Q4 | 13 | 12 | 1.00 |
| Q2 | 111 | 0 | less than 0.001 |

The types of failures for each version are shown in [failure_modes.png](../../figures/coding/failure_modes.png), and the score compared to file size is shown in [pass_vs_size.png](../../figures/coding/pass_vs_size.png).

## Discussion

Quantizing the model down to Q4 did not measurably reduce its coding accuracy. Q8, Q6, and Q4 all scored within about 2 points of FP16, and none of the differences was statistically significant. Q4 scored almost the same as FP16 with less than a third of the file size, which makes it the best balance between accuracy and size for coding.

A similar score does not mean the models behave the same. Q4 solved 12 problems that FP16 missed and missed 13 problems that FP16 solved, so quantization changes which problems the model gets right even when the total score stays about the same. The small gains for Q8 and Q6 are most likely due to chance rather than real improvements.

Q2 failed completely and scored 0%. Its answers were not code and were mostly repeated digits such as "4333333" or random symbols. Ollama stopped 72 answers early because the model kept repeating itself, and the other 92 continued until they hit the length limit. The same file also failed on simple questions unrelated to code, while Qwen's own Q2 file answered normally and solved 2 out of 5 problems in a small test ([results/coding/pilot/](../../results/coding/pilot/)). The 0% is therefore most likely caused by a broken file rather than by the effect of 2-bit quantization. Testing Q2 again with Qwen's file is a next step.

These results match earlier research, which found that 8-bit weights perform almost as well as the original and that 4-bit weights keep most of the model's quality. More detail is in the [quantization theory](../../docs/quantization-theory.md) section.

## Limitations

Each model had one attempt per problem, and with 164 problems the likely range for each score is about 7 points in either direction. HumanEval is public, so Qwen may have seen these problems during training. That could raise all of the scores, but it should affect all five versions in a similar way. The code is extracted from each answer automatically, so an answer in an unusual format counts as a failure even if the code itself was correct. The five versions also use slightly different quantization methods, not only different bit widths, as explained in the [quantization theory](../../docs/quantization-theory.md) section. Finally, all results come from one laptop and one version of Ollama.
