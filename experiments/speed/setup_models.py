"""Download the five configured Ollama models, then verify their identities."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from benchmark import ROOT, Ollama, preflight


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-config", type=Path, default=ROOT / "configs/models.json")
    parser.add_argument("--pull", action="store_true", help="Download all configured models (about 15.2 GB of weights total)")
    args = parser.parse_args()
    config = json.loads(args.models_config.read_text(encoding="utf-8"))
    try:
        if args.pull:
            if not shutil.which("ollama"):
                raise RuntimeError("Install Ollama from https://ollama.com/download and reopen your terminal first")
            for c in config["conditions"]:
                print(f"Downloading {c['condition']}: {c['ollama_model']}", flush=True)
                subprocess.run(["ollama", "pull", c["ollama_model"]], check=True)
        checked = preflight(Ollama(), config["conditions"])
        print("Verified installed model digests, quantization levels, and shared model/template metadata:")
        print(", ".join(checked["models"]))
        return 0
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
