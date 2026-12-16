# Qwen2.5-3B speed by quantization level

Generative AI in Practice · 14 December 2026 · [Reproduce the figures](#reproduce-the-figures)

Q4 had the lowest mean request time among the four versions that returned all 240 responses. On the 45 prompts shared by all five versions, it generated tokens at 2.19 times the FP16 rate and reduced average request time from 3.99 to 2.93 seconds (1.94 to 0.88 seconds by Ollama’s own timing, without a fixed 2-second connection delay; see [Measurement and limits](#measurement-and-limits)).

Lower precision can reduce how much weight data the GPU reads per token. The experiment tested whether that potential speed gain translated into shorter waits. Q2 generated the most tokens per second, but Ollama aborted 105 requests and the returned text showed severe repetition.

![Generation rate on matched prompts and number of responses returned across all scheduled requests](../../figures/speed/speed-and-completion.png)

_Figure 1. Bars on the left show the mean generation rate with 95% bootstrap intervals. The right panel counts a response whenever Ollama returned measurable output, even if the text was unusable._

## Speed on the same 45 prompts

| Version | Tokens/s | vs. FP16 | Request time | Output tokens | At cap |
| --- | --- | --- | --- | --- | --- |
| FP16 | 114.95 | 1.00× | 3.99 s | 212.1 | 66.7% |
| Q8 | 180.45 | 1.57× | 3.30 s | 213.7 | 68.9% |
| Q6 | 216.32 | 1.88× | 3.12 s | 216.2 | 66.7% |
| Q4 | 252.28 | 2.19× | 2.93 s | 211.3 | 64.4% |
| Q2 | 282.96 | 2.47× | 3.00 s | 256.0 | 100.0% |

_Table 1. Each row uses 135 responses. Speedup averages the rate ratio for each prompt against FP16. Request time covers a successful client call, including the fixed 2-second connection delay. “At cap” counts responses that reached the 256-token limit._

### What the timing means

Q4 and FP16 produced almost the same average number of tokens. Q4 saved 1.06 seconds per response. Its generation time fell from 1.83 to 0.82 seconds. Measured by the client, the saving is a 26.5% reduction, but every client time includes the same 2-second connection delay. By Ollama’s own timing, request time fell from 1.94 to 0.88 seconds, a 54.5% reduction, so Q4 more than halved the time the model spent on each request.

## Why Q2’s token rate is misleading

Q2 returned 135 of 240 responses (56.25%). The same 35 prompts failed in all three repetitions. Each failed request hit Ollama’s token repeat limit twice, for 210 failed attempts. No retry succeeded. FP16, Q8, Q6 and Q4 each returned 240 of 240 responses.

The full run took 3 hours 5 minutes, excluding the pilot. Successful calls accounted for about 59 minutes. The remaining time included failed attempts, model reloads, warm-ups and checks. Timing only successful calls understates the cost of running the whole workload.

### What Q2 returned on an email task

On MT-Bench question 82, the model had to draft a short email asking a supervisor for feedback on a quarterly financial report. These excerpts come from the first repetition.

| Version | Opening text | Tokens | Time |
| --- | --- | --- | --- |
| Q4 | “Subject: Request for Feedback on Quarterly Financial Report” | 80 | 2.47 s |
| Q2 | “4333333643333333333433433333343333334333…” | 256 | 3.00 s |

_Table 2. Q2 generated 285.60 tokens/s compared with Q4’s 211.53 tokens/s on this request. It took longer to return the repeated digits than Q4 took to write the email._

Every Q2 response reached the cap. None of the 135 outputs contained two adjacent letters from the English alphabet. Only 3 of 240 outputs from each of the other versions lacked such a pair. This check flags unusual text. A valid numeric answer can also lack letters, so it cannot measure correctness.

### How response length changes the comparison

Across the 45 shared prompts, Q2 generated 256 tokens per response while Q4 averaged 211.3. Q2 took 64 milliseconds longer on average, but the 95% interval for that difference ranged from 5 ms faster to 140 ms slower. The data leave the ordering uncertain.

On the 28 prompts where every version produced exactly 256 tokens in every repetition, Q2 averaged 3.00 seconds and Q4 averaged 3.09. At equal length, Q2 finished sooner on all 28 prompts. This subset favors long outputs and says little about whether the text answered the question.

### Why the missing prompts matter

Q2 returned responses on only 3 of 10 coding prompts and 4 of 10 extraction prompts, compared with 8 of 10 each for humanities and roleplay. The five-way comparison therefore gives some categories more weight. The next comparison checks the result on all 80 prompts.

### What the experiment can establish

The repeat errors and abnormal text occurred with this Q2 build on this machine. The run cannot separate weight precision from model conversion or runtime behavior. Testing another verified Q2 build and a second inference engine would help distinguish those explanations.

## Q4’s advantage held across all 80 prompts

All 80 prompts were compared again using FP16, Q8, Q6 and Q4. Q4 generated tokens faster than FP16 on every prompt. It also finished sooner on 79. The mean time saved was 1.01 seconds per request, with a 95% paired bootstrap interval of 0.91 to 1.10 seconds.

![Average seconds saved relative to FP16 across all 80 prompts, with 95% intervals](../../figures/speed/latency-savings.png)

_Figure 2. All 960 requests from FP16, Q8, Q6 and Q4 contribute. Their mean rates were 114.80, 177.62, 211.98 and 248.83 tokens/s respectively. The intervals resample paired prompt differences._

## Experiment design

The test ran Qwen2.5-3B-Instruct in Ollama 0.40.22 on Windows 11 with Python 3.12.5, an RTX 5070 Ti (16,303 MiB VRAM) and about 32 GiB of RAM. The five formats were F16, Q8_0, Q6_K, Q4_K_M and Q2_K. Ollama reported full GPU placement at all 224 session checks.

The runner attempted all 1,200 requests across 80 first-turn MT-Bench prompts in eight categories, three repetitions and five versions. Each request used a fresh chat, temperature 0, seed 42, a 2,048-token context and a 256-token output cap. The runner rotated model order, warmed each session and sent one request at a time. The separate 40-request pilot contributed no measurements.

### Measurement and limits

Generation rate divides Ollama’s output token count by its generation time in seconds. Client time measures the full non-streaming call and excludes failed attempts, warm-ups and recovery. It exceeded Ollama’s reported total duration by 2.02 to 2.09 seconds (2.05 on average) on all 1,095 returns, for every version. The gap comes from how the client connected, not from the model. The code connects to `localhost`, which Windows tries first as an IPv6 address, while Ollama listens only on IPv4, so each request waited about 2 seconds for that first attempt to fail. Connecting to `127.0.0.1` avoids the delay. Because the delay is the same for every version, it cancels out of the seconds saved and does not affect token rates, but it makes percentage reductions in client time look smaller. Absolute wait times may differ on another setup.

The five-way comparison retained only prompts with all 15 responses. The analysis averaged the three measurements per version and prompt, then weighted prompts equally. The 95% intervals use 2,000 bootstrap samples of prompts with seed 42. They describe variation within this workload. A single GPU and fixed decoding settings limit generalization.

## Conclusion

Q4 delivered the best combination of speed and completion on this setup. The combined recommendation, which also weighs math accuracy, code correctness, memory and storage, is in the [main README](../../README.md#55-combined-trade-offs).

[Qwen2.5 report](https://arxiv.org/abs/2412.15115) · [MT-Bench](https://arxiv.org/abs/2306.05685) · [Prompts](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/data/mt_bench/question.jsonl) · [Ollama repeat limit](https://github.com/ollama/ollama/blob/v0.40.22/llm/llama_server.go#L1895-L1906) · [Code](https://github.com/Micah-vandy/LLM-Quantization/tree/61b921e595cf5f65711da60536f7405ced4a9776/experiments/speed)

## Reproduce the figures

The published measurements come from the full run `full-20261214T182019135860Z`. The tables retain all 1,200 scheduled requests, including the 105 failures. The run is marked `partial` because of those failures, even though every scheduled request was attempted. The pilot is separate.

From the repository root, use Python 3.10 or newer with a fresh output folder. The analysis runs without Ollama, a GPU, the original results archive or any model downloads.

```bash
python -m pip install -r experiments/speed/requirements.txt
python experiments/speed/reproduce.py --output build/speed
```

[The analysis script](../../experiments/speed/reproduce.py) verifies schedule coverage, placement, token rates and repeat errors before regenerating both PNG figures and the two summary CSVs. It prints the paired timing differences, their intervals and the prompt counts by category. Choose another output directory for a second run. For a new benchmark, follow the [collection instructions](../../experiments/speed/README.md).

| Record | What it contains |
| --- | --- |
| [Run metadata](run.json) | UTC times, hardware, software versions, model digests, settings, input hashes and the matching benchmark source revision |
| [Measurements](measurements.csv) | One row per scheduled request in run order. Join `question_id` to the [prompt snapshot](../../data/mt_bench_first_turn.jsonl). Times ending in `_ns` use nanoseconds. Failed rows record the last attempt’s wall time and have no token rate. |
| [Failed attempts](failed-attempts.csv) | All 210 failed calls, keyed by request number and attempt. A retry belongs to the same scheduled request. |
| [Session checks](sessions.csv) | Model placement and context after each warm-up, including reloads |
| [Completion](completion.csv) | Returns, failures and the adjacent-letter check for each version |
| [Comparisons](comparisons.csv) | Results for 45 shared prompts, all 80 prompts on the four fully responding versions, and 28 prompts at equal length. `low` and `high` bound mean tokens/s. Ratio intervals refer to mean paired speedup. |

The published records omit full response text and local environment variables. For each returned response, `adjacent_ascii_letters` records whether the original text matched `[A-Za-z]{2}`. The script can recount those flags. Rechecking the text itself requires the original archive. The example above quotes short excerpts from question 82.
