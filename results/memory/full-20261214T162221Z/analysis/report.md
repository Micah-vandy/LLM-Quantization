# Memory and storage results

Run status: **completed**. Ollama 0.40.22; GPU: NVIDIA GeForce RTX 5070 Ti Laptop GPU, 12227 MiB, 592.01, [N/A]. Notes: Full run; plugged in; power mode not recorded; no other GPU apps at start. Other programs on the GPU at the start: explorer.exe.

## Storage

| Version | Weight file (GB) | Share of FP16 | Bits per weight |
| --- | --- | --- | --- |
| FP16 | 6.178 | 100% | 16.02 |
| Q8 | 3.285 | 53% | 8.52 |
| Q6 | 2.538 | 41% | 6.58 |
| Q4 | 1.930 | 31% | 5.00 |
| Q2 | 1.275 | 21% | 3.30 |

All weight files together: 15.21 GB.

## Runtime memory at the team's context (2048 tokens)

| Version | GPU idle (GB) | GPU peak (GB, range) | RAM idle (GB) | RAM peak (GB) | Fully on GPU |
| --- | --- | --- | --- | --- | --- |
| FP16 | 6.56 | 6.57 (6.57-6.57) | 1.20 | 1.28 | 3/3 |
| Q8 | 3.63 | 3.63 (3.63-3.63) | 0.82 | 0.90 | 3/3 |
| Q6 | 2.88 | 2.89 (2.89-2.89) | 0.75 | 0.82 | 3/3 |
| Q4 | 2.27 | 2.28 (2.28-2.28) | 0.76 | 0.84 | 3/3 |
| Q2 | 1.62 | 1.63 (1.63-1.63) | 0.77 | 0.84 | 3/3 |

## Peak GPU memory by context length (GB)

| Version | 2,048 | 4,096 | 8,192 | 16,384 | 32,768 |
| --- | --- | --- | --- | --- | --- |
| FP16 | 6.57 | 6.65 | 6.89 | 7.21 | 7.85 |
| Q8 | 3.63 | 3.71 | 3.96 | 4.28 | 4.92 |
| Q6 | 2.89 | 2.97 | 3.21 | 3.53 | 4.17 |
| Q4 | 2.28 | 2.36 | 2.60 | 2.92 | 3.56 |
| Q2 | 1.63 | 1.70 | 1.95 | 2.27 | 2.91 |

## Figures

![storage](storage.png)
![memory_team_context](memory_team_context.png)
![context_scaling](context_scaling.png)

GPU memory is the whole card's use while loaded minus its use just before loading. RAM is the working set of Ollama's model process. Both are sampled every 0.1 s. Idle is the average while loaded and idle; peak is the highest reading from loading through answering. Values are the mean over rounds.

**Answers stopped by Ollama for endless repetition:** Q2 45/120. The model was loaded and generating, so memory still counts; the answers are unusable.
