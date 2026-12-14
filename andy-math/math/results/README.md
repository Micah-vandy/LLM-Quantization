# Results — final run `math-20261212`

The full narrative is [`../RESULTS.md`](../RESULTS.md).

## Run

- **100 responses**: 20 turns per model (5 models × 10 conversations × 2 turns).
- **80 completed normally**: FP16, Q8, Q6 and Q4 are all 20/20 `status: ok`.
- **20 Q2 turns aborted** by Ollama's hardcoded token-repeat guard. They are
  stored with `status: "aborted"`, an empty answer and `done_reason:
  "repeat_limit"`; grading scores them as incorrect because there is no valid
  final answer.
- No infrastructure failures occurred; `failures.jsonl` is empty.
- `environment.json` is keyed by run id and lists all five model digests,
  sizes, details and templates plus the host/Ollama metadata. It also records
  `/api/ps` runtime snapshots; every model reported `size_vram == size`,
  100% GPU and a 8192-token context.
- No non-Q2 response hit the 4096-token output limit or the 8192-token context
  limit. The largest completion was 1,182 tokens (Q8); the largest prompt was
  496 tokens (Q4).

## Grading

Binary per-turn correctness against the frozen key in
`data/math_questions.json` (`answer_key_version: "1"`). The blinded sheet is
`grading_sheet.json`; `grading_map.json` maps blind ids back to model metadata;
`join` produced `scores.csv` (100 rows).

**The 100 scores are provisional.** Every row is marked `PROVISIONAL` in the
sheet and score notes. `grading_review.csv` is the row-by-row review table for
the author. The scores have not been human-verified.

| Model | Correct / 20 | Turn 1 | Turn 2 |
|---|---:|---:|---:|
| FP16 | 18 | 10/10 | 8/10 |
| Q8 | 14 | 9/10 | 5/10 |
| Q6 | 14 | 10/10 | 4/10 |
| Q4 | 14 | 8/10 | 6/10 |
| Q2 | 0 | 0/10 | 0/10 |

Notes:

- All 20 Q2 aborts score 0 (`incomplete answer`). Q2 produced no valid
  mathematical answer in any turn.
- **115 turn 2** is ambiguous: the key follows the upstream reference ($100,
  all 50 boardings). Q6 and Q4 answered $50 and are marked `ambiguous answer`;
  FP16 and Q8 answered $76 (only the 38 terminal boarders) and are marked
  `context carryover`. If $50 were accepted, Q6 and Q4 would rise to 15/20,
  breaking the three-way tie and moving above Q8; FP16 would remain first.
- **111 turn 2** is the key output-budget result: FP16 completed it in 1,163
  tokens and answered `5π`; Q8, Q6 and Q4 completed it but answered `5π/2`;
  Q2 aborted. The old truncation is gone, but the geometry error remains for
  the quantized variants.
- Common failures beyond Q2: 117.2 counted 4–5 integers instead of 9 for every
  working model; 114.2 was wrong for Q8/Q6/Q4; 113.2 was wrong for Q8/Q6;
  115.1 was wrong for Q4; 120.1 was wrong for Q4.

## Analysis

- `summary.csv`: 20 attempted per model, 0 missing; overall/turn-1/turn-2/
  both-turn accuracy and FP16 deltas (FP16 90%, Q8/Q6/Q4 70%, Q2 0%).
- `paired_fp16.csv`: Q8/Q6/Q4 each keep 14 of FP16's 18 correct turns, lose 4
  only to FP16 and gain 0; Q2 has 18 only-FP16 and 2 both-wrong turns.
- `error_categories.csv`: incorrect-turn counts by category. Q2 is 20
  `incomplete answer`; the other models mostly algebra/logic and arithmetic,
  with the 115-turn-2 ambiguity for Q4/Q6.
- `run_stats.csv`: completion outcomes, output/context-limit counts and token
  statistics.
- `question_level.csv`: correctness counts by question and turn.
- `turn2_conditional.csv`: turn-2 outcomes conditional on turn 1.
- `validation.json`: the saved-run validator result; this run passes with no
  errors or warnings.
- Figures in `../figures/`: overall accuracy, turn comparison, per-turn
  heatmap, paired FP16 outcomes and accuracy versus nominal model size.

## Reproduction

```bash
cd math
uv run python grade.py join
uv run python analyze.py --run-id math-20261212
uv run python validate_run.py --run-id math-20261212
```

The analysis reads saved scores, raw responses and environment metadata; it
does not re-run a model.
