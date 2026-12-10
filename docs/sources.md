# Sources, licenses, and citations

## Model

- Intended checkpoint: [Qwen/Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct).
- [Model license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE): the model card identifies **qwen-research**, not Apache-2.0. Read the actual terms for the intended use and preserve applicable notices.
- Exact checkpoint revision and GGUF/Ollama artifacts: pending verification; enter them in configs/models.json.
- Background: [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115).

## Prompt data

- [MT-Bench questions in FastChat](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl).
- Snapshot revision: `587d5cfa1609a43d192cedb8441cac3c17db105d`.
- Use: all 80 first-turn questions for timing. The original category names and IDs are retained.
- The FastChat repository's Apache-2.0 license is included at licenses/FastChat-LICENSE. See THIRD_PARTY_NOTICES.md for attribution and the extraction modification.
- Citation: Zheng et al. (2023), [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).

## Optional accuracy datasets (not yet selected)

- [GSM8K](https://github.com/openai/grade-school-math): math problems and reference answers. Record the selected split, revision, IDs, license, and answer-extraction method before use.
- [HumanEval](https://github.com/openai/human-eval): Python completion tasks and tests. Record revision, formatting, license, and execution isolation before use.

## Runtime and quantization

- [Ollama documentation](https://docs.ollama.com/).
- [llama.cpp](https://github.com/ggml-org/llama.cpp): GGUF and quantization implementation background. Record the actual runtime/build used, since implementation can affect performance.

## Project licensing

The team has not chosen a license for original code. Third-party model and dataset terms are separate from any license the team later selects. Do not upload model weights to this repository.
