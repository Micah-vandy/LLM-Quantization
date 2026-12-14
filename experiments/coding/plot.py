"""Plot coding results and compute paired comparisons against FP16.

Usage: python experiments/coding/plot.py results/coding/<run_id>

Writes to figures/coding/:
  pass_at_1.png        pass@1 per condition with 95% Wilson CIs
  failure_modes.png    stacked outcome counts per condition
  pass_vs_size.png     pass@1 vs model file size (if sizes are available from Ollama)
  paired_vs_fp16.csv   problems gained/lost vs FP16 and exact McNemar p-values
"""

import argparse
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ORDER = ["FP16", "Q8", "Q6", "Q4", "Q2"]
OUTCOMES = ["pass", "wrong_answer", "runtime_error", "syntax_error", "timeout", "generation_error"]
COLORS = ["#2a9d8f", "#e9c46a", "#f4a261", "#e76f51", "#8d5a97", "#999999"]


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)


def model_sizes_gb(run_dir):
    try:
        import ollama
        tags = json.loads((run_dir / "run_metadata.json").read_text())["config"]["models"]
        listed = {m["model"]: m["size"] for m in ollama.list()["models"]}
        return {c: listed[t] / 1e9 for c, t in tags.items() if t in listed}
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    args = ap.parse_args()
    out = ROOT / "figures" / "coding"
    out.mkdir(parents=True, exist_ok=True)

    summ = pd.read_csv(args.run_dir / "summary.csv")
    summ["condition"] = pd.Categorical(summ["condition"], [c for c in ORDER if c in set(summ["condition"])], ordered=True)
    summ = summ.sort_values("condition")

    # 1. pass@1 with CIs
    fig, ax = plt.subplots(figsize=(6, 4))
    err = [summ["pass_at_1"] - summ["ci_low"], summ["ci_high"] - summ["pass_at_1"]]
    ax.bar(summ["condition"].astype(str), summ["pass_at_1"], yerr=err, capsize=5, color="#264653")
    for x, (v, hi) in enumerate(zip(summ["pass_at_1"], summ["ci_high"])):
        ax.text(x, hi + 0.02, f"{v:.1%}", ha="center")
    ax.set_ylim(0, 1)
    ax.set_ylabel("HumanEval pass@1")
    ax.set_title("Code correctness by quantization level (Qwen2.5-3B-Instruct)")
    fig.tight_layout()
    fig.savefig(out / "pass_at_1.png", dpi=200)

    # 2. failure modes
    fig, ax = plt.subplots(figsize=(7, 4))
    bottom = pd.Series(0, index=summ.index)
    for o, col in zip(OUTCOMES, COLORS):
        if o in summ:
            ax.bar(summ["condition"].astype(str), summ[o], bottom=bottom, label=o.replace("_", " "), color=col)
            bottom += summ[o]
    ax.set_ylabel("Problems")
    ax.set_title("Outcome breakdown per condition")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "failure_modes.png", dpi=200)

    # 3. pass@1 vs size
    sizes = model_sizes_gb(args.run_dir)
    if sizes:
        fig, ax = plt.subplots(figsize=(6, 4))
        for _, r in summ.iterrows():
            c = str(r["condition"])
            if c in sizes:
                ax.scatter(sizes[c], r["pass_at_1"], s=60, color="#264653")
                ax.annotate(c, (sizes[c], r["pass_at_1"]), textcoords="offset points", xytext=(6, 4))
        ax.set_xlabel("Model file size (GB)")
        ax.set_ylabel("HumanEval pass@1")
        ax.set_title("Accuracy vs. storage")
        fig.tight_layout()
        fig.savefig(out / "pass_vs_size.png", dpi=200)

    # 4. paired comparison vs FP16
    scored = {p.stem.removeprefix("scored_"): pd.read_json(p, lines=True).set_index("task_id")["result"].eq("pass")
              for p in args.run_dir.glob("scored_*.jsonl")}
    if "FP16" in scored:
        base = scored["FP16"]
        rows = []
        for c in [c for c in ORDER if c in scored and c != "FP16"]:
            joined = pd.concat([base, scored[c]], axis=1, join="inner", keys=["fp16", "q"])
            lost = int((joined.fp16 & ~joined.q).sum())
            gained = int((~joined.fp16 & joined.q).sum())
            rows.append({"condition": c, "n_paired": len(joined), "lost_vs_fp16": lost,
                         "gained_vs_fp16": gained, "mcnemar_p": round(mcnemar_exact(lost, gained), 4),
                         "lost_task_ids": " ".join(joined.index[joined.fp16 & ~joined.q])})
        pd.DataFrame(rows).to_csv(out / "paired_vs_fp16.csv", index=False)
        print(pd.DataFrame(rows).drop(columns="lost_task_ids").to_string(index=False))

    print(f"Figures written to {out}")


if __name__ == "__main__":
    main()
