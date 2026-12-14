# LLM Quantization: Accuracy and Efficiency

A four-person investigation of how quantization affects **Qwen2.5-3B-Instruct**, running locally through **Ollama and Python**.

**Status:** Code-correctness experiment (Kevin) complete. Math (Andrew), speed (Micah), and resource (Elizabeth) experiments pending.

**Presentation:** Video link pending. Add the final 10–15-minute recording here before submission.

## 1. Purpose and background

How do lower-precision model weights affect math accuracy, code correctness, generation speed, memory use, and storage? We will compare five variants of the same checkpoint and identify useful accuracy–efficiency trade-offs on our hardware.

Quantization represents weights with fewer bits. It reduces weight storage, but its effects on accuracy and speed depend on the quantization method, runtime, and hardware. Connections to the course include model representation, inference, evaluation design, and deployment constraints. Expand the background review using [sources and citations](docs/sources.md).

## 2. Methods

| Condition | Planned representation | Status |
| --- | --- | --- |
| FP16 | 16-bit floating point | Artifact unverified |
| Q8_0 | 8-bit quantization | Artifact unverified |
| Q6_K | 6-bit K-quantization | Artifact unverified |
| Q4_K_M | Mixed quantization using predominantly 4-bit weights | Artifact unverified |
| Q2_K | 2-bit K-quantization | Artifact unverified |

**Quantization background (Kevin).** Quantization means storing the model's numbers with fewer bits so the model takes up less space, kind of like saving a photo at a lower quality. All five versions were shrunk ahead of time and saved in a file type called GGUF, which Ollama runs. Q8 uses a simple method, while Q6, Q4, and Q2 use a newer method that keeps some of the most important parts of the model more accurate. Using fewer bits makes the model smaller and usually faster, but it also adds more rounding error. Earlier research found that 8 bits is almost as good as the original, around 4 bits loses a little quality, and 2 to 3 bits gets much worse. The full explanation and sources are in [docs/quantization-theory.md](docs/quantization-theory.md).

These labels describe intended conditions, not verified Ollama tags. Use the same underlying **Qwen/Qwen2.5-3B-Instruct** checkpoint, tokenizer, and chat template. Effective bits per weight include metadata and may differ from the label. Record exact sources, revisions, hashes, and local identifiers in [configs/models.json](configs/models.json). Do not treat `ollama pull qwen2.5:3b` as downloading all five variants.

## 3. Evaluation

| Owner | Investigation | Evaluation plan |
| --- | --- | --- |
| Andrew | Math | Accuracy against validated reference answers; dataset selection pending |
| Kevin | Coding | HumanEval (164 coding problems with tests), percent of problems solved, and a comparison against FP16 on each problem ([details](experiments/coding/README.md)) |
| Micah | Speed | All 80 MT-Bench first-turn prompts, three repetitions per condition |
| Elizabeth | Resources | Model file size, inference RAM and GPU memory; coordinate prompts with Micah |

Every experiment must reuse its selected questions across all five variants. The team can use different datasets for different tasks. MT-Bench has only 10 math and 10 coding questions; GSM8K and HumanEval are possible supplements. Dataset choices must be fixed before collecting final results.

For speed, measure generation tokens/second and end-to-end request latency, alongside output token counts and timing components. The proposed full workload is **80 × 5 × 3 = 1,200 measured requests**, excluding warm-ups. This adapts MT-Bench prompts as a workload; it is not the official multi-turn MT-Bench quality evaluation.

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

Before final experiments, save the installed versions with `python -m pip freeze > results/python-environment.txt` and record the Ollama version. The starter dependencies are not yet a tested, locked benchmark environment.

## Data and execution status

The repository includes [80 first-turn prompts](data/mt_bench_first_turn.jsonl), the unchanged upstream question file, and a provenance manifest with the source commit and SHA-256 hashes. To reproduce the extraction:

