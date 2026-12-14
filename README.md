# LLM Quantization: Accuracy and Efficiency

A four-person investigation of how quantization affects **Qwen2.5-3B-Instruct**, running locally through **Ollama and Python**.

**Status:** Micah’s speed benchmark, analysis, and software tests are implemented. All five Ollama registry variants and their published hashes are verified. Real laptop measurements, the remaining experiment implementations, and final results are pending.

**Presentation:** Video link pending. Add the final 10–15-minute recording here before submission.

## 1. Purpose and background

How do lower-precision model weights affect math accuracy, code correctness, generation speed, memory use, and storage? We will compare five variants of the same checkpoint and identify useful accuracy–efficiency trade-offs on our hardware.

Quantization represents weights with fewer bits. It reduces weight storage, but its effects on accuracy and speed depend on the quantization method, runtime, and hardware. Connections to the course include model representation, inference, evaluation design, and deployment constraints. Expand the background review using [sources and citations](docs/sources.md).

## 2. Methods

| Condition | Planned representation | Status |
| --- | --- | --- |
| FP16 | 16-bit floating point | Registry tag and hash verified; local run pending |
| Q8_0 | 8-bit quantization | Registry tag and hash verified; local run pending |
| Q6_K | 6-bit K-quantization | Registry tag and hash verified; local run pending |
| Q4_K_M | Mixed quantization using predominantly 4-bit weights | Registry tag and hash verified; local run pending |
| Q2_K | 2-bit K-quantization | Registry tag and hash verified; local run pending |

Exact Ollama tags, published manifest/model-layer hashes, and source links are recorded in [configs/models.json](configs/models.json). All five are Qwen2.5 3B Instruct variants with matching registry template/system/license layers; the speed runner checks installed digests and model metadata. The upstream checkpoint revision and conversion-tool version are not established by the registry. Effective bits per weight include metadata and may differ from the label. Do not treat `ollama pull qwen2.5:3b` as downloading all five variants.

## 3. Evaluation

| Owner | Investigation | Evaluation plan |
| --- | --- | --- |
| Andrew | Math | Accuracy against validated reference answers; dataset selection pending |
| Kevin | Coding | Fraction of solutions passing validated tests; dataset selection pending |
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

This command uses Python's standard library and downloads from a fixed FastChat commit. It does not run a model.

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
