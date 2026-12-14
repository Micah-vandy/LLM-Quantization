# Micah's three-minute section

**Preparation:** replace the result placeholders only after the laptop run. Use the generated analysis/report.md and figures. Do not present software-test fixtures as measurements.

## 0:00–0:35 — Purpose and method

“My section asks how quantization changes generation speed on our test laptop. I compare FP16, Q8, Q6, Q4, and Q2 versions of Qwen2.5 3B Instruct. The goal is to understand the speed side of the trade-off; the math and coding experiments evaluate whether the answers remain correct.”

Show the GPU/VRAM, laptop power mode, Ollama version, and model identifiers from metadata.json. State the actual hardware rather than previously estimated specifications.

## 0:35–1:15 — Fair comparison

“We use the first turn of all 80 MT-Bench questions, with writing, reasoning, coding, math, and other categories. Each condition receives the same prompts three times, making 1,200 measured requests. We fix the context and output limit, warm up each model, and run only one model at a time. Model order rotates between repetition blocks.”

Explain any departure from this protocol. If the run is only a pilot or incomplete, state its actual scope. Mention any CPU offloading instead of describing it as GPU-only.

## 1:15–2:05 — Main results

Show throughput.png. “The mean throughput was [measured values]. The per-prompt comparison against FP16 gave [ratios from paired_speedup.csv]. The error bars summarize variation across prompts after averaging repeated runs.”

Show latency.png together with output_lengths.png. Explain whether the latency ranking matches the throughput ranking. Mention the token-cap rate, because a shorter/truncated answer changes total response time.

## 2:05–2:40 — Discussion and limitations

Use by_category.png to discuss one concrete observation or failure example. Explain that reduced weight traffic can help speed, but dequantization kernels, thermal behavior, and offloading also matter. The experiment measures outcomes, not the independent causal effect of each mechanism.

“One laptop, one model family, bounded responses, and first-turn prompts limit what we can generalize. Three repetitions do not completely balance model order, and benchmark familiarity may affect generated content.”

## 2:40–3:00 — Connection to the group conclusion

“Speed alone does not determine the best model. We combine these measurements with Andrew's math accuracy, Kevin's code correctness, and Elizabeth's memory/storage results to identify a useful compromise for the intended workload.”

State only the trade-off supported by the group's actual evidence. Link the final graphs and recorded section in the project README.
