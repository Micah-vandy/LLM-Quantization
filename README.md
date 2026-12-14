# LLM Quantization: Accuracy and Efficiency

A four-person investigation of how quantization affects **Qwen2.5-3B-Instruct**, running locally through **Ollama and Python**.

**[Speed comparison](results/speed/README.md) · [PDF report](results/speed/Micah-Speed-Report.pdf) · [Measurements](results/speed/measurements.csv)**

Q4 returned a response to all 240 requests and had the lowest mean wait among the versions with full coverage. The team’s math, coding and resource results are pending.

**Presentation:** Video link pending. Add the final 10–15-minute recording here before submission.

## 1. Purpose and background

How do lower-precision model weights affect math accuracy, code correctness, generation speed, memory use, and storage? We will compare five variants of the same checkpoint and identify useful accuracy–efficiency trade-offs on our hardware.

Quantization represents weights with fewer bits. It reduces weight storage, but its effects on accuracy and speed depend on the quantization method, runtime, and hardware. Connections to the course include model representation, inference, evaluation design, and deployment constraints. Expand the background review using [sources and citations](docs/sources.md).

## 2. Methods

| Condition | Weight representation | Speed test on RTX 5070 Ti |
| --- | --- | --- |
| FP16 | 16-bit floating point | 240 of 240 returned |
| Q8_0 | 8-bit quantization | 240 of 240 returned |
| Q6_K | 6-bit K-quantization | 240 of 240 returned |
| Q4_K_M | Mixed quantization using predominantly 4-bit weights | 240 of 240 returned |
| Q2_K | 2-bit K-quantization | 135 of 240 returned |

Exact Ollama tags, published manifest/model-layer hashes, and source links are recorded in [configs/models.json](configs/models.json). All five are Qwen2.5 3B Instruct variants with matching registry template/system/license layers; the speed runner checks installed digests and model metadata. The upstream checkpoint revision and conversion-tool version are not established by the registry. Effective bits per weight include metadata and may differ from the label. Do not treat `ollama pull qwen2.5:3b` as downloading all five variants.

## 3. Evaluation

| Owner | Investigation | Evaluation plan |
| --- | --- | --- |
| Andrew | Math | Accuracy against validated reference answers; dataset selection pending |
| Kevin | Coding | Fraction of solutions passing validated tests; dataset selection pending |
| Micah | Speed | All 80 MT-Bench first-turn prompts, three repetitions per condition |
| Elizabeth | Resources | Model file size, inference RAM and GPU memory; coordinate prompts with Micah |

Every experiment must reuse its selected questions across all five variants. The team can use different datasets for different tasks. MT-Bench has only 10 math and 10 coding questions; GSM8K and HumanEval are possible supplements. Dataset choices must be fixed before collecting final results.

Micah timed **80 prompts × 5 versions × 3 repetitions = 1,200 scheduled requests** on one RTX 5070 Ti. The benchmark used first-turn MT-Bench prompts as a timing workload. We tracked token generation rate, client request time, output length and completion. The 40-request pilot and warm-ups are separate.

See the [shared protocol](docs/experiment-protocol.md) before collecting results.

## Setup

