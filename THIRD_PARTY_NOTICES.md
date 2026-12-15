# Third-party notices

This project includes MT-Bench questions from LMSYS FastChat at revision `587d5cfa1609a43d192cedb8441cac3c17db105d`.

Source: https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/data/mt_bench/question.jsonl

The upstream repository license is reproduced in licenses/FastChat-LICENSE. The original JSONL is preserved unchanged. The derived mt_bench_first_turn.jsonl removes follow-up turns and retains each question's ID, category, and unchanged first-turn text under a prompt field. This extraction was prepared for the project's timing workload; it does not constitute an official MT-Bench score.

Please cite Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023), https://arxiv.org/abs/2306.05685.

No Qwen model weights are included. Their licensing is documented separately in docs/sources.md.
