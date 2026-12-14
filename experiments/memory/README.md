# Memory and storage — Elizabeth

**Final run done on December 14, 2026.**

## Question

How much disk space, GPU memory and RAM does each version of Qwen2.5-3B-Instruct need on one laptop, and how much extra memory does a longer context add?

## What is measured

**Storage** (no model is run):

- The weight file's size on disk, checked against the pinned size and sha256 in [configs/models.json](../../configs/models.json).
- Bits per weight = file bytes × 8 ÷ number of parameters (3,085,938,688 for every version).
- The total size of all five weight files.

**Runtime memory**, for every version at every context length ("block"):

1. Nothing loaded (baseline), 3 seconds.
2. Load the model with the speed experiment's warm-up prompt.
3. Loaded and idle, 3 seconds.
4. Answer 8 MT-Bench prompts (one per category).
5. Unload, wait for Ollama's model process to exit, then 2 seconds with nothing loaded.

Every 0.1 seconds the script records:

- **GPU memory:** the whole card's use from `nvidia-smi`, minus the baseline just before loading. On Windows, `nvidia-smi` does not report GPU memory per program.
- **RAM:** the working set of Ollama's model process (`llama-server.exe` on Windows), so the Python script and the Ollama server are not counted.

Each block reports both as **idle** (average while loaded and idle) and **peak** (highest reading from loading through answering).

**Background check:** subtracting the baseline only works if other programs' GPU use stays the same. A block is flagged if the GPU readings before loading or while loaded move, or the card does not return to the baseline after unloading, by more than 100 MiB (in steady blocks of the pilot and the final run they moved at most 6 MiB). Flagged blocks' GPU numbers are left out of the averages and listed in the report; their RAM numbers are kept, because RAM is measured for Ollama's process alone.

**Sleep check:** readings come every 0.1 s. If they pause for more than 5 s while a model is loaded, the computer slept or stalled, which disturbs both GPU and RAM numbers. The analysis leaves such blocks out entirely and lists them in the report.

**Settings** match the speed experiment and are read from [configs/benchmark.json](../../configs/benchmark.json): temperature 0, seed 42, output cap 256 tokens, one request at a time, hash-checked prompts. The team's context is 2048 tokens; the extra contexts are 4096, 8192, 16384 and 32768 (the model's maximum). Each round runs every (version, context) pair once in a shuffled order with a fixed seed; 3 rounds give 5 versions × 5 contexts × 3 = **75 blocks and 600 answers**.

## The Q2 version

Ollama's `qwen2.5:3b-instruct-q2_K` answers with repeated characters such as "4333333" (on both GPU and CPU on the test laptop, matching Kevin's result on a Mac). Ollama often stops these answers with `token repeat limit reached`. The script records them as `aborted_repeat_limit` and keeps measuring: the model was loaded and generating, so its memory use counts even though its answers do not. Any other error stops the run.

Size and memory do not depend on whether the answers make sense, so this experiment uses the same Q2 file as the rest of the team.

## Before running

- Keep the laptop plugged in, use the same power mode every time, and record both with `--notes`.
- Close programs that use the GPU (games, emulators such as MuMuPlayer, video in a browser); check with `nvidia-smi`.
- Keep the screen on and leave the laptop alone during the run. In the pilot run, Windows' desktop manager (`dwm.exe`) held about 2 GB of the card and released it partway through a block.
- `ollama ps` should show no model loaded.
- **Windows and Git:** if Git's `core.autocrlf` is `true`, the prompt files get Windows line endings and the prompt check fails ("Prompt hash differs"). Restore them from the repository root with:

```powershell
python -c "from pathlib import Path; [p.write_bytes(p.read_bytes().replace(b'\r\n', b'\n')) for p in Path('data').glob('*.jsonl')]"
```

## How to run

From the repository root, with Ollama running and the five models installed (`python experiments/speed/setup_models.py --pull`):

```powershell
python -m pip install -r requirements.txt
python experiments/memory/measure_memory.py --pilot --notes "Plugged in; Best performance mode; GPU apps closed"
python experiments/memory/measure_memory.py --notes "Plugged in; Best performance mode; GPU apps closed"
```

The pilot runs 10 short blocks (contexts 2048 and 32768, 2 prompts each). `--storage-only` measures storage without loading any model. Each run writes a new folder `results/memory/MODE-TIMESTAMP/` with the tables, figures and report in its `analysis/` folder. To redo only the analysis: `python experiments/memory/analyze_memory.py RUN_FOLDER --output RUN_FOLDER/analysis-2`.

