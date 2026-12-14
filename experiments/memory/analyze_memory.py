"""Tables, figures and a report from one measure_memory.py run."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

GB = 1e9  # Decimal gigabytes, as in `ollama list`.
COLORS = {"FP16": "#506784", "Q8": "#247c99", "Q6": "#358f78", "Q4": "#b47e34", "Q2": "#a65867"}  # Speed's palette.
METRICS = [("gpu_idle_bytes", "gpu_idle_gb"), ("gpu_peak_bytes", "gpu_peak_gb"),
           ("runner_rss_idle_bytes", "ram_idle_gb"), ("runner_rss_peak_bytes", "ram_peak_gb")]
MAX_GAP_SECONDS = 5  # Readings come every 0.1 s; a longer pause means the computer slept or stalled.


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    if rows:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def interrupted_blocks(samples):
    """Blocks whose readings paused for more than MAX_GAP_SECONDS while the model was loaded."""
    times = defaultdict(list)
    for row in samples:
        if row["phase"] in ("load", "idle", "inference"):
            times[int(row["block"])].append(float(row["seconds"]))
    return {block for block, t in times.items() if any(b - a > MAX_GAP_SECONDS for a, b in zip(sorted(t), sorted(t)[1:]))}


def summarize(blocks, names, prompts_per_block):
    """Mean, lowest and highest round for each (version, context). Interrupted blocks are left out entirely.
    GPU numbers also leave out blocks in which other programs' GPU use changed; RAM is measured per process,
    so it keeps those."""
    groups = defaultdict(list)
    for block in blocks:
        groups[(block["condition"], block["context"])].append(block)
    summary = []
    for name in names:
        for context in sorted(c for n, c in groups if n == name):
            group = groups[(name, context)]
            row = {"condition": name, "context": context, "rounds": len(group),
                   "full_gpu_rounds": sum(bool(b["full_gpu"]) for b in group),
                   "requests": len(group) * prompts_per_block,
                   "stopped_for_repetition": sum(b["aborted_requests"] for b in group),
                   "gpu_set_aside_rounds": sum(b.get("gpu_steady") is False and not b["interrupted"] for b in group),
                   "interrupted_rounds": sum(b["interrupted"] for b in group)}
            for source, target in METRICS:
                kept = [b for b in group if not b["interrupted"]
                        and not (source.startswith("gpu") and b.get("gpu_steady") is False)]
                values = [b[source] / GB for b in kept if b.get(source) is not None]
                row[f"{target}_mean"] = float(np.mean(values)) if values else None
                row[f"{target}_min"] = min(values, default=None)
                row[f"{target}_max"] = max(values, default=None)
            summary.append(row)
    return summary


def storage_figure(storage, path, marker):
    names = [r["condition"] for r in storage]
    sizes = [float(r["weight_file_bytes"]) / GB for r in storage]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    bars = ax.bar(names, sizes, color=[COLORS.get(n, "#777777") for n in names])
    for bar, size, row in zip(bars, sizes, storage):
        ax.annotate(f"{size:.2f} GB\n{float(row['bits_per_weight']):.2f} bits/weight",
                    (bar.get_x() + bar.get_width() / 2, size), xytext=(0, 4), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Weight file size on disk (GB)")
    ax.set_title(marker + "Storage per version")
    ax.set_ylim(0, max(sizes) * 1.22)
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def team_context_figure(summary, names, context, path, marker):
    rows = {r["condition"]: r for r in summary if r["context"] == context}
    names = [n for n in names if n in rows]
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, label, keys in [(axes[0], "GPU memory added by the model (GB)", ("gpu_idle_gb", "gpu_peak_gb")),
                            (axes[1], "RAM used by Ollama's model process (GB)", ("ram_idle_gb", "ram_peak_gb"))]:
        for offset, key, alpha in [(-.19, keys[0], .45), (.19, keys[1], 1)]:
            means = np.array([rows[n][f"{key}_mean"] or 0 for n in names])
            low = np.array([rows[n][f"{key}_min"] or 0 for n in names])
            high = np.array([rows[n][f"{key}_max"] or 0 for n in names])
            ax.bar(x + offset, means, .38, color=[COLORS.get(n, "#777777") for n in names], alpha=alpha)
            ax.errorbar(x + offset, means, yerr=np.maximum(0, np.vstack([means - low, high - means])),
                        fmt="none", ecolor="#222222", capsize=4)
        ax.set_xticks(x, names)
        ax.set_ylabel(label)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.2)  # Room for the legend above the bars.
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
        ax.legend(handles=[Patch(color="#777777", alpha=.45, label="loaded, idle"),
                           Patch(color="#777777", label="peak (loading to answering)")],
                  loc="upper right", frameon=False, fontsize=8)
    fig.suptitle(marker + f"Runtime memory at the team's context ({context} tokens)")
    fig.text(.5, .01, "Bars: mean over rounds; whiskers: lowest and highest round.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def context_figure(summary, names, path, marker):
    contexts = sorted({r["context"] for r in summary})
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for name in names:
        rows = sorted((r for r in summary if r["condition"] == name and r["gpu_peak_gb_mean"] is not None),
                      key=lambda r: r["context"])
        if rows:
            xs = [r["context"] for r in rows]
            ax.plot(xs, [r["gpu_peak_gb_mean"] for r in rows], marker="o", color=COLORS.get(name), label=name)
            ax.fill_between(xs, [r["gpu_peak_gb_min"] for r in rows], [r["gpu_peak_gb_max"] for r in rows],
                            color=COLORS.get(name), alpha=.15, linewidth=0)
    ax.set_xscale("log", base=2)
    ax.set_xticks(contexts, [f"{c:,}" for c in contexts])
    ax.set_xlabel("Context length (tokens)")
    ax.set_ylabel("Peak GPU memory added by the model (GB)")
    ax.set_ylim(bottom=0)
    ax.set_title(marker + "GPU memory by context length")
    ax.grid(alpha=.2)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def fmt(value):
    return "n/a" if value is None else f"{value:.2f}"


def analyze(directory, output):
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    storage = read_csv(directory / "storage.csv")
    path = directory / "blocks.jsonl"
    blocks = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()] if path.exists() else []
    samples = directory / "samples.csv"
    interrupted = interrupted_blocks(read_csv(samples)) if samples.exists() else set()
    for block in blocks:
        block["interrupted"] = block["block"] in interrupted
    complete = metadata["status"] == "completed"
    marker = "SYNTHETIC TEST DATA - " if metadata.get("synthetic") else ("" if complete else "PARTIAL RUN - ")
    if output.exists():
        raise ValueError(f"{output} already exists; choose a new folder with --output")
    output.mkdir(parents=True)
    names = [r["condition"] for r in storage]
    team = metadata["speed_settings_used"]["options"]["num_ctx"]
    summary = summarize(blocks, names, len(metadata["prompt_ids"]))
    write_csv(output / "summary.csv", summary)
    storage_figure(storage, output / "storage.png", marker)
    figures = ["storage.png"]
    if summary:
        team_context_figure(summary, names, team, output / "memory_team_context.png", marker)
        figures.append("memory_team_context.png")
        if len({r["context"] for r in summary}) > 1:
            context_figure(summary, names, output / "context_scaling.png", marker)
            figures.append("context_scaling.png")

    fp16 = float(next(r for r in storage if r["condition"] == "FP16")["weight_file_bytes"])
    lines = [f"# {marker}Memory and storage results", "",
             f"Run status: **{metadata['status']}**. Ollama {metadata.get('ollama_version', 'unknown')}; GPU: "
             f"{metadata['hardware'].get('nvidia_gpu_name_vram_mib_driver_power_w') or 'not measured'}. "
             f"Notes: {metadata.get('notes') or 'none'}. Other programs on the GPU at the start: "
             f"{', '.join(metadata.get('other_gpu_programs_at_start') or []) or 'none listed'}.",
             "", "## Storage", "", "| Version | Weight file (GB) | Share of FP16 | Bits per weight |", "| --- | --- | --- | --- |"]
    for r in storage:
        size = float(r["weight_file_bytes"])
        lines.append(f"| {r['condition']} | {size / GB:.3f} | {size / fp16:.0%} | {float(r['bits_per_weight']):.2f} |")
    lines += ["", f"All weight files together: {sum(float(r['weight_file_bytes']) for r in storage) / GB:.2f} GB."]
    if summary:
        lines += ["", f"## Runtime memory at the team's context ({team} tokens)", "",
                  "| Version | GPU idle (GB) | GPU peak (GB, range) | RAM idle (GB) | RAM peak (GB) | Fully on GPU |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for r in (r for r in summary if r["context"] == team):
            lines.append(f"| {r['condition']} | {fmt(r['gpu_idle_gb_mean'])} | {fmt(r['gpu_peak_gb_mean'])} "
                         f"({fmt(r['gpu_peak_gb_min'])}-{fmt(r['gpu_peak_gb_max'])}) | {fmt(r['ram_idle_gb_mean'])} | "
                         f"{fmt(r['ram_peak_gb_mean'])} | {r['full_gpu_rounds']}/{r['rounds']} |")
        contexts = sorted({r["context"] for r in summary})
        if len(contexts) > 1:
            cell = {(r["condition"], r["context"]): r["gpu_peak_gb_mean"] for r in summary}
            lines += ["", "## Peak GPU memory by context length (GB)", "",
                      "| Version | " + " | ".join(f"{c:,}" for c in contexts) + " |", "| --- |" + " --- |" * len(contexts)]
            lines += [f"| {n} | " + " | ".join(fmt(cell.get((n, c))) for c in contexts) + " |" for n in names]
    lines += ["", "## Figures", ""] + [f"![{f[:-4]}]({f})" for f in figures]
    lines += ["", "GPU memory is the whole card's use while loaded minus its use just before loading. RAM is the "
                  "working set of Ollama's model process. Both are sampled every "
                  f"{metadata['memory_config']['sample_interval_seconds']} s. Idle is the average while loaded and idle; "
                  "peak is the highest reading from loading through answering. Values are the mean over rounds."]
    stopped = defaultdict(lambda: [0, 0])
    for r in summary:
        stopped[r["condition"]][0] += r["stopped_for_repetition"]
        stopped[r["condition"]][1] += r["requests"]
    if any(count for count, _ in stopped.values()):
        lines += ["", "**Answers stopped by Ollama for endless repetition:** " +
                  ", ".join(f"{n} {count}/{total}" for n, (count, total) in stopped.items() if count) +
                  ". The model was loaded and generating, so memory still counts; the answers are unusable."]
    paused = sorted((b for b in blocks if b["interrupted"]), key=lambda b: b["block"])
    if paused:
        lines += ["", f"**Blocks set aside entirely** because the readings paused for more than {MAX_GAP_SECONDS} s "
                      "(the computer slept or stalled), which disturbs both GPU and RAM numbers: " +
                  ", ".join(f"{b['condition']} at {b['context']} round {b['round']} (block {b['block']})" for b in paused) +
                  ". Rerun these blocks or report them as missing."]
    unsteady = [b for b in blocks if b.get("gpu_steady") is False and not b["interrupted"]]
    if unsteady:
        lines += ["", f"**GPU numbers set aside** because other programs' GPU use changed by more than "
                      f"{metadata['memory_config']['background_tolerance_mib']} MiB during the block: " +
                  ", ".join(f"{b['condition']} at {b['context']} round {b['round']} (block {b['block']})"
                            for b in sorted(unsteady, key=lambda b: b["block"])) +
                  ". Their RAM numbers are kept. Rerun these blocks or report the GPU values as missing."]
    if summary and any(r["full_gpu_rounds"] < r["rounds"] for r in summary):
        lines += ["", "**Some blocks were not fully on the GPU.** Those measurements include CPU offloading."]
    if not complete:
        lines += ["", f"**Incomplete run ({metadata['status']}).** Do not present these numbers as final results."]
    if metadata.get("synthetic"):
        lines += ["", "**Software test fixture only. These values are synthetic, not measurements.**"]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Folder created by measure_memory.py")
    parser.add_argument("--output", type=Path, help="New analysis folder (default: RUN/analysis)")
    args = parser.parse_args()
    try:
        output = args.output or args.run / "analysis"
        analyze(args.run, output)
        print(f"Wrote tables, figures and report: {output}")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
