# Figures

## Math accuracy

[Accuracy by version](math/accuracy_by_model.png) | [First question and follow-up](math/turn_accuracy.png) | [Result on every question](math/correctness_heatmap.png) | [Compared with FP16](math/paired_fp16.png) | [Accuracy and file size](math/accuracy_vs_size.png)

## Code correctness

[HumanEval pass rate](coding/pass_at_1.png) | [Failure modes](coding/failure_modes.png) | [Pass rate by size](coding/pass_vs_size.png) | [Problems lost and gained compared with FP16](coding/paired_vs_fp16.csv)

## Generation speed

- [Token rate and completion](speed/speed-and-completion.png) compares 45 matched prompts and counts all 240 scheduled requests per version.
- [Latency savings](speed/latency-savings.png) compares the four versions with complete data across 80 prompts.

The bars use prompt means across three repetitions. The intervals resample prompts 2,000 times. [Read the analysis](../results/speed/README.md) or [regenerate both figures](../results/speed/README.md#reproduce-the-figures).

## Memory and storage

[Weight file size](../results/memory/full-20261214T162221Z/analysis/storage.png) | [GPU memory by context length](../results/memory/full-20261214T162221Z/analysis/context_scaling.png) | [Memory at the shared context length](../results/memory/full-20261214T162221Z/analysis/memory_team_context.png)
