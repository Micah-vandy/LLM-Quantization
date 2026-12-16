"""Create tables and figures from one benchmark run, never from invented results."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def interval(values, seed=42, samples=2000):
    values = np.asarray(values, dtype=float)
    if not len(values):
        raise ValueError("Cannot summarize an empty sample")
    means = np.random.default_rng(seed).choice(values, (samples, len(values)), replace=True).mean(axis=1)
    return float(values.mean()), float(np.quantile(means, .025)), float(np.quantile(means, .975))


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def validate_and_group(directory, allow_incomplete=False):
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    plan = json.loads((directory / "plan.json").read_text(encoding="utf-8"))
    path = directory / "responses.jsonl"
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()] if path.exists() else []
    expected = {(b["condition"], q, b["repetition"]) for b in plan for q in b["question_ids"]}
    if sum(len(b["question_ids"]) for b in plan) != len(expected):
        raise ValueError("Duplicate requests in saved plan")
    if metadata["expected_requests"] != len(expected):
        raise ValueError("Metadata and saved plan disagree")
    observed = {}
    prompt_categories = {p["question_id"]: p["category"] for p in json.loads((directory / "prompts.json").read_text(encoding="utf-8"))}
    for row in rows:
        key = (row["condition"], row["question_id"], row["repetition"])
        if key not in expected or key in observed:
            raise ValueError(f"Unexpected or duplicate measurement: {key}")
        if row["category"] != prompt_categories.get(row["question_id"]):
            raise ValueError("Response category differs from prompt snapshot")
        observed[key] = row
        if row["status"] == "ok":
            for metric in ("tokens_per_second", "wall_seconds", "output_tokens"):
                value = row.get(metric)
                if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                    raise ValueError(f"Invalid {metric} for {key}")
    complete = (metadata["status"] == "completed" and len(rows) == len(expected)
                and all(r["status"] == "ok" for r in rows))
    if not complete and not allow_incomplete:
        raise ValueError("Run is incomplete or contains failures. Use --allow-incomplete only for an explicitly labeled partial analysis.")
    names = [c["condition"] for c in metadata["models_config"]["conditions"]]
    # Include a prompt only if every planned repetition exists and passed for every condition.
    common = {q for _, q, _ in expected if all(k in observed and observed[k]["status"] == "ok"
              for k in expected if k[1] == q)}
    common = {q for q in common if {c for c, prompt, _ in expected if prompt == q} == set(names)}
    if not common and not (allow_incomplete and metadata["status"] == "partial" and len(rows) == len(expected)):
        raise ValueError("No prompts have all repetitions completed across every condition; no fair comparison can be plotted yet")
    by_prompt = defaultdict(list)
    used = [r for r in rows if r["status"] == "ok" and r["question_id"] in common]
    for row in used:
        by_prompt[(row["condition"], row["question_id"])].append(row)
    prompt_means = []
    for (condition, question), group in sorted(by_prompt.items()):
        mean = {"condition": condition, "question_id": question, "category": group[0]["category"], "repetitions": len(group)}
        for metric in ("tokens_per_second", "wall_seconds", "output_tokens"):
            mean[metric] = sum(r[metric] for r in group) / len(group)
        prompt_means.append(mean)
    return metadata, rows, used, prompt_means, names, complete


def bar_plot(summary, metric, ylabel, title, output, marker):
    x = np.arange(len(summary))
    means = np.array([r[f"{metric}_mean"] for r in summary])
    low = np.array([r[f"{metric}_ci_low"] for r in summary])
    high = np.array([r[f"{metric}_ci_high"] for r in summary])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x, means, color=["#506784", "#247c99", "#358f78", "#b47e34", "#a65867"][:len(x)])
    ax.errorbar(x, means, yerr=np.maximum(0, np.vstack([means-low, high-means])), fmt="none", ecolor="#222222", capsize=5)
    ax.set_xticks(x, [r["condition"] for r in summary])
    ax.set_ylabel(ylabel)
    ax.set_title(marker + title)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    fig.text(.5, .01, "Repetitions averaged per prompt; bars show means with 95% prompt-bootstrap intervals.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(output, dpi=180)
    plt.close(fig)


def completion_report(names, rows, output):
    counts = []
    lines = ["## Completion by model", "",
             "Each scheduled request counts once, including any retry. Completion means the server returned a measurable response. It does not establish answer quality.", "",
             "| Model | Completed / recorded | Completion rate | Failed twice on repeat limit | Other failures |",
             "| --- | --- | --- | --- | --- |"]
    for name in names:
        recorded = [r for r in rows if r["condition"] == name]
        completed = sum(r["status"] == "ok" for r in recorded)
        repeats = sum(r.get("failure_kind") == "token_repeat_limit" for r in recorded)
        other = len(recorded) - completed - repeats
        rate = completed / len(recorded) if recorded else None
        counts.append(dict(condition=name, recorded=len(recorded), completed=completed,
                           completion_fraction=rate, repeat_limit_failures=repeats, other_failures=other))
        percent = f"{rate:.1%}" if rate is not None else "N/A"
        lines.append(f"| {name} | {completed} / {len(recorded)} | {percent} | {repeats} | {other} |")
    write_csv(output / "completion.csv", counts)
    return lines


def analyze(directory, output, allow_incomplete=False):
    metadata, rows, used, prompt_means, names, complete = validate_and_group(directory, allow_incomplete)
    output.mkdir(parents=True, exist_ok=False)
    synthetic = metadata.get("synthetic", False)
    marker = "SYNTHETIC TEST DATA — " if synthetic else ("PARTIAL RUN — " if not complete else "")
    completion = completion_report(names, rows, output)
    if not prompt_means:
        report = [f"# {marker}Completion results", "",
                  "No prompt completed every repetition across all models. No paired speed comparison is possible.",
                  "", *completion]
        (output / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
        return []
    summary, categories = [], []
    for name in names:
        group = [r for r in prompt_means if r["condition"] == name]
        raw = [r for r in used if r["condition"] == name]
        result = {"condition": name, "prompts": len(group), "successful_requests_used": len(raw),
                  "successful_retries_used": sum(r.get("attempt", 1) > 1 for r in raw),
                  "failed_requests_recorded": sum(r["condition"] == name and r["status"] != "ok" for r in rows),
                  "token_cap_fraction": sum(bool(r.get("hit_token_limit")) for r in raw) / len(raw),
                  "gpu_resident_fraction": sum(r.get("gpu_resident") is True for r in raw) / len(raw)}
        for metric in ("tokens_per_second", "wall_seconds", "output_tokens"):
            avg, low, high = interval([r[metric] for r in group])
            result.update({f"{metric}_mean": avg, f"{metric}_ci_low": low, f"{metric}_ci_high": high})
        summary.append(result)
        for category in sorted({r["category"] for r in group}):
            values = [r["tokens_per_second"] for r in group if r["category"] == category]
            avg, low, high = interval(values)
            categories.append({"condition": name, "category": category, "prompts": len(values),
                               "tokens_per_second_mean": avg, "ci_low": low, "ci_high": high})
    paired = []
    baseline = {r["question_id"]: r for r in prompt_means if r["condition"] == "FP16"}
    if baseline:
        for name in names:
            ratios = [r["tokens_per_second"] / baseline[r["question_id"]]["tokens_per_second"] for r in prompt_means if r["condition"] == name]
            avg, low, high = interval(ratios)
            paired.append({"condition": name, "paired_prompts": len(ratios), "mean_prompt_speed_ratio_vs_fp16": avg,
                           "ci_low": low, "ci_high": high})
    write_csv(output / "per_prompt.csv", prompt_means)
    write_csv(output / "summary.csv", summary)
    write_csv(output / "by_category.csv", categories)
    write_csv(output / "paired_speedup.csv", paired)
    for metric, label, title, filename in [
        ("tokens_per_second", "Generated tokens per second", "Generation throughput", "throughput.png"),
        ("wall_seconds", "Seconds per complete HTTP request", "End-to-end latency", "latency.png"),
        ("output_tokens", "Generated tokens per response", "Response lengths", "output_lengths.png")]:
        bar_plot(summary, metric, label, title, output / filename, marker)
    category_names = sorted({r["category"] for r in categories})
    matrix = np.array([[next(r["tokens_per_second_mean"] for r in categories if r["condition"] == name and r["category"] == cat)
                        for cat in category_names] for name in names])
    fig, ax = plt.subplots(figsize=(10, 4.5))
    display = ax.imshow(matrix, aspect="auto", cmap="YlGnBu")
    ax.set_xticks(range(len(category_names)), category_names, rotation=25, ha="right")
    ax.set_yticks(range(len(names)), names)
    ax.set_title(marker + "Mean generation throughput by category")
    fig.colorbar(display, ax=ax, label="Generated tokens/second")
    fig.tight_layout()
    fig.savefig(output / "by_category.png", dpi=180)
    plt.close(fig)
    report = [f"# {marker}Speed experiment results", "",
        f"Run status: **{metadata['status']}**. Analyzed {len(used)} successful requests across {summary[0]['prompts']} common prompts per condition.",
        f"Recorded {len(rows)} of {metadata['expected_requests']} planned requests; recorded failures: {sum(r['status'] != 'ok' for r in rows)}.", "",
        "| Condition | Tokens/s (mean; 95% interval) | Latency (s) | Output tokens | Token-cap rate |",
        "| --- | --- | --- | --- | --- |"]
    for r in summary:
        report.append(f"| {r['condition']} | {r['tokens_per_second_mean']:.2f} [{r['tokens_per_second_ci_low']:.2f}, {r['tokens_per_second_ci_high']:.2f}] | {r['wall_seconds_mean']:.2f} | {r['output_tokens_mean']:.1f} | {r['token_cap_fraction']:.1%} |")
    report += ["", *completion]
    if metadata.get("server_errors"):
        report += ["", "## Ollama failures and retries", "",
            f"Ollama returned {metadata['server_errors']} HTTP 5xx errors during measured requests. "
            f"{metadata['recovered_requests']} planned requests succeeded on retry. "
            f"The comparison includes {sum(r.get('attempt', 1) > 1 for r in used)} successful retries. "
            "Only successful attempts contribute timing. Failed attempts, model reloads and warm-ups are excluded, "
            "so latency estimates omit recovery costs. See [failed attempts](../server_errors.jsonl)."]
    if not complete:
        excluded = sorted({q["question_id"] for q in json.loads((directory / "prompts.json").read_text(encoding="utf-8"))}
                          - {r["question_id"] for r in used})
        report += ["", "The paired comparison excluded these question IDs across all models and repetitions "
                   + ", ".join(map(str, excluded)) + "."]
    report += ["", "## Interpretation", "",
        "Repetitions are averaged within each prompt first. Intervals resample those prompt means, not individual repetitions. They describe variation across this workload; these fixed benchmark prompts are not a random sample of all user requests.",
        "A shorter answer can lower end-to-end latency without increasing generation throughput. Read response lengths and cap rates alongside latency. These measurements do not establish correctness or which condition has the best overall accuracy–efficiency trade-off.",
        "The paired_speedup.csv table averages per-prompt throughput ratios against FP16; it is not a ratio of pooled totals.", "",
        "## Figures", "", "![Throughput](throughput.png)", "![Latency](latency.png)",
        "![Output lengths](output_lengths.png)", "![Category throughput](by_category.png)", "",
        "## Limitations and next steps", "",
        "Check metadata.json and placement.jsonl for actual hardware, model identities, context, and CPU/GPU offloading. Read examples of truncated or unusually short responses. Explain anomalies, compare these measurements with the math and coding accuracy results, and relate them to the memory and storage measurements."]
    if not complete:
        report += ["", "**Partial speed comparison.** The timing analysis includes only prompts that completed every repetition on every model. Excluding prompts that caused failures may favor easier cases. Report the size of this subset alongside completion rates."]
    if any(r["gpu_resident_fraction"] < 1 for r in summary):
        report += ["", "**Placement differs from a GPU-only run:** some measured requests used CPU/partial offload. Timing then reflects placement as well as quantization."]
    if synthetic:
        report += ["", "**Software test fixture only. These values are synthetic, not measured model performance.**"]
    (output / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Directory created by benchmark.py")
    parser.add_argument("--output", type=Path, help="New analysis directory (default: RUN/analysis)")
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args()
    try:
        output = args.output or args.run / "analysis"
        summary = analyze(args.run, output, args.allow_incomplete)
        print(f"Wrote tables, four figures, and report: {output}" if summary else
              f"No common prompts. Wrote completion report only: {output}")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
