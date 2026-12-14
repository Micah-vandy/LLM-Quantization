"""Measure storage, GPU memory and RAM for the five Qwen2.5-3B versions on this computer."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from statistics import median
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "speed"))  # Reuse the speed experiment's Ollama client and input checks.
from benchmark import ROOT, Ollama, append_record, digest, hardware, load_inputs, now, placement, preflight, write_json  # noqa: E402

MIB = 2 ** 20
WARMUP_PROMPT = "Explain briefly why measuring computer performance requires repeated experiments."  # Same as speed.
MODEL_LAYER = "application/vnd.ollama.image.model"
REPEAT_ABORT = "token repeat limit"
SAMPLE_FIELDS = ["block", "phase", "seconds", "gpu_used_mib", "runner_pid", "runner_rss_bytes"]
LOADED_PHASES = ("load", "idle", "inference")


def models_dir():
    custom = os.environ.get("OLLAMA_MODELS")
    return Path(custom) if custom else Path.home() / ".ollama" / "models"


def manifest_path(base, name):
    """qwen2.5:3b-instruct-fp16 -> manifests/registry.ollama.ai/library/qwen2.5/3b-instruct-fp16"""
    repo, tag = name.split(":")
    return base / "manifests" / "registry.ollama.ai" / "library" / repo / tag


def measure_storage(conditions, base, parameters):
    """Weight-file size on disk and bits per weight for each version."""
    rows = []
    for c in conditions:
        name = c["ollama_model"]
        path = manifest_path(base, name)
        if not path.is_file():
            raise ValueError(f"No manifest for {name}. Install it with: ollama pull {name}")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        weights = [layer for layer in manifest["layers"] if layer["mediaType"] == MODEL_LAYER]
        if len(weights) != 1 or digest(weights[0]["digest"]) != c["gguf_sha256"]:
            raise ValueError(f"{name}: weight file differs from the one pinned in configs/models.json")
        disk = (base / "blobs" / f"sha256-{c['gguf_sha256']}").stat().st_size
        if disk != weights[0]["size"] or disk != c["model_weight_bytes"]:
            raise ValueError(f"{name}: weight file on disk is {disk} bytes, unlike its manifest or pinned size")
        rows.append({"condition": c["condition"], "model": name, "quantization": c["quantization"],
                     "weight_file_bytes": disk, "parameters": parameters, "bits_per_weight": disk * 8 / parameters})
    return rows


class GpuMonitor:
    """Whole-GPU memory use streamed from nvidia-smi (on Windows, nvidia-smi does not report it per program)."""

    def __init__(self, interval):
        self.interval = interval
        self.latest, self.process = None, None

    def start(self):
        if shutil.which("nvidia-smi") is None:
            return False
        self.process = subprocess.Popen(
            ["nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits",
             "-lms", str(max(50, int(self.interval * 1000)))],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        threading.Thread(target=self._read, daemon=True).start()
        deadline = time.monotonic() + 5
        while self.latest is None and time.monotonic() < deadline:
            time.sleep(0.05)
        return self.latest is not None

    def _read(self):
        for line in self.process.stdout:
            try:
                self.latest = float(line.strip())
            except ValueError:
                pass

    def read(self):
        if self.process is None or self.process.poll() is not None:
            return None
        return self.latest

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()


class OllamaProcesses:
    """RAM of Ollama's model runner (llama-server.exe on Windows): the process whose command line
    names the model's weight file, so the Python client and the Ollama server are not counted."""

    def __init__(self):
        import psutil
        self.psutil = psutil
        self.runner, self.weight, self.last_search = None, None, 0.0

    def find_runner(self, weight):
        key = f"sha256-{weight}"
        for process in self.psutil.process_iter(["cmdline"]):
            try:
                if any(key in part for part in process.info["cmdline"] or []):
                    return process
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                continue
        return None

    def read(self, weight):
        row = {"runner_pid": None, "runner_rss_bytes": None}
        if weight != self.weight:
            self.runner, self.weight, self.last_search = None, weight, 0.0
        if not weight:
            return row
        if self.runner is None and time.monotonic() - self.last_search > 0.5:
            self.last_search = time.monotonic()
            self.runner = self.find_runner(weight)
        if self.runner is not None:
            try:
                row.update(runner_pid=self.runner.pid, runner_rss_bytes=self.runner.memory_info().rss)
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                self.runner = None
        return row


