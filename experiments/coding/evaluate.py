"""Execute generated solutions against HumanEval tests and score pass@1.

Usage: python experiments/coding/evaluate.py results/coding/<run_id>

Each solution runs in a separate Python subprocess in a temporary directory,
with a timeout, an empty environment, and (on macOS/Linux) memory/CPU limits.
This is basic isolation, not a security sandbox: only run code from these models,
ideally inside a container or VM without network access.

Writes per-problem results to scored_<condition>.jsonl and summary.csv.
"""

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

CODE_BLOCK = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
OPEN_BLOCK = re.compile(r"```(?:python|py)?\s*\n(.*)", re.DOTALL | re.IGNORECASE)


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def extract_code(response, problem):
    """Return (program, extraction_method)."""
    if not response:
        return None, "empty"
    blocks = CODE_BLOCK.findall(response)
    if blocks:
        # Prefer the block that defines the entry point.
        chosen = next((b for b in blocks if f"def {problem['entry_point']}" in b), blocks[0])
        method = "fenced"
    elif m := OPEN_BLOCK.search(response):  # unterminated fence (often truncation)
        chosen, method = m.group(1), "unterminated_fence"
    else:
        chosen, method = response, "raw"
    if f"def {problem['entry_point']}" not in chosen:
        # Model returned only the body: attach it to the original prompt.
        chosen = problem["prompt"] + chosen
        method += "+prompt"
    else:
        # Keep the prompt's imports/helper defs available.
        header = "\n".join(l for l in problem["prompt"].splitlines() if l.startswith(("import ", "from ")))
        chosen = header + "\n" + chosen
    return chosen, method


def limit_resources():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    except Exception:
        pass  # Not supported on this OS (e.g. Windows, some macOS limits)


def run_program(program, problem, timeout):
    test = f"{program}\n\n{problem['test']}\n\ncheck({problem['entry_point']})\n"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "solution.py"
        path.write_text(test, encoding="utf-8")
        try:
            p = subprocess.run(
                [sys.executable, "-I", str(path)], cwd=tmp, env={}, capture_output=True, text=True,
                timeout=timeout, preexec_fn=limit_resources if sys.platform != "win32" else None,
            )
        except subprocess.TimeoutExpired:
            return "timeout", ""
    if p.returncode == 0:
        return "pass", ""
    err = p.stderr.strip().splitlines()
    last = err[-1] if err else ""
    if "SyntaxError" in last or "IndentationError" in last:
        return "syntax_error", last
    if "AssertionError" in last:
        return "wrong_answer", last
    return "runtime_error", last


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--config", default=HERE / "config.json", type=Path)
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text())
    problems = {p["task_id"]: p for p in load_jsonl(ROOT / cfg["dataset"])}
    summary = []

    for gen_path in sorted(args.run_dir.glob("generations_*.jsonl")):
        cond = gen_path.stem.removeprefix("generations_")
        scored = []
        for row in load_jsonl(gen_path):
            prob = problems[row["task_id"]]
            if row["status"] != "ok":
                result, detail, method = "generation_error", row.get("error", ""), "none"
            else:
                program, method = extract_code(row["response"], prob)
                result, detail = run_program(program, prob, cfg["exec_timeout_seconds"])
            scored.append({**{k: row.get(k) for k in ("condition", "task_id", "output_tokens", "truncated")},
                           "extraction": method, "result": result, "detail": detail[:300]})
        with open(args.run_dir / f"scored_{cond}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(s) + "\n" for s in scored)

        n = len(scored)
        k = sum(s["result"] == "pass" for s in scored)
        lo, hi = wilson(k, n)
        counts = {r: sum(s["result"] == r for s in scored) for r in
                  ("pass", "wrong_answer", "runtime_error", "syntax_error", "timeout", "generation_error")}
        summary.append({"condition": cond, "n": n, "passed": k, "pass_at_1": round(k / n, 4) if n else 0,
                        "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                        "truncated": sum(bool(s["truncated"]) for s in scored), **counts})
        print(f"{cond:>5}: pass@1 = {k}/{n} = {k / n:.3f}  (95% CI {lo:.3f}-{hi:.3f})  {counts}")

    if summary:
        cols = list(summary[0])
        lines = [",".join(cols)] + [",".join(str(s[c]) for c in cols) for s in summary]
        (args.run_dir / "summary.csv").write_text("\n".join(lines) + "\n")
        print(f"Wrote {args.run_dir / 'summary.csv'}")
    else:
        print("No generations_*.jsonl files found.")


if __name__ == "__main__":
    main()
