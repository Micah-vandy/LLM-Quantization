# Generation speed — Micah

Implementation pending. The shared prompt data is ready; a timing runner and plotting script still need to be written.

## Planned procedure

1. Verify exact model identities, runtime versions, hardware, and GPU placement.
2. Run a small pilot before the 1,200-request experiment.
3. Load one model at a time and perform an excluded warm-up.
4. Send each prompt as a fresh request, three measured repetitions per condition.
5. Counterbalance model order across repetition blocks and save the prompt order/seed. Avoid running other workloads while timing.
6. Preserve each response and its timing fields. Record failures instead of silently dropping them.

## Metrics

Ollama reports durations in nanoseconds. Calculate generation throughput as:

```python
tokens_per_second = eval_count / (eval_duration / 1_000_000_000)
```

Only compute it when `eval_duration > 0`; otherwise mark the measurement invalid. Measure end-to-end latency separately using a monotonic wall clock around the request. Record `load_duration`, `prompt_eval_count`, `prompt_eval_duration`, `eval_count`, `eval_duration`, and `total_duration` when returned.

Report throughput and latency by model and category, with variability. Save output length and whether the token cap was reached. Average per-request rates and total-token/total-generation-time throughput answer different questions; label whichever you use. Repetitions of one prompt are not independent new prompts.

Do not call full-response latency time-to-first-token. That metric requires streaming and separate instrumentation. The 256-token cap is proposed for timing, not a claim that every answer completes within 256 tokens.