```bash
python scripts/prepare_prompts.py
```

This command uses Python's standard library and downloads from a fixed FastChat commit. It does not run a model. Each experiment folder contains its implementation plan; benchmark scripts and their run commands must be added by their owners.

## 4. Results

Put measured records in [results/](results/README.md) and plots in [figures/](figures/README.md). Report variability, sample counts, and failures.

### 4.1 Math accuracy — Andrew

Pending.

### 4.2 Code correctness — Kevin

![HumanEval pass@1](figures/coding/pass_at_1.png)

| Version | File size | Problems solved | Likely range | Lost / gained compared to FP16 |
| --- | --- | --- | --- | --- |
| FP16 | 6.2 GB | 67.7% (111/164) | 60.2–74.4% | — |
| Q8_0 | 3.3 GB | 69.5% (114/164) | 62.1–76.0% | 1 / 4 (p = 0.38) |
| Q6_K | 2.5 GB | 69.5% (114/164) | 62.1–76.0% | 6 / 9 (p = 0.61) |
| Q4_K_M | 1.9 GB | 67.1% (110/164) | 59.6–73.8% | 13 / 12 (p = 1.00) |
| Q2_K | 1.3 GB | 0.0% (0/164) | 0.0–2.3% | 111 / 0 (p < 0.001) |

Each model got one try per problem with randomness turned off and a length limit of 512 tokens. Everything was run on an Apple M1 Pro with 16 GB of memory using Ollama 0.34.3. The failure breakdown and run instructions are in [experiments/coding/README.md](experiments/coding/README.md).

### 4.3 Generation speed — Micah

Pending.

### 4.4 RAM, GPU memory, and storage — Elizabeth

Pending.

## 5. Discussion

### 5.1 Math — Andrew

Pending.

### 5.2 Code — Kevin

Shrinking the model all the way down to Q4 did not make it any worse at coding. Q8, Q6, and Q4 all scored within about 2 points of the original, and none of those differences were big enough to be more than random chance. Q4 got the same score while being less than a third of the size. Getting the same score does not mean the models act exactly the same though, since Q4 missed 13 problems that FP16 solved and solved 12 that FP16 missed. Q2 failed completely and scored 0%, writing repeated numbers like "4333333" instead of code. This same file also failed on simple questions that had nothing to do with code, while Qwen's official Q2 file answered normally. Because of this, the Q2 result is most likely caused by a broken file and not by the real effect of shrinking to 2 bits.

### 5.3 Speed — Micah

Pending.

### 5.4 Resources — Elizabeth

Pending.

### 5.5 Combined trade-offs — team

Pending.

## 6. Limitations and conclusions

### Per-experiment limitations

- **Math (Andrew):** pending.
- **Code (Kevin)** Each model only got one try per problem, so each score could be off by about 7 points. Qwen may have seen these problems during training. The code is pulled out of each answer automatically, the Q2 file is most likely broken, the versions use slightly different shrinking methods, and everything was run on one laptop.
- **Speed (Micah):** pending.
- **Resources (Elizabeth):** pending.

### Shared limitations

One model family and size, limited tasks, hardware dependence, benchmark familiarity, mixed quantization schemes, and a fixed output cap. First-turn timing does not establish multi-turn conversation quality or long-context performance.

### Conclusions and next steps — team

Pending. Conclusions must follow the observed evidence.

## Repository guide

- [CONTRIBUTIONS.md](CONTRIBUTIONS.md): ownership and completed-work log.
- [configs/](configs/models.json): exact model records and proposed shared settings.
- [data/](data/README.md): prompts and provenance.
- [experiments/](experiments/speed/README.md): four experiment folders.
- [docs/sources.md](docs/sources.md): sources, licenses, and citations.
- [docs/presentation.md](docs/presentation.md): presentation and submission checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md): team Git workflow.

Model weights are excluded from Git. Third-party assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The team has not yet selected a license for its original code.
