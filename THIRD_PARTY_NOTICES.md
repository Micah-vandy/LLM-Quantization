# Third-party notices

## MT-Bench questions (LMSYS FastChat)

This project includes MT-Bench questions from [LMSYS FastChat](https://github.com/lm-sys/FastChat), which is licensed under Apache-2.0. The license is reproduced in [data/FastChat-LICENSE](data/FastChat-LICENSE).

- `data/mt_bench_questions.jsonl` is the unchanged question file at revision `587d5cfa1609a43d192cedb8441cac3c17db105d` ([source](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/data/mt_bench/question.jsonl)).
- `data/mt_bench_first_turn.jsonl` is derived from it for the speed and memory experiments. It removes the follow-up turns and keeps each question's ID, category, and unchanged first-turn text under a prompt field.
- `data/math_questions.json` contains the unchanged text of the 10 math conversations (IDs 111–120) from revision `b494d0c6b4e7935f1764f8439e75da3e66beccc7`, which has the same question file. Its answer key was written for this project and is not part of FastChat.

None of these files produce an official MT-Bench score. The citation for MT-Bench is Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023), https://arxiv.org/abs/2306.05685.

## HumanEval (OpenAI)

`data/humaneval/HumanEval.jsonl` contains the 164 HumanEval problems from [openai/human-eval](https://github.com/openai/human-eval) at revision `b9453e8f1865df0a0057a1383767caa400acfbcf`, decompressed and otherwise unchanged. It is licensed under MIT, and the license is reproduced in [data/humaneval/LICENSE](data/humaneval/LICENSE). The citation for HumanEval is Chen et al., *Evaluating Large Language Models Trained on Code* (2021), https://arxiv.org/abs/2107.03374.

## Model weights

No Qwen model weights are included. Their licensing is documented in [docs/sources.md](docs/sources.md).
