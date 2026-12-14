"""Generate HumanEval solutions from each quantized model via Ollama.

Usage:
  python experiments/coding/generate.py                      # all models in config
  python experiments/coding/generate.py --models Q4 Q2       # subset
  python experiments/coding/generate.py --limit 5            # quick pilot

Writes results/coding/<run_id>/generations_<condition>.jsonl (one row per problem)
and run_metadata.json. Resumes: problems already in a file are skipped.
"""

import argparse
import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import ollama

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return None


def ollama_version():
    try:
        return subprocess.check_output(["ollama", "--version"], text=True).strip()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=HERE / "config.json", type=Path)
    ap.add_argument("--models", nargs="*", help="condition names, e.g. FP16 Q4")
    ap.add_argument("--limit", type=int, help="only the first N problems (pilot)")
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text())
    problems = load_jsonl(ROOT / cfg["dataset"])[: args.limit]
    conditions = args.models or list(cfg["models"])
    out_dir = ROOT / "results" / "coding" / args.run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    meta_path = out_dir / "run_metadata.json"
    if not meta_path.exists():
        meta = {
            "run_id": args.run_id,
            "started_utc": datetime.now(timezone.utc).isoformat(),
            "git_commit": git_commit(),
            "ollama_version": ollama_version(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "python": platform.python_version(),
            "config": cfg,
            "n_problems": len(problems),
            "model_digests": {},
        }
        meta_path.write_text(json.dumps(meta, indent=2))
    meta = json.loads(meta_path.read_text())

    for cond in conditions:
        tag = cfg["models"][cond]
        try:
            info = ollama.show(tag)
            meta["model_digests"][cond] = {"tag": tag, "details": dict(info.get("details", {}) or {})}
        except Exception as e:
            print(f"[{cond}] model '{tag}' not available ({e}); run `ollama pull {tag}`. Skipping.")
            continue
        meta_path.write_text(json.dumps(meta, indent=2, default=str))

        out_path = out_dir / f"generations_{cond}.jsonl"
        done = {r["task_id"] for r in load_jsonl(out_path)} if out_path.exists() else set()

        # Warm-up so model load time is not charged to problem 0.
        ollama.chat(model=tag, messages=[{"role": "user", "content": "Hi"}], options={**cfg["options"], "num_predict": 1})

        with open(out_path, "a", encoding="utf-8") as f:
            for i, p in enumerate(problems):
                if p["task_id"] in done:
                    continue
                messages = [
                    {"role": "system", "content": cfg["system_prompt"]},
                    {"role": "user", "content": cfg["user_template"].format(prompt=p["prompt"])},
                ]
                t0 = time.perf_counter()
                row = {"condition": cond, "model": tag, "task_id": p["task_id"]}
                try:
                    r = ollama.chat(model=tag, messages=messages, options=cfg["options"])
                    row.update(
                        response=r["message"]["content"],
                        done_reason=r.get("done_reason"),
                        prompt_tokens=r.get("prompt_eval_count"),
                        output_tokens=r.get("eval_count"),
                        eval_ns=r.get("eval_duration"),
                        total_ns=r.get("total_duration"),
                        status="ok",
                    )
                except Exception as e:
                    row.update(response=None, status="error", error=str(e))
                row["wall_seconds"] = round(time.perf_counter() - t0, 3)
                row["truncated"] = row.get("done_reason") == "length"
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(f"[{cond}] {i + 1}/{len(problems)} {p['task_id']} "
                      f"{row['status']}{' TRUNCATED' if row['truncated'] else ''} {row['wall_seconds']}s")

    print(f"Done. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
