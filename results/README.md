# Measured results

## Math accuracy

[Write-up](../experiments/math/README.md) | [Scores](math/scores.csv) | [Summary](math/summary.csv) | [All answers, grades, and tables](math/)

## Code correctness

[HumanEval analysis](../experiments/coding/README.md) | [Final scores](coding/final/summary.csv) | [Full run](coding/final/)

The [pilot](coding/pilot/) ran the first 5 problems. Its Q2 row is Qwen's own Q2 file (`hf.co/Qwen/Qwen2.5-3B-Instruct-GGUF:Q2_K`), not Ollama's, and it was used only to check whether Ollama's Q2 file was broken. In that folder, `generations_Q2.jsonl` holds the answers from Ollama's Q2 file (stopped for repetition or repeated digits), and `qwen_hf_q2K_generations.jsonl` holds the answers from Qwen's file, which are the ones scored in `scored_Q2.jsonl` and the summary.

## Generation speed

The [speed report](speed/README.md) covers all 1,200 scheduled requests and identifies the subset used for paired timing. See the [measurements](speed/measurements.csv), [figures](../figures/README.md) and [reproduction steps](speed/README.md#reproduce-the-figures).

## Memory and storage

[Report](memory/full-20261214T162221Z/analysis/report.md) | [Summary](memory/full-20261214T162221Z/analysis/summary.csv) | [Full run](memory/full-20261214T162221Z/)
