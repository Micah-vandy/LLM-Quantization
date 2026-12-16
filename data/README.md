# Data

Speed uses all 80 first-turn MT-Bench prompts, covering eight categories, and memory uses 8 of them, one per category. Run `python scripts/prepare_prompts.py` from the repository root to reproduce these files:

- `mt_bench_questions.jsonl`: unchanged source questions, including both turns.
- `mt_bench_first_turn.jsonl`: extracted question ID, category, and first prompt only.
- `mt_bench_manifest.json`: source revision, URL, counts, retrieval time, and hashes.
- [FastChat-LICENSE](FastChat-LICENSE): FastChat's Apache-2.0 license, which covers every MT-Bench file in this folder.

Each extracted prompt is sent on its own, without answers, reference solutions, or earlier conversation turns, and all five versions use the same snapshot.

The math experiment uses [math_questions.json](math_questions.json): the 10 MT-Bench math conversations (IDs 111–120) from FastChat commit `b494d0c6b4e7935f1764f8439e75da3e66beccc7`, with an answer key solved independently for this project. HumanEval, used for code correctness, is in [humaneval/](humaneval/) with its manifest and MIT license. Run `python experiments/coding/prepare_humaneval.py` to download it again.

The MT-Bench data is adapted from LMSYS FastChat, as described in [sources](../docs/sources.md).
