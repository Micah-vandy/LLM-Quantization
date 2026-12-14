# Code correctness — Kevin

This experiment tests how well each shrunken version of Qwen2.5-3B-Instruct can write Python code that actually works. The full test is done, with all 164 problems run on each of the five versions. Everything was run on an Apple M1 Pro laptop with 16 GB of memory using Ollama version 0.34.3.

## Method

I used a set of coding problems called [HumanEval](https://github.com/openai/human-eval) (Chen et al., 2021). It has 164 Python problems where the model is given the name and description of a function and has to write the code for it. Each problem comes with tests, so we can check if the code really works instead of just looking at it. I locked the problem set to one fixed version so it never changes. I did not use the MT-Bench coding questions for scoring because there are only 10 of them and they do not come with tests.

I tested the same five versions as the rest of the team, which are FP16, Q8, Q6, Q4, and Q2. All five were downloaded from Ollama, and their exact names are listed in [config.json](config.json). While testing, I found that Ollama's Q2 file only gave back nonsense, like "4333333" over and over or random symbols. It did this even when asked something simple like "What is the capital of France?" and it happened no matter how the model was run. Qwen's own official Q2 file (`hf.co/Qwen/Qwen2.5-3B-Instruct-GGUF:Q2_K`) answered that same question correctly. The team decided to keep using Ollama's file for now, so the Q2 results may be caused by a broken file and not by the shrinking itself.

Every model was given the same instructions and the same problems in the same format. I set the randomness to zero so the model gives the same answer every time, and each model got one try per problem. Each answer was allowed to be up to 512 tokens long, which is roughly 400 words. Before each model started, I sent it one practice question so the time it takes to load would not affect the first problem.

To get the code out of each answer, the script looks for the block of code that contains the function. If the model only wrote the inside of the function, the script adds the missing top part so it can still run. The script keeps track of which way it handled each answer.

Each answer is run by itself in a separate, temporary space on the computer. It gets 10 seconds to finish and has limits on how much memory it can use. This keeps the model's code from affecting anything else, but it is not fully locked down.

The main score is called pass@1. It is just the percentage of the 164 problems where the model's first try passed every test. I also show a confidence interval for each score, which is the range the score could reasonably fall in if the test were repeated with different problems. Every failure is sorted into one of five types.

- **Wrong answer** means the code ran but gave the wrong result.
- **Runtime error** means the code crashed while running.
- **Syntax error** means the code was written incorrectly and could not run at all.
- **Timeout** means the code took too long.
- **Generation error** means Ollama stopped the model before it finished its answer.

Answers that hit the 512-token limit are also marked as cut off. To compare each version to the original FP16 fairly, I counted which problems it got right that FP16 missed and which ones it missed that FP16 got right. I then used a statistics test called McNemar's test to check whether those differences were real or just random chance.

## How to run

Run these from the main project folder with the virtual environment turned on and Ollama running.

```bash
python experiments/coding/prepare_humaneval.py          # downloads the problems (only needed once)
for t in fp16 q8_0 q6_K q4_K_M q2_K; do ollama pull qwen2.5:3b-instruct-$t; done

python experiments/coding/generate.py --limit 5 --run-id pilot   # quick test with 5 problems
python experiments/coding/generate.py --run-id final             # full run, continues if it gets stopped
python experiments/coding/evaluate.py results/coding/final
python experiments/coding/plot.py results/coding/final
```

The answers and scores are saved in `results/coding/<run_id>/`, and the charts are saved in `figures/coding/`.

## Results

![pass@1 by condition](../../figures/coding/pass_at_1.png)

| Version | File size | Problems solved | Score | Likely range | Wrong answer | Crashed | Written incorrectly | Stopped early | Cut off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 111/164 | **67.7%** | 60.2–74.4% | 44 | 7 | 2 | 0 | 3 |
| Q8 | 3.3 GB | 114/164 | **69.5%** | 62.1–76.0% | 42 | 7 | 1 | 0 | 2 |
| Q6 | 2.5 GB | 114/164 | **69.5%** | 62.1–76.0% | 43 | 7 | 0 | 0 | 0 |
| Q4 | 1.9 GB | 110/164 | **67.1%** | 59.6–73.8% | 47 | 7 | 0 | 0 | 3 |
| Q2 | 1.3 GB | 0/164 | **0.0%** | 0.0–2.3% | 34 | 0 | 58 | 72 | 92 |

The table below compares each version to FP16 on the same 164 problems. A p-value above 0.05 means the difference is most likely just random chance. The full list of problems is in [paired_vs_fp16.csv](../../figures/coding/paired_vs_fp16.csv).

| Version | Problems lost compared to FP16 | Problems gained compared to FP16 | p-value |
| --- | --- | --- | --- |
| Q8 | 1 | 4 | 0.38 |
| Q6 | 6 | 9 | 0.61 |
| Q4 | 13 | 12 | 1.00 |
| Q2 | 111 | 0 | less than 0.001 |

The types of failures for each version are shown in [failure_modes.png](../../figures/coding/failure_modes.png), and the score compared to file size is shown in [pass_vs_size.png](../../figures/coding/pass_vs_size.png).

## Discussion

Shrinking the model all the way down to Q4 did not make it any worse at coding. Q8, Q6, and Q4 all scored within about 2 points of the original, and none of those differences were big enough to be more than random chance. Q4 got the same score while being less than a third of the size of the original, which makes it the best balance between accuracy and size for coding.

Getting the same score does not mean the models act exactly the same. Q4 solved 12 problems that FP16 missed and missed 13 problems that FP16 solved. So shrinking the model changes which problems it gets right, even when the total score stays about the same. The small gains for Q8 and Q6 are most likely just random and not real improvements.

Q2 failed completely and scored 0%. Its answers were not code at all and were mostly repeated numbers like "4333333" or random symbols. In 72 problems Ollama stopped the answer early because the model kept repeating itself, and 92 answers kept going until they hit the length limit. However, this same file also failed on simple questions that had nothing to do with code, while Qwen's official Q2 file answered normally and solved 2 out of 5 problems in a small test. Because of this, the 0% is most likely caused by a broken file and not by the real effect of shrinking to 2 bits. Testing Q2 again with Qwen's file is a planned next step.

These results match what earlier research has found, which is that 8 bits is almost as good as the original and 4 bits keeps most of the model's quality. More detail on this is in the [quantization theory](../../docs/quantization-theory.md) section.

## Limitations

Each model only got one try per problem, and with 164 problems the likely range for each score is about 7 points in either direction. HumanEval is public, so Qwen may have seen these problems while it was being trained. That could make all the scores higher than they should be, but it affects all five versions the same way. The code is pulled out of each answer automatically, so if a model formats its answer in a strange way it counts as a failure even if the code was fine. The five versions also use slightly different shrinking methods and not just different bit levels, which is explained in the [quantization theory](../../docs/quantization-theory.md) section. Finally, all results come from one laptop and one version of Ollama.