class Sampler:
    """Background sampler: one row per interval, labeled with the current block and phase."""

    def __init__(self, read_gpu, processes, interval):
        self.read_gpu, self.processes, self.interval = read_gpu, processes, interval
        self.rows, self.block, self.phase, self.weight = [], None, None, None
        self.lock, self.stopped = threading.Lock(), threading.Event()
        self.started = time.perf_counter()
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def start(self):
        self.thread.start()

    def set_phase(self, block, phase, weight=None):
        with self.lock:
            self.block, self.phase, self.weight = block, phase, weight
        self.sample()  # Every phase gets at least one sample.

    def sample(self):
        with self.lock:
            block, phase, weight = self.block, self.phase, self.weight
        if block is None:
            return
        row = {"block": block, "phase": phase, "seconds": round(time.perf_counter() - self.started, 4),
               "gpu_used_mib": self.read_gpu(), **self.processes.read(weight)}
        with self.lock:
            self.rows.append(row)

    def _loop(self):
        while not self.stopped.is_set():
            self.sample()
            self.stopped.wait(self.interval)

    def take(self, block):
        with self.lock:
            taken = [r for r in self.rows if r["block"] == block]
            self.rows = [r for r in self.rows if r["block"] != block]
        return taken

    def stop(self):
        self.stopped.set()
        if self.thread.is_alive():
            self.thread.join(timeout=5)


def summarize_block(rows, tolerance_mib):
    """GPU memory added by the model (loaded minus the pre-load baseline) and the runner's RAM.

    The subtraction is only valid if other programs' GPU use stayed the same during the block, so the
    block is marked unsteady if the baseline or the loaded readings moved, or the card did not return
    to the baseline after unloading, by more than tolerance_mib."""
    def values(phases, key):
        return [r[key] for r in rows if r["phase"] in phases and r[key] is not None]

    def mean(items):
        return sum(items) / len(items) if items else None

    gpu_base = mean(values(("baseline",), "gpu_used_mib"))
    gpu_idle = mean(values(("idle",), "gpu_used_mib"))
    gpu_peak = max(values(LOADED_PHASES, "gpu_used_mib"), default=None)
    ram = values(LOADED_PHASES, "runner_rss_bytes")
    base, loaded, after = (values(p, "gpu_used_mib") for p in (("baseline",), ("idle", "inference"), ("unloaded",)))
    shift = None
    if base and loaded:
        shift = max(max(base) - min(base), max(loaded) - min(loaded))
        if after:  # The median ignores the first readings after unloading, which can lag.
            shift = max(shift, abs(median(after) - gpu_base))
    return {
        "gpu_baseline_bytes": None if gpu_base is None else gpu_base * MIB,
        "gpu_idle_bytes": None if None in (gpu_idle, gpu_base) else (gpu_idle - gpu_base) * MIB,
        "gpu_peak_bytes": None if None in (gpu_peak, gpu_base) else (gpu_peak - gpu_base) * MIB,
        "runner_rss_idle_bytes": mean(values(("idle",), "runner_rss_bytes")),
        "runner_rss_peak_bytes": max(ram, default=None),
        "gpu_background_change_bytes": None if shift is None else shift * MIB,
        "gpu_steady": None if shift is None else shift <= tolerance_mib,
    }


def chat(client, model, prompt, options):
    """Send one request. Ollama's abort for endless repetition (Ollama's Q2_K file triggers it) is returned
    as an outcome, not raised: the model was loaded and generating, so its memory use still counts."""
    body = {"model": model, "stream": False, "keep_alive": "10m",
            "messages": [{"role": "user", "content": prompt}], "options": options}
    request = Request(client.host + "/api/chat", data=json.dumps(body).encode("utf-8"),
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=client.timeout) as response:
            result = json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        if REPEAT_ABORT in detail:
            return None, detail
        raise RuntimeError(f"Ollama /api/chat for {model}: HTTP {exc.code}: {detail}") from exc
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Ollama /api/chat for {model}: {exc}. Check that Ollama is running.") from exc
    if result.get("done") is not True:
        raise RuntimeError(f"{model} did not finish its response")
    return result, None