Install Python 3.10+, Git, and [Ollama](https://ollama.com/download). GPU measurements run on the team's own computers; this repository does not provision a GPU.

```bash
git clone https://github.com/Micah-vandy/LLM-Quantization.git
cd LLM-Quantization
python -m venv .venv
```

Activate the environment in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```bash
source .venv/bin/activate
```

Then install the starting dependencies:

```bash
python -m pip install -r requirements.txt
```

For new experiments, save the installed versions with `python -m pip freeze > results/python-environment.txt` and record the Ollama version. The [speed run metadata](results/speed/run.json) lists the versions used for the published measurements.

## Data and execution status

The repository includes [80 first-turn prompts](data/mt_bench_first_turn.jsonl), the unchanged upstream question file, and a provenance manifest with the source commit and SHA-256 hashes. To reproduce the extraction:

```bash
python scripts/prepare_prompts.py
```

This command uses Python's standard library and downloads from a fixed FastChat commit. It does not run a model.

### Reproduce the speed figures from the saved results

After installing the dependencies, run this command from the repository root. It works without a GPU or Ollama and writes to a new directory.

```bash
python experiments/speed/reproduce.py --output build/speed
```

See the [report and data guide](results/speed/README.md#reproduce-the-figures) for definitions and file links.

### Run Micah's speed experiment

Follow the [laptop setup and full protocol](experiments/speed/README.md), then use these commands with your virtual environment's Python:

```bash
python experiments/speed/run_local.py --pull
python experiments/speed/run_local.py --full
```

The first command downloads the five models and runs a 40-request pilot with automatic graphs. Review that pilot before the second command, which runs all 1,200 measured requests and generates tables, four figures, and a Markdown results report in `results/speed/full-TIMESTAMP/analysis/`. Add `--notes` to record laptop power/performance mode. Measurements run on the computer executing the command; these scripts do not remotely access a laptop from a cloud workspace.

Software validation:

```bash
python -m unittest discover -s experiments/speed -p "test_*.py" -v
```

These tests use synthetic responses to validate software behavior, not to measure model performance. The other experiment folders still contain plans awaiting their owners' implementations.

## 4. Results

### Generation speed and completion

On the 45 prompts where every version returned a response in all three repetitions, **Q4 generated tokens at 2.19 times the FP16 rate**. Mean client request time fell from 3.99 to 2.93 seconds, a 26.5% reduction.

![Mean generation speed on 45 common prompts and responses returned out of 240 per version](figures/speed/speed-and-completion.png)

| Version | Tokens/s | Mean speedup vs. FP16 | Mean request time | Responses returned |
| --- | ---: | ---: | ---: | ---: |
| FP16 | 114.95 | 1.00× | 3.99 s | 240/240 |
| Q8 | 180.45 | 1.57× | 3.30 s | 240/240 |
| Q6 | 216.32 | 1.88× | 3.12 s | 240/240 |
| **Q4** | **252.28** | **2.19×** | **2.93 s** | **240/240** |
| Q2 | 282.96 | 2.47× | 3.00 s | 135/240 |

Timing uses 135 responses per version. Completion includes every scheduled request. We averaged the three repetitions within each prompt, then averaged the paired speed ratios against FP16. Error bars show 95% intervals from 2,000 bootstrap samples of prompts.

[Full analysis](results/speed/README.md) · [PDF](results/speed/Micah-Speed-Report.pdf) · [Comparison tables](results/speed/comparisons.csv) · [Completion rates](results/speed/completion.csv) · [Run metadata](results/speed/run.json)

## 5. Discussion

Q2 generated tokens fastest, yet only **56.25%** of its requests returned a response. The same 35 prompts hit Ollama’s repeat limit in all three repetitions, even after a retry. Every Q2 response that came back reached the 256-token cap. For example, when asked to draft an email, [Q2 produced repeated digits](results/speed/README.md#what-q2-returned-on-an-email-task). A returned response can still be unusable.

Excluding those 35 prompts changed the mix of tasks, especially coding and extraction. We therefore repeated the analysis on all 80 prompts for the four versions with complete coverage. Q4 generated tokens faster than FP16 on all 80 and finished sooner on 79. It saved **1.01 seconds per request** on average (95% paired interval of 0.91–1.10 seconds).

![Average time saved relative to FP16 across all 80 prompts, with paired 95% intervals](figures/speed/latency-savings.png)

## 6. Limitations and conclusions

**Q4 offered the best combination of speed and completion on this machine.** That conclusion applies to warm, single-request inference with Qwen2.5-3B-Instruct, Ollama 0.40.22 and a 256-token output limit. Timing excludes failed attempts and recovery. A different GPU, model conversion, runtime or output length could change the ranking. The experiment cannot isolate the cause of Q2’s failures.

The team’s overall recommendation also depends on Andrew’s math accuracy, Kevin’s code correctness and Elizabeth’s resource measurements.

## Repository guide

- [CONTRIBUTIONS.md](CONTRIBUTIONS.md): ownership and completed-work log.
- [configs/](configs/models.json): exact model records and shared settings.
- [data/](data/README.md): prompts and provenance.
- [experiments/](experiments/speed/README.md): four experiment folders.
- [docs/sources.md](docs/sources.md): sources, licenses, and citations.
- [docs/presentation.md](docs/presentation.md): presentation and submission checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md): team Git workflow.

Model weights are excluded from Git. Third-party assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The team has not yet selected a license for its original code.