Software tests (a fake Ollama server, never measurements):

```powershell
python -m unittest discover -s experiments/memory -p "test_*.py" -v
```

## Output files

| File | Contents |
| --- | --- |
| metadata.json | Status, settings, hardware, Git commit, Ollama version, other GPU programs at the start |
| storage.csv | Per version: file bytes, parameters, bits per weight |
| plan.json / prompts.json | Block order and the prompts used |
| blocks.jsonl | One summary per block: GPU idle and peak, RAM idle and peak, fully on GPU, background check, stopped answers |
| samples.csv | Every 0.1-second sample, labeled by block and phase |
| requests.jsonl | Every answer, with token counts and any error |
| analysis/summary.csv | Mean, lowest and highest over rounds for each version and context |
| analysis/report.md | Tables and figures: storage.png, memory_team_context.png, context_scaling.png |

## Limitations

- GPU memory is whole-card use minus a baseline. Blocks where other programs' use changed by more than 100 MiB are set aside, but smaller changes still add noise.
- Peaks are sampled every 0.1 seconds and can miss shorter spikes.
- Ollama reserves the full context's memory when it loads a model, so long-context numbers show what is reserved, not what short prompts fill.
- Results depend on Ollama's defaults and version (0.40.22) and come from one laptop (RTX 5070 Ti Laptop GPU, 12 GB; 32 GB RAM).

## Results and discussion

**Final run:** [full-20261214T162221Z](../../results/memory/full-20261214T162221Z/analysis/report.md), complete; all 75 blocks were steady and fully on the GPU. Sizes are in GB (1 GB = 10⁹ bytes, the unit `ollama list` uses).

### Storage

![Storage per version](../../results/memory/full-20261214T162221Z/analysis/storage.png)

| Version | Weight file (GB) | Share of FP16 | Bits per weight |
| --- | --- | --- | --- |
| FP16 | 6.178 | 100% | 16.02 |
| Q8 | 3.285 | 53% | 8.52 |
| Q6 | 2.538 | 41% | 6.58 |
| Q4 | 1.930 | 31% | 5.00 |
| Q2 | 1.275 | 21% | 3.30 |

All five files together take 15.21 GB.

Q8 is about half the size of FP16, and Q4 is under a third. Every version is above the number in its name, Q2 the most (3.30 bits per weight instead of 2). Quantized files store scaling numbers alongside the weights and keep some weights at higher precision. Q8 stores one 16-bit scaling number for every 32 weights, which gives 8 + 16 ÷ 32 = 8.5 bits per weight. Q4 keeps some weights at 6 bits, and Q2 keeps some at 3, 4 and 6 bits. Both store the word table (which turns word pieces into numbers) at 6 bits. FP16 is slightly above 16 because its small norm and bias weights are stored at 32 bits and the file includes the tokenizer.

### Memory at the team's context (2,048 tokens)

![Runtime memory at 2,048 tokens](../../results/memory/full-20261214T162221Z/analysis/memory_team_context.png)

| Version | GPU memory (GB) | GPU memory minus file size (GB) | RAM idle (GB) | RAM peak (GB) |
| --- | --- | --- | --- | --- |
| FP16 | 6.57 | 0.39 | 1.20 | 1.28 |
| Q8 | 3.63 | 0.35 | 0.82 | 0.90 |
| Q6 | 2.89 | 0.35 | 0.75 | 0.82 |
| Q4 | 2.28 | 0.35 | 0.76 | 0.84 |
| Q2 | 1.63 | 0.35 | 0.77 | 0.84 |

GPU memory is the peak; idle was within 0.01 GB of it for every version. Every block ran fully on the GPU. The GPU numbers were identical in all three rounds, and RAM changed by less than 0.01 GB between rounds.

### Longer contexts

![GPU memory by context length](../../results/memory/full-20261214T162221Z/analysis/context_scaling.png)

Peak GPU memory (GB):

| Version | 2,048 | 4,096 | 8,192 | 16,384 | 32,768 | Added |
| --- | --- | --- | --- | --- | --- | --- |
| FP16 | 6.57 | 6.65 | 6.89 | 7.21 | 7.85 | +1.28 |
| Q8 | 3.63 | 3.71 | 3.96 | 4.28 | 4.92 | +1.28 |
| Q6 | 2.89 | 2.97 | 3.21 | 3.53 | 4.17 | +1.28 |
| Q4 | 2.28 | 2.36 | 2.60 | 2.92 | 3.56 | +1.28 |
| Q2 | 1.63 | 1.70 | 1.95 | 2.27 | 2.91 | +1.28 |

