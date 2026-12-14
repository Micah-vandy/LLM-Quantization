"""Run a pilot (default) or full speed experiment and generate its analysis."""
import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone

from benchmark import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pull", action="store_true", help="Download the five models before running")
    parser.add_argument("--full", action="store_true", help="Run all 1,200 requests instead of the 40-request pilot")
    parser.add_argument("--allow-cpu", action="store_true", help="Allow and record CPU/partial GPU offloading; changes the comparison to practical deployment performance")
    parser.add_argument("--notes", default="", help="Record laptop power/performance mode and server settings")
    args = parser.parse_args()
    for package in ("matplotlib", "numpy", "psutil"):
        if importlib.util.find_spec(package) is None:
            parser.exit(1, "Install dependencies first: python -m pip install -r experiments/speed/requirements.txt\n")
    folder = ROOT / "experiments/speed"
    prefix = "full" if args.full else "pilot"
    if args.allow_cpu:
        prefix += "-offload"
        print("CPU/partial offloading is allowed and will be recorded. Timing includes placement effects.", flush=True)
    output = ROOT / "results/speed" / (prefix + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    try:
        if args.pull:
            subprocess.run([sys.executable, str(folder / "setup_models.py"), "--pull"], check=True)
        cmd = [sys.executable, str(folder / "benchmark.py"), "--output", str(output), "--notes", args.notes]
        if args.allow_cpu:
            cmd.append("--allow-cpu")
        if not args.full:
            cmd += ["--limit", "8", "--repetitions", "1"]
        subprocess.run(cmd, check=True)
        analysis = [sys.executable, str(folder / "analyze.py"), str(output)]
        if json.loads((output / "metadata.json").read_text(encoding="utf-8"))["status"] == "partial":
            print("Some requests failed. Generating a labeled partial comparison of common prompts.")
            analysis.append("--allow-incomplete")
        subprocess.run(analysis, check=True)
    except subprocess.CalledProcessError as exc:
        return exc.returncode
    except KeyboardInterrupt:
        return 130
    print(f"Open your report: {output / 'analysis/report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