def make_plan(conditions, contexts, rounds, seed):
    """Every (version, context) pair once per round, in a reproducibly shuffled order."""
    plan = []
    for index in range(rounds):
        pairs = [(c["condition"], context) for c in conditions for context in contexts]
        random.Random(seed + index).shuffle(pairs)
        plan += [{"round": index + 1, "condition": name, "context": context} for name, context in pairs]
    return plan


def other_gpu_programs():
    """Names of other programs using the GPU at the start; they raise the baseline and add noise."""
    if shutil.which("nvidia-smi") is None:
        return None
    try:
        out = subprocess.run(["nvidia-smi", "--query-compute-apps=process_name", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    names = {Path(line.strip().replace("\\", "/")).name for line in out.splitlines() if line.strip()}
    return sorted(n for n in names if not n.startswith("["))


def write_csv(path, rows, fields=None):
    if not rows:
        return
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), extrasaction="ignore")
        if new:
            writer.writeheader()
        writer.writerows(rows)


def run(client, conditions, bench_config, memory, prompts, output, gpu, processes,
        notes="", storage_only=False, base=None):
    output.mkdir(parents=True, exist_ok=False)
    base = base or models_dir()
    by_name = {c["condition"]: c for c in conditions}
    options = bench_config["options"]
    metadata = {"experiment": "ollama_memory", "synthetic": False, "status": "running", "started_at": now(),
                "notes": notes, "conditions": conditions, "speed_settings_used": bench_config,
                "memory_config": memory, "prompt_ids": [p["question_id"] for p in prompts],
                "hardware": hardware(), "other_gpu_programs_at_start": other_gpu_programs(), "completed_blocks": 0}
    write_json(output / "metadata.json", metadata)
    sampler, current = None, None
    try:
        if client.request("/api/ps").get("models", []):
            raise RuntimeError("Ollama already has a model loaded. Run ollama ps, then ollama stop MODEL for each.")
        checked = preflight(client, conditions)
        metadata["ollama_version"] = checked["version"].get("version")
        # preflight already checked that all five report the same parameter count.
        parameters = next(iter(checked["models"].values()))["show"]["model_info"]["general.parameter_count"]
        storage = measure_storage(conditions, base, parameters)
        write_csv(output / "storage.csv", storage)
        write_json(output / "metadata.json", metadata)
        print("Storage: " + ", ".join(f"{r['condition']} {r['weight_file_bytes'] / 1e9:.2f} GB "
                                      f"({r['bits_per_weight']:.2f} bits/weight)" for r in storage), flush=True)
        if storage_only:
            metadata["status"] = "completed"
            return
        metadata["gpu_monitor"] = gpu.start()
        if not metadata["gpu_monitor"]:
            print("WARNING: nvidia-smi is unavailable; GPU memory will not be measured.", flush=True)
        sampler = Sampler(gpu.read, processes, memory["sample_interval_seconds"])
        sampler.start()
        plan = make_plan(conditions, memory["contexts"], memory["rounds"], memory["order_seed"])
        metadata["planned_blocks"] = len(plan)
        write_json(output / "plan.json", plan)
        write_json(output / "prompts.json", prompts)
        orders = {r: [p["question_id"] for p in prompts] for r in range(1, memory["rounds"] + 1)}
        for r, ids in orders.items():
            random.Random(memory["order_seed"] + r).shuffle(ids)
        by_id = {p["question_id"]: p for p in prompts}
        for number, block in enumerate(plan, 1):
            condition = by_name[block["condition"]]
            name, weight, context = condition["ollama_model"], condition["gguf_sha256"], block["context"]
            settings = {**options, "num_ctx": context}
            sampler.set_phase(number, "baseline")
            time.sleep(memory["baseline_seconds"])
            sampler.set_phase(number, "load", weight)
            current = name
            chat(client, name, WARMUP_PROMPT, {**settings, "num_predict": min(32, options["num_predict"])})
            full_gpu = placement(client, name, condition["expected_digest"], context)["gpu_resident"]
            sampler.set_phase(number, "idle", weight)
            time.sleep(memory["idle_seconds"])
            sampler.set_phase(number, "inference", weight)
            aborted = 0
            for question_id in orders[block["round"]]:
                prompt = by_id[question_id]
                response, error = chat(client, name, prompt["prompt"], settings)
                aborted += error is not None
                response = response or {}
                append_record(output / "requests.jsonl", {
                    "block": number, **block, "question_id": question_id, "category": prompt["category"],
                    "status": "ok" if error is None else "aborted_repeat_limit", "error": error,
                    "input_tokens": response.get("prompt_eval_count"), "output_tokens": response.get("eval_count"),
                    "done_reason": response.get("done_reason"), "response": response.get("message", {}).get("content")})
            full_gpu = full_gpu and placement(client, name, condition["expected_digest"], context)["gpu_resident"]
            sampler.set_phase(None, None)
            client.unload(name)
            current = None
            waited = time.monotonic()
            while processes.find_runner(weight) is not None:  # It frees its GPU memory as it exits.
                if time.monotonic() - waited > 15:
                    raise RuntimeError(f"Ollama's model process for {name} did not exit after unloading")
                time.sleep(0.2)
            sampler.set_phase(number, "unloaded")  # Also lets the card settle before the next baseline.
            time.sleep(memory["unloaded_seconds"])
            sampler.set_phase(None, None)
            rows = sampler.take(number)
            write_csv(output / "samples.csv", rows, SAMPLE_FIELDS)
            summary = {"block": number, **block, "model": name, "aborted_requests": aborted,
                       "full_gpu": full_gpu, **summarize_block(rows, memory["background_tolerance_mib"])}
            append_record(output / "blocks.jsonl", summary)
            metadata["completed_blocks"] = number
            write_json(output / "metadata.json", metadata)
            gpu_text = "n/a" if summary["gpu_peak_bytes"] is None else f"{summary['gpu_peak_bytes'] / 1e9:.2f} GB"
            ram_text = "n/a" if summary["runner_rss_peak_bytes"] is None else f"{summary['runner_rss_peak_bytes'] / 1e9:.2f} GB"
            print(f"[{number}/{len(plan)}] {block['condition']} context={context} round={block['round']}: "
                  f"GPU +{gpu_text}, RAM {ram_text}{'' if full_gpu else ' (NOT fully on GPU)'}"
                  f"{f'; {aborted} answer(s) stopped for repetition' if aborted else ''}"
                  f"{'; other GPU use changed, GPU numbers set aside' if summary['gpu_steady'] is False else ''}", flush=True)
        metadata["status"] = "completed"
    except KeyboardInterrupt:
        metadata.update(status="interrupted", error="Stopped by user")
        raise
    except Exception as exc:
        metadata.update(status="failed", error=str(exc))
        raise
    finally:
        if current:
            try:
                client.unload(current)
            except Exception as exc:
                metadata["cleanup_error"] = str(exc)
        if sampler:
            sampler.stop()
        gpu.stop()
        metadata["finished_at"] = now()
        write_json(output / "metadata.json", metadata)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="1 round, contexts 2048 and 32768, 2 prompts")
    parser.add_argument("--storage-only", action="store_true", help="Measure storage only; no model is loaded")
    parser.add_argument("--notes", default="", help="Power source, power mode, programs closed")
    args = parser.parse_args()
    try:
        memory = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
        if args.pilot:
            memory.update(memory["pilot"])
        models, bench_config, prompts = load_inputs(ROOT / "configs/models.json", ROOT / "configs/benchmark.json",
                                                    memory["prompt_limit"])
        if bench_config["options"]["num_ctx"] not in memory["contexts"]:
            raise ValueError(f"Contexts must include the team's context ({bench_config['options']['num_ctx']})")
        mode = "storage" if args.storage_only else ("pilot" if args.pilot else "full")
        output = ROOT / "results/memory" / f"{mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
        run(Ollama(timeout=600), models["conditions"], bench_config, memory, prompts, output,
            GpuMonitor(memory["sample_interval_seconds"]), OllamaProcesses(), args.notes, args.storage_only)
        print(f"Saved run: {output}")
        import analyze_memory
        analyze_memory.analyze(output, output / "analysis")
        print(f"Open the report: {output / 'analysis/report.md'}")
        return 0
    except KeyboardInterrupt:
        print("Interrupted; completed blocks were preserved.", file=sys.stderr)
        return 130
    except (ValueError, RuntimeError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