Going from 2,048 to 32,768 tokens adds 1.28 GB of GPU memory to every version. RAM grows by about 0.08 GB.

### Discussion

**What the GPU memory holds.** Ollama's `server.log` (`%LOCALAPPDATA%\Ollama\server.log` on Windows) lists what it reserves when it loads a model. The lines for all 75 loads in the final run are saved in [ollama_memory_log.txt](../../results/memory/full-20261214T162221Z/ollama_memory_log.txt), and each version and context gave the same values in all three rounds. For Q4 at 2,048 tokens:

| Part | GB |
| --- | --- |
| Model weights | 1.92 |
| KV cache (saved keys and values for every token in the context) | 0.08 |
| Working space for the calculations | 0.09 |
| Not listed in the log | 0.19 |
| **Measured** | **2.28** |

The weights on the GPU are about the size of the whole file (1.92 GB vs. the 1.93 GB file). The word table is used twice: at the start to turn word pieces into numbers, and at the end to pick the next token. Ollama keeps the copy for the end on the GPU and the copy for the start in RAM. The remaining 0.19 GB (0.23 GB for FP16) is not in the log. It is about the same for every version, so it is most likely the GPU driver's own setup rather than part of the model, but this was not confirmed. The KV cache, working space and unlisted part together are why every version needs about 0.35 GB more GPU memory than its file size at 2,048 tokens.

**Why longer contexts cost the same for every version.** The KV cache is not quantized. For every token in the context, each of the model's 36 layers saves a key and a value, so the model does not have to redo that work for each new token. Quantization only shrinks the weights; Ollama stores the KV cache as 16-bit numbers in every version (the log shows `K (f16)` and `V (f16)`). Per token, the cache takes:

36 layers × 2 (a key and a value) × 2 key-value heads × 128 numbers per head × 2 bytes per number = 36,864 bytes

The 30,720 extra tokens from 2,048 to 32,768 need 30,720 × 36,864 bytes = 1.13 GB. The working space grows by another 0.15 GB, and the two together match the measurements to within 0.001 GB at every context length. Ollama reserves this when the model loads, even though the prompts were at most 201 tokens long, so these numbers are what each version reserves for that context, not what a short prompt fills.

Because this cost is the same for every version, quantization saves less at longer contexts. Q4 needs 35% of FP16's GPU memory at 2,048 tokens and 45% at 32,768. Q2 at 32,768 tokens (2.91 GB) needs more than Q4 at 2,048 (2.28 GB).

**Why RAM is small and out of order.** Every version fit on the GPU, so RAM only holds the start copy of the word table, a small working space, and Ollama's own program (about 0.5 GB). The table is 0.62 GB in FP16 and 0.33 GB in Q8, but Q6, Q4 and Q2 all store it at 6 bits (0.26 GB), so those three use nearly the same RAM. Q4 and Q2 come out 0.01–0.02 GB above Q6; that difference is in the program part, not the model. In every block, RAM peaked while answering, about 0.08 GB above idle.

**Why idle and peak GPU memory are nearly the same.** Ollama reserves everything when it loads the model, so answering adds at most 0.01 GB. The number to plan for is what a version takes to load.

**What this shows and what it does not:**

- It shows how much disk, GPU memory and RAM each version needs with Ollama 0.40.22 on the test laptop. The numbers are repeatable (identical GPU numbers in all three rounds), and the growth with context matches Ollama's own log.
- The biggest saving is FP16 → Q8, which cuts about 2.9 GB of both disk and GPU memory. Each step after that saves 0.6–0.75 GB, so whether going below Q8 is worth it depends on the accuracy and speed results.
- It does not show whether the smaller versions still give good answers, because memory use does not depend on answer quality. Q2 is the smallest version, but all 120 of its answers were nonsense: Ollama stopped 45 for endless repetition, and the other 75 ran to the 256-token limit with repeated digits, commas and blank lines.
- It does not cover other hardware. On the laptop's 12 GB GPU, every version fit at every context, including FP16 at 32,768 tokens (7.85 GB). FP16 needs 6.57 GB at the team's context, more than a 6 GB GPU has, while Q4 needs 2.28 GB. On a GPU that is too small, Ollama splits the model between the GPU and RAM; that case was not tested.
- It uses Ollama's default settings. Ollama can also store the KV cache at lower precision, which would shrink the long-context numbers; the default was kept so the settings match the rest of the team's.
