# Generation speed — Micah

**Implementation ready; laptop measurements pending.** The runner, analysis, and software tests are implemented. No real model-speed results have been collected by this code in the cloud workspace. Run the experiment on the laptop whose performance you want to report.

## Question and rationale

How does weight quantization change the generation throughput and response latency of Qwen2.5-3B-Instruct on one local computer? Lower-bit weights reduce data movement, which can help when inference is memory-bandwidth limited. Dequantization overhead, kernel support, output length, and CPU offloading can offset that advantage. We therefore measure rather than assume a speed ranking.

This connects model representation to inference efficiency and controlled evaluation. MT-Bench supplies a fixed, diverse workload; we use its first turns for timing rather than its official multi-turn quality score. Andrew and Kevin evaluate correctness separately, and Elizabeth evaluates resource use.

## Start on your laptop

For Windows with Python 3.12 and Ollama installed, the standalone download and the repository both include `RUN-ME.cmd`. Extract the project to a new folder, start Ollama, and double-click the launcher. It installs dependencies in a local virtual environment and pulls only missing model tags. It runs a fresh 40-request pilot with Q2 first, then automatically starts the 1,200-request experiment with the standard model order and rotation. Pilot data stays separate. Use the individual commands below if you want to review the pilot before proceeding. The launcher requires full GPU placement.

Look for `Micah-results-*.zip` beside the launcher. It contains only this session's pilot and full experiment directories. If a run stops on an error, check `Micah-error-*.txt` beside the launcher and keep the run directory. For setup errors before a run begins, copy the terminal error.

