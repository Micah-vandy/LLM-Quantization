# Sources, licenses, and citations

## Model

- Checkpoint: [Qwen/Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct). Its [configuration](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/config.json) lists 36 layers, 16 attention heads, 2 key-value heads, a hidden size of 2,048, shared input and output embeddings, and a maximum context of 32,768 tokens.
- License: the [Qwen Research License Agreement](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) (release date September 19, 2024), marked `qwen-research` on the model card, not Apache-2.0. It allows use only for non-commercial purposes, which it defines as "research or evaluation purposes only"; commercial use requires a separate license from Alibaba Cloud. This project only evaluates the model.
- The repository does not include model weights. Anyone who redistributes the weights must include the notice "Qwen is licensed under the Qwen RESEARCH LICENSE AGREEMENT, Copyright (c) Alibaba Cloud. All Rights Reserved." and mark any changed files. The license's "Built with Qwen" rule applies only to AI models trained or improved with Qwen, which this project does not do.
- Versions tested: five [Ollama Qwen2.5 tags](https://ollama.com/library/qwen2.5/tags), `3b-instruct-fp16`, `3b-instruct-q8_0`, `3b-instruct-q6_K`, `3b-instruct-q4_K_M`, and `3b-instruct-q2_K`. Their published manifest and model-layer hashes were verified on 2026-12-14 and are recorded in [configs/models.json](../configs/models.json). Before measuring, the speed and memory scripts check each installed model's digest, quantization level, family, parameter count, template, and system prompt. The upstream checkpoint revision and conversion-tool version behind Ollama's files are not published and remain unverified.
- The coding experiment also checked Qwen's own Q2 file, [Qwen/Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) (`hf.co/Qwen/Qwen2.5-3B-Instruct-GGUF:Q2_K`, same license), to test whether Ollama's Q2 file was broken. It is not used in any reported result.
- Citation: Qwen Team (2024), [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115).

## Evaluation data

### MT-Bench questions (math, speed, and memory)

- Source: [MT-Bench questions in FastChat](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl).
- License: the FastChat repository is Apache-2.0; a copy is included at [licenses/FastChat-LICENSE](../licenses/FastChat-LICENSE).
- Snapshots: speed and memory use commit `587d5cfa1609a43d192cedb8441cac3c17db105d` ([data/mt_bench_manifest.json](../data/mt_bench_manifest.json)). Math uses commit `b494d0c6b4e7935f1764f8439e75da3e66beccc7` ([experiments/math/math/data/math_questions.json](../experiments/math/math/data/math_questions.json)). Both commits have the same question file (SHA-256 `119565adbab82227089cefdb44c8d7e2cf04dc0a0ec233634c82e7d4e2a944f7`).
- Use:
  - Speed: all 80 first-turn questions, three repetitions per version.
  - Math: the 10 math conversations (IDs 111–120), both turns. The answer key was solved independently and is not taken from FastChat.
  - Memory: 8 first-turn questions, one per category.
- Changes: the extracted first-turn file keeps only each question's ID, category, and unchanged first-turn text. The original category names and IDs are retained.
- Citation: Zheng et al. (2023), [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).

### HumanEval (code correctness)

- Source: [openai/human-eval](https://github.com/openai/human-eval) at commit `b9453e8f1865df0a0057a1383767caa400acfbcf`: 164 Python problems with tests. Hashes and the retrieval date are in [data/humaneval/manifest.json](../data/humaneval/manifest.json).
- License: MIT; a copy is included at [data/humaneval/LICENSE](../data/humaneval/LICENSE).
- Citation: Chen et al. (2021), [Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374).

## Runtime and quantization

- [Ollama](https://github.com/ollama/ollama) (MIT) runs all five versions; see the [Ollama documentation](https://docs.ollama.com/). Versions: 0.40.22 for speed and memory, 0.40.21 for math, and 0.34.3 for coding. The runtime version can affect speed and memory.
- [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT): the GGUF file format ([specification](https://github.com/ggml-org/ggml/blob/master/docs/gguf.md)) and the Q8_0 and K-quantization (Q6_K, Q4_K_M, Q2_K) methods.
- Quantization background and technical citations: [docs/quantization-theory.md](quantization-theory.md).

## Speed implementation sources

- Registry manifest pattern: `https://registry.ollama.ai/v2/library/qwen2.5/manifests/TAG`. The exact per-condition digest and model-layer digest are pinned in configs/models.json. Matching system/template/license layer hashes establish those shared components, but do not independently verify the publisher's weight-conversion process.
- [Ollama API](https://docs.ollama.com/api): the implementation uses `/api/chat`, `/api/show`, `/api/tags`, `/api/ps`, `/api/version`, and `/api/generate` for unloading. Generation rate uses `eval_count / (eval_duration / 1e9)`; end-to-end latency is timed separately.
- [Python monotonic performance counter](https://docs.python.org/3/library/time.html#time.perf_counter): local elapsed request timing.

## Memory implementation sources

- [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html): the whole GPU's `memory.used`, read every 0.1 seconds. On Windows it does not report GPU memory per program, so GPU memory is the whole card's use minus the reading just before loading.
- [psutil](https://psutil.readthedocs.io/) `Process.memory_info().rss`: RAM of Ollama's model process, which on Windows is the process's working set.
- [Ollama API](https://docs.ollama.com/api) `/api/ps`: whether each model is fully on the GPU (`size_vram` at least `size`).
- Ollama's `server.log` (in `%LOCALAPPDATA%\Ollama` on Windows; see [Ollama troubleshooting](https://docs.ollama.com/troubleshooting)): the memory Ollama reserves at each load. The lines for the final run are saved in [ollama_memory_log.txt](../results/memory/full-20261214T162221Z/ollama_memory_log.txt).

The five weight files total 15.21 GB. Measured storage, GPU memory, and RAM are in [experiments/memory/README.md](../experiments/memory/README.md).

## Python packages and tools

| Package or tool | Used for | License |
| --- | --- | --- |
| [ollama](https://github.com/ollama/ollama-python) (Python client) | Coding requests | MIT |
| [requests](https://github.com/psf/requests) | Math requests | Apache-2.0 |
| [pandas](https://github.com/pandas-dev/pandas) | Coding analysis | BSD-3-Clause |
| [NumPy](https://github.com/numpy/numpy) | Speed, memory, and math analysis | BSD-3-Clause |
| [Matplotlib](https://github.com/matplotlib/matplotlib) | Figures in all four experiments | Matplotlib License (based on the PSF license) |
| [psutil](https://github.com/giampaolo/psutil) | Memory RAM readings; speed run metadata | BSD-3-Clause |
| [python-docx](https://github.com/python-openxml/python-docx), [python-pptx](https://github.com/scanny/python-pptx) | Math report and section slides | MIT |
| [Slidev](https://github.com/slidevjs/slidev) | Presentation deck | MIT |

## Project licensing

The repository does not include a license for the team's original code. The licenses above apply only to the model, datasets, and tools they cover. Model weights are not stored in this repository.
