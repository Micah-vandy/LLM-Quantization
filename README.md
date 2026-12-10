# LLM Quantization: Accuracy and Efficiency

A four-person investigation of how quantization affects **Qwen2.5-3B-Instruct**, running locally through **Ollama and Python**.

**Status:** Project scaffold and prompt data are ready. Experiments have not been implemented or run; there are no measured results yet. Exact model artifacts still need verification.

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

These labels describe intended conditions, not verified Ollama tags. Use the same underlying **Qwen/Qwen2.5-3B-Instruct** checkpoint, tokenizer, and chat template. Effective bits per weight include metadata and may differ from the label. Record exact sources, revisions, hashes, and local identifiers in [configs/models.json](configs/models.json). Do not treat `ollama pull qwen2.5:3b` as downloading all five variants.

## 3. Evaluation

| Owner | Investigation | Evaluation plan |
| --- | --- | --- |
| Member 1 — name pending | Math | Accuracy against validated reference answers; dataset selection pending |
| Member 2 — name pending | Coding | Fraction of solutions passing validated tests; dataset selection pending |
| Micah | Speed | All 80 MT-Bench first-turn prompts, three repetitions per condition |
| Member 4 — name pending | Resources | Model file size, inference RAM and GPU memory; coordinate prompts with Micah |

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

Pending. Put measured records in [results/](results/README.md), plots in [figures/](figures/README.md), and link the final figures and tables here. Report variability, sample counts, and failures. Do not present estimates or example values as measurements.

## 5. Discussion

Pending measured results. Explain trade-offs, unexpected outcomes, and failure examples. Distinguish model quality from response length, truncation, runtime effects, and CPU offloading. There may be several useful trade-offs rather than one universally best condition.

## 6. Limitations and conclusions

Planned limitations include one model family and size, limited tasks, hardware dependence, benchmark familiarity, mixed quantization schemes, and a fixed output cap. First-turn timing does not establish multi-turn conversation quality or long-context performance. Final conclusions and next steps must follow the observed evidence.

## Repository guide

- [CONTRIBUTIONS.md](CONTRIBUTIONS.md): ownership and completed-work log.
- [configs/](configs/models.json): exact model records and proposed shared settings.
- [data/](data/README.md): prompts and provenance.
- [experiments/](experiments/speed/README.md): four experiment folders.
- [docs/sources.md](docs/sources.md): sources, licenses, and citations.
- [docs/presentation.md](docs/presentation.md): presentation and submission checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md): team Git workflow.

Model weights are excluded from Git. Third-party assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The team has not yet selected a license for its original code.
