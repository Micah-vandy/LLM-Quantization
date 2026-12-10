# Shared experiment protocol

## Freeze before final runs

- Verify all five artifacts derive from the same Qwen2.5-3B-Instruct checkpoint. Record exact variants, source revisions, conversion/quantization tool versions if applicable, hashes, tokenizer, and chat template.
- Freeze prompts, references/tests, selection rules, and scoring before looking at final results.
- Verify every prompt fits the configured context along with the output budget. Keep system instructions and templates consistent across conditions.
- Pilot the proposed settings in configs/benchmark.json. All-five GPU residency must be checked on the actual benchmark computer using Ollama's reported placement (for example, `ollama ps`) and GPU monitoring.

## Control comparisons

Use the same machine for all five conditions within each timing/resource comparison. Different teammates may own different machines, but speed or memory measurements across machines must be separated and labeled. Run one request at a time. Warm up before measuring; distinguish cold model loading from warm inference.

Keep CPU threads, context, output cap, cache configuration, sampling, and offloading settings consistent and record actual values. If FP16 requires CPU offloading, report that explicitly: the practical comparison then includes placement effects. Keep the computer powered consistently and avoid unrelated workloads. Counterbalance model order across repetition blocks to reduce temperature/order effects.

Ollama may reuse prompt prefixes. Starting a fresh conversation alone does not guarantee a cold prompt cache. Choose and document a consistent cache treatment and inspect prompt-evaluation counts/times. Do not label prompt processing as cold unless verified. Generation throughput is measured separately from prompt processing.

## Analyze fairly

Preserve failures and truncated responses. A response ending sooner can reduce latency without increasing generation speed. Report actual output lengths and use paired prompt comparisons where possible. Summarize repeated runs per prompt before treating prompts as statistical units; avoid claiming 240 independent tasks from 80 prompts repeated three times.

Accuracy tasks may require different output limits from timing tasks. Hold those limits constant within each comparison and document differences. A low output cap can change measured correctness. No single timing result establishes answer quality.
