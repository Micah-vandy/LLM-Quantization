# Measured results

## Math accuracy · Andrew

[Analysis](../experiments/math/math/RESULTS.md) · [Scores and raw responses](../experiments/math/math/results/) · [PDF report](../experiments/math/math/presentation/Math_Accuracy_Report.pdf)

## Code correctness · Kevin

[HumanEval analysis](../experiments/coding/README.md) · [Final scores](coding/final/summary.csv) · [Full run](coding/final/)

## Generation speed · Micah

The [December 14 report](speed/README.md) covers all 1,200 scheduled requests and identifies the subset used for paired timing. See the [PDF](speed/Micah-Speed-Report.pdf), [measurements](speed/measurements.csv), [figures](../figures/README.md) and [reproduction steps](speed/README.md#reproduce-the-figures).

## Memory and storage · Elizabeth

[Report](memory/full-20261214T162221Z/analysis/report.md) · [Summary](memory/full-20261214T162221Z/analysis/summary.csv) · [Full run](memory/full-20261214T162221Z/)

## Adding other experiments

Keep separate run directories and preserve earlier runs.

Each run should identify the experiment, timestamp, Git commit, model source/hash, prompt snapshot/hash, actual generation settings, machine/OS, CPU, GPU and VRAM, RAM, GPU driver, Python packages, Ollama version, and CPU/GPU placement. Record the observed GPU model and VRAM rather than assuming desktop or laptop specifications.

For speed, suggested columns are run_id, condition, model_id, question_id, category, repetition, wall_seconds, input_tokens, output_tokens, load_ns, prompt_eval_ns, generation_ns, tokens_per_second, status, and error. Store response text separately or in JSONL. Record failures and explain exclusions. Never commit credentials or full environment-variable dumps.
