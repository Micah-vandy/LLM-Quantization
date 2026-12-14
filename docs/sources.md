# Sources, licenses, and citations

## Model

- Intended checkpoint: [Qwen/Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct).
- [Model license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE): the model card identifies **qwen-research**, not Apache-2.0. Read the actual terms for the intended use and preserve applicable notices.
- Exact upstream checkpoint revision and conversion-tool version remain unverified. Five Ollama registry tags and published manifest/model-layer hashes were verified on 2026-12-14 and are recorded in configs/models.json. Runtime verification compares installed digests, quantization levels, family, parameter count, template, and system prompt before timing.
- Background: [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115).

## Prompt data

- [MT-Bench questions in FastChat](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl).
- Snapshot revision: `587d5cfa1609a43d192cedb8441cac3c17db105d`.
- Use: all 80 first-turn questions for timing. The original category names and IDs are retained.
- The FastChat repository's Apache-2.0 license is included at licenses/FastChat-LICENSE. The extracted first-turn file keeps only each question's ID, category, and unchanged first-turn text.
- Citation: Zheng et al. (2023), [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).

## Optional accuracy datasets (not yet selected)

- [GSM8K](https://github.com/openai/grade-school-math): math problems and reference answers. Record the selected split, revision, IDs, license, and answer-extraction method before use.
- [HumanEval](https://github.com/openai/human-eval): Python completion tasks and tests. Record revision, formatting, license, and execution isolation before use.

## Runtime and quantization

- [Ollama documentation](https://docs.ollama.com/).
- [llama.cpp](https://github.com/ggml-org/llama.cpp): GGUF and quantization implementation background. Record the actual runtime/build used, since implementation can affect performance.

## Project licensing

The team has not chosen a license for original code. Third-party model and dataset terms are separate from any license the team later selects. Do not upload model weights to this repository.

## Speed implementation sources

- [Ollama Qwen2.5 tags](https://ollama.com/library/qwen2.5/tags): verified `3b-instruct-fp16`, `3b-instruct-q8_0`, `3b-instruct-q6_K`, `3b-instruct-q4_K_M`, and `3b-instruct-q2_K`.
- Registry manifest pattern: `https://registry.ollama.ai/v2/library/qwen2.5/manifests/TAG`. The exact per-condition digest and model-layer digest are pinned in configs/models.json. Matching system/template/license layer hashes establish those shared components, but do not independently verify the publisher's weight-conversion process.
- [Ollama API](https://docs.ollama.com/api): the implementation uses `/api/chat`, `/api/show`, `/api/tags`, `/api/ps`, `/api/version`, and `/api/generate` for unloading. Generation rate uses `eval_count / (eval_duration / 1e9)`; end-to-end latency is timed separately.
- [Python monotonic performance counter](https://docs.python.org/3/library/time.html#time.perf_counter): local elapsed request timing.

The 3B model weight layers total about 15.2 GB. Published file sizes and software-test fixture values are not measured laptop performance or inference memory usage.
