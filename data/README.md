# Data

Speed uses all 80 first-turn MT-Bench prompts, covering eight categories, and memory uses 8 of them, one per category. Run `python scripts/prepare_prompts.py` from the repository root to reproduce these files:

- `mt_bench_questions.jsonl`: unchanged source questions, including both turns.
- `mt_bench_first_turn.jsonl`: extracted question ID, category, and first prompt only.
- `mt_bench_manifest.json`: source revision, URL, counts, retrieval time, and hashes.

Each extracted prompt is sent independently. Do not include answers, reference solutions, or previous conversations in the speed requests. Preserve this snapshot for all conditions and report any later dataset changes.

The data is adapted from LMSYS FastChat. See [sources](../docs/sources.md) and the bundled upstream license in [licenses/FastChat-LICENSE](../licenses/FastChat-LICENSE). The math experiment's 10 MT-Bench conversations and answer key are in [experiments/math/math/data/math_questions.json](../experiments/math/math/data/math_questions.json). HumanEval, used for code correctness, is in [humaneval/](humaneval/) with its manifest and MIT license.