Install [Python 3.10+](https://www.python.org/downloads/), [Git](https://git-scm.com/downloads), and [Ollama](https://ollama.com/download). Open Ollama so its local server is running. Keep the laptop plugged in, choose a consistent power/performance mode, and close games or other GPU workloads. Record the mode with `--notes`. About **15.2 GB of model weights** will be downloaded; allow at least 20 GB of free disk space plus space for results.

Clone the repository if you have not already done so:

```bash
git clone https://github.com/Micah-vandy/LLM-Quantization.git
cd LLM-Quantization
```

If you already have a clone, open a terminal in it and run `git pull --ff-only` first. Do not discard your own uncommitted work.

Prompt checksums accept Windows CRLF or Unix LF record separators while still rejecting other file changes. Git attributes keep new JSONL checkouts in LF format; the runner also supports older Windows checkouts. Each run records the actual file checksum and the normalization policy alongside the pinned checksum.

### Windows PowerShell

These commands use the virtual environment directly, so no PowerShell activation-policy change is needed. Use `py` instead of `python` for the first command if that is how Python is installed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r experiments/speed/requirements.txt
.\.venv\Scripts\python.exe experiments/speed/run_local.py --pull --notes "Laptop; plugged in; record actual performance mode here"
```

The last command downloads all five models, verifies their identities, runs a **40-request pilot** (one prompt per category, one repetition per model), and generates a pilot report. Inspect errors, GPU placement, output caps, and runtime before running the full experiment:

```powershell
.\.venv\Scripts\python.exe experiments/speed/run_local.py --full --notes "Laptop; plugged in; record actual performance mode here"
```

### Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r experiments/speed/requirements.txt
.venv/bin/python experiments/speed/run_local.py --pull --notes "Laptop; plugged in; record actual performance mode here"
.venv/bin/python experiments/speed/run_local.py --full --notes "Laptop; plugged in; record actual performance mode here"
```

Run the last command only after reviewing the pilot. If a model is already loaded, run `ollama ps`, then `ollama stop MODEL_NAME` for it before benchmarking. The script does not stop unrelated sessions automatically.

## What the scripts do

- `setup_models.py --pull`: downloads exact tags from configs/models.json, then checks installed manifest digests, quantization levels, family, parameter count, template, and system prompt. Downloads are outside measurement.
- `benchmark.py`: calls the local Ollama HTTP API directly using Python's standard library. No paid API or external judge is required.
- `analyze.py RUN_DIRECTORY`: creates four PNG figures, summary/category tables, paired speed ratios, and a Markdown report from saved measurements.
- `run_local.py`: combines the steps; pilot by default, full experiment with `--full`. It never combines pilot and final measurements.

The actual GPU name, VRAM, driver, CPU, RAM, software versions, source commit, prompt snapshot, options, model digests, and available NVIDIA telemetry are recorded. The code does not assume that the laptop has a desktop 5070 Ti or any specific VRAM capacity. NVIDIA telemetry is optional; Ollama's placement information is required.

## Fixed protocol

The five verified registry tags are FP16, Q8_0, Q6_K, Q4_K_M, and Q2_K for Qwen2.5 3B Instruct. See [model configuration](../../configs/models.json) for the hashes. They share registry template, system, and license layers. The registry does not establish an exact upstream checkpoint revision or conversion-tool version; that remains a reproducibility limitation.

The full run uses 80 first-turn prompts × 5 conditions × 3 repetitions = **1,200 measured requests**, plus **15 excluded warm-ups**. All categories have 10 prompts. Each request has only one user message. The runner preserves the model's verified shared template/system prompt and fixes temperature=0, seed=42, context=2048, and output cap=256 tokens. Deterministic sampling does not imply identical answers across different quantizations or identical timing.

Models run sequentially. Each repetition rotates the model order, and prompt order is shuffled reproducibly but shared across models within that repetition. Three repetitions do not fully balance all five model positions; order and laptop thermal effects remain limitations. The model is warmed up once per block, held loaded for that block, and unloaded before another model is loaded. The warm-up uses a separate prompt and up to 32 output tokens. Timing excludes this initial load but records any load duration reported during measured requests.

The runner verifies that only the expected model is loaded and checks GPU residency after warm-up and after every measured request. It stops if full GPU residency cannot be verified. If the experiment is intentionally about practical CPU/partial-offload deployment, use `benchmark.py --allow-cpu` explicitly and label the resulting comparison accordingly. For a GPU-only comparison, first choose a context/model size that fits **all five conditions**, then rerun the whole suite with the new fixed settings. Do not silently skip FP16 or change context per model.

Fresh conversations do not guarantee an empty prefix cache. This is a warm-model workload with the runtime's normal prefix reuse. Input counts and prompt-evaluation times are saved; no cold-prefill claim is made. The code checks reported input length against the context/output budget, but the pilot should also check that inputs are not being truncated by the runtime. Server configuration must be controlled by the operator: ensure one request at a time, stable flash-attention/KV-cache settings, and no other clients. Client environment variables alone cannot prove server settings.

## If FP16 uses CPU offloading on your laptop

You can still compare all five variants as a **practical deployment comparison on this laptop**. The quick runner accepts the same explicit offloading option as the underlying benchmark:

```bat
git pull --ff-only
.venv\Scripts\python.exe experiments/speed/run_local.py --allow-cpu
.venv\Scripts\python.exe experiments/speed/run_local.py --full --allow-cpu
```

Review the pilot before starting the full run. Already downloaded models do not need downloading again. These commands produce separate `pilot-offload-TIMESTAMP` and `full-offload-TIMESTAMP` directories.

This flag does not force every model onto the CPU or make their placement identical. It permits Ollama's automatic placement, keeps the model-identity and context checks, records placement, and labels partial-offload results in the report. A smaller quantized model fitting on the GPU while FP16 partially runs on the CPU is a useful deployment finding, but its speed difference is **not an isolated effect of numerical precision**. State this limitation in the written discussion and presentation. Do not pool GPU-only and offload runs.

## Metrics and analysis

Ollama durations are nanoseconds:

```python
tokens_per_second = eval_count / (eval_duration / 1_000_000_000)
```

End-to-end latency is measured independently with `time.perf_counter()` around the non-streaming HTTP call. It includes prompt processing, generation, serialization, local transport, and any residual loading. It is **not time to first token**. The generated-token count, load duration, prompt-evaluation count/duration, generation duration, total duration, and stop reason are retained.

For each prompt and condition, average its repetitions first. Then calculate the equally weighted mean across prompts. The figures show descriptive 95% bootstrap intervals by resampling prompt means (2,000 draws, fixed seed); repetitions are not treated as independent new prompts. Category figures use the same principle. These fixed benchmark prompts are not a random sample of all future user requests, so the intervals do not establish population-wide performance.

Paired speed ratios divide each condition's prompt-level throughput by FP16's throughput for the same prompt, then average those ratios. This differs from dividing aggregate means. Latency is interpreted alongside output length and cap frequency: a shorter or truncated answer can finish sooner without generating tokens faster. The 256-token cap makes this a bounded generation workload and may truncate useful coding responses; correctness is evaluated separately with the accuracy experiments' documented limits.

## Output files

Each invocation makes a new `results/speed/pilot-TIMESTAMP/` or `results/speed/full-TIMESTAMP/` directory:

| File | Contents |
| --- | --- |
| metadata.json | Run status, configuration, hardware/software, exact model metadata, counts, failures |
| plan.json / prompts.json | Actual request schedule and selected prompt text |
| responses.jsonl | Raw responses, per-request metrics, timestamps, and errors |
| warmups.jsonl | Excluded warm-up outputs |
| placement.jsonl | Per-block placement and available GPU telemetry |
| measurements.csv | Flat request-level metrics |
| analysis/summary.csv | Per-condition means, intervals, output lengths, cap and residency rates |
| analysis/per_prompt.csv | Repetition averages for each prompt/condition |
| analysis/by_category.csv | Category throughput and intervals |
| analysis/paired_speedup.csv | Per-prompt throughput ratios relative to FP16 |
| analysis/report.md | Results table, four graphs, and interpretation notes |

Graphs are `throughput.png`, `latency.png`, `output_lengths.png`, and `by_category.png`. They live with the run to keep data and figures together. Link the final report from the main README and copy final publication figures to figures/ only if needed.

### Handling Ollama errors

Each run uses a fresh directory and flushes every response to disk. If Ollama returns an HTTP 5xx error on a measured chat request, the runner records the error detail and failed attempt duration in `server_errors.jsonl`. It resets that model session, verifies the digest, warms up, checks placement and retries the same prompt once with the same settings. The report counts recoveries. Only the successful attempt contributes throughput and latency, so these metrics exclude downtime and recovery costs. Warm-ups and placement checks after recovery are logged separately.

After two failed attempts for one prompt, the runner saves one error row. If both attempts return Ollama's HTTP 500 message `prediction aborted, token repeat limit reached`, the runner records a `token_repeat_limit` failure and continues even on consecutive prompts. This rule applies equally to every model. Two consecutive unrecovered prompts in a model block with other or mixed server errors still stop the run. Identity, device placement, context, invalid timing, warm-up and other unrecoverable errors also stop the run. Preserve the failed directory for diagnosis.

The report and `analysis/completion.csv` show completion rates across all recorded requests per model, including failures. A retry counts toward its original request. Completion does not imply correctness. If any requests fail, the **partial** speed comparison uses only prompts with all repetitions successful on every model and lists the excluded IDs. Report the reduced count and potential selection bias. A partial pilot can proceed to an independent full run. Standalone analysis of partial runs requires `--allow-incomplete`. If every planned request was attempted but no prompt qualified, only completion counts are reported.

## Useful individual commands

```bash
python experiments/speed/benchmark.py --plan
python experiments/speed/benchmark.py --check
python experiments/speed/benchmark.py --limit 8 --repetitions 1 --output results/speed/my-pilot
python experiments/speed/benchmark.py --output results/speed/my-full-run
python experiments/speed/analyze.py results/speed/my-full-run
python -m unittest discover -s experiments/speed -p "test_*.py" -v
```

Use your virtual environment's Python path as above. All model setup and validation must pass before a full run. If a tag's digest changes, review the source and update the whole group's pinned configuration deliberately; do not disable the check.

## Results, discussion, and presentation

**Real results are pending.** The software tests use explicitly synthetic HTTP responses and are not Qwen performance measurements. The scripts were validated without an NVIDIA GPU or Ollama model inference in the development workspace.

After running on the laptop, inspect the generated report and discuss whether throughput differences are consistent across categories, whether latency tracks output lengths, whether intervals overlap, and whether temperature, power, CPU offloading, or kernel support plausibly explain anomalies. Those mechanisms are hypotheses unless additional measurements establish them. Pair the speed results with the team's accuracy/resource results before recommending a quantization level.

See [Micah's presentation notes](presentation.md) for a three-minute outline. Add the measured results and interpretations before recording.
