"""Run the speed pilot and full experiment on Windows, then zip both run folders."""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_DEFLATED

import benchmark as bench
from analyze import analyze

RELEASE = "Speed study v3"


def ensure_models(client, conditions):
    if client.request("/api/ps").get("models"):
        raise RuntimeError("A model is already loaded. Use ollama ps, then ollama stop MODEL_NAME for each loaded model and try again.")
    installed = client.request("/api/tags").get("models", [])
    names = {m.get("name", "").lower() for m in installed}
    for condition in conditions:
        tag = condition["ollama_model"]
        if tag.lower() not in names:
            print("Downloading missing model", tag)
            subprocess.run(["ollama", "pull", tag], check=True)
    bench.preflight(client, conditions)


def main():
    root = bench.ROOT
    client = bench.Ollama()
    inputs = (root / "configs/models.json", root / "configs/benchmark.json")
    models, config, prompts = bench.load_inputs(*inputs)
    print(RELEASE, "- Checking local Ollama. First-time downloads can total about 15.2 GB.")
    ensure_models(client, models["conditions"])
    print("All models verified. Keep the computer plugged in and awake.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    notes = RELEASE + " | benchmark.py SHA256 " + bench.sha256((root / "experiments/speed/benchmark.py").read_bytes())
    runs = []
    pilot_models, pilot_config, pilot_prompts = bench.load_inputs(*inputs, limit=8, repetitions=1)
    # Exercise the failing Q2 block first. The full experiment retains its original order.
    pilot_models["conditions"].sort(key=lambda c: c["condition"] != "Q2")
    for label, data in [("pilot", (pilot_models, pilot_config, pilot_prompts)),
                        ("full", (models, config, prompts))]:
        folder = root / "results" / "speed" / (label + "-" + stamp)
        print("Starting", label, "with GPU-only placement checks.")
        try:
            bench.run(client, *data, folder, notes=notes)
            metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
            partial = metadata["status"] == "partial"
            if partial:
                print(f"Partial {label}. Only prompts completed across all models will be compared.")
            summary = analyze(folder, folder / "analysis", allow_incomplete=partial)
        except Exception as exc:
            diagnostic = root / ("speed-error-" + stamp + ".txt")
            lines = [RELEASE, label, str(exc)]
            for name in ("metadata.json", "server_errors.jsonl"):
                file = folder / name
                if file.exists() and name == "metadata.json":
                    info = json.loads(file.read_text(encoding="utf-8"))
                    lines.append(json.dumps({k: info.get(k) for k in (
                        "current_request", "status", "completed_requests", "failed_requests",
                        "server_errors", "repeat_limit_failures", "error", "cleanup_error")}, indent=2))
                elif file.exists():
                    lines.extend(file.read_text(encoding="utf-8").splitlines()[-4:])
            diagnostic.write_text("\n".join(lines), encoding="utf-8")
            print("Error details saved to", diagnostic)
            raise
        print("Report:", folder / "analysis/report.md")
        if not summary:
            print("No common prompts for timing. Saved completion counts only.")
        for row in summary:
            print(f"{row['condition']}: {row['tokens_per_second_mean']:.2f} tokens/s")
        runs.append(folder)
        if partial and label == "pilot":
            print("The pilot has missing responses. The full run will track failures and compare only matched prompts.")
    archive = root / ("speed-results-" + stamp + ".zip")
    with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
        for folder in runs:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(root))
    with ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("ZIP verification failed. The original runs remain in results/speed.")
    print("Results saved locally:", archive)
    if os.name == "nt":
        subprocess.Popen(["explorer.exe", "/select,", str(archive)])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, KeyError) as error:
        sys.exit(f"ERROR: {error}")
