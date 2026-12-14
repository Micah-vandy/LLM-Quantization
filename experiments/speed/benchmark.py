"""Reproducible, sequential Ollama timing benchmark (Python standard library)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
METRICS = ["wall_seconds", "tokens_per_second", "output_tokens", "input_tokens",
           "load_ns", "prompt_eval_ns", "generation_ns", "total_ns"]
CSV_FIELDS = ["condition", "model", "question_id", "category", "repetition",
              "status", "attempt", *METRICS, "done_reason", "hit_token_limit", "gpu_resident", "failure_kind", "error"]


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def append_record(path, data):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(data, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def command(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=15)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def hardware():
    """Collect explicit system fields, never a complete environment dump."""
    gpu = command(["nvidia-smi", "--query-gpu=name,memory.total,driver_version,power.limit",
                   "--format=csv,noheader"])
    memory = None
    try:
        import psutil
        memory = psutil.virtual_memory().total
    except ImportError:
        pass
    return {
        "os": platform.platform(), "cpu": platform.processor(), "logical_cpus": os.cpu_count(),
        "ram_bytes": memory, "python": sys.version,
        "nvidia_gpu_name_vram_mib_driver_power_w": gpu,
        "nvidia_smi_available": gpu is not None,
        "git_commit": command(["git", "-C", str(ROOT), "rev-parse", "HEAD"]),
        "git_changes": command(["git", "-C", str(ROOT), "status", "--porcelain"]),
        "packages": {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()
                     if d.metadata.get("Name")},
        "client_environment_only": {key: os.environ.get(key) for key in (
            "OLLAMA_NUM_PARALLEL", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE",
            "OLLAMA_NUM_THREADS", "OLLAMA_MAX_LOADED_MODELS")},
        "environment_note": "Client variables do not prove the running server inherited them.",
    }


class OllamaHTTPError(RuntimeError):
    def __init__(self, path, status, detail):
        self.path = path
        self.status = status
        self.repeat_limit = (path == "/api/chat" and status == 500 and
                             str(detail).strip().casefold() == "prediction aborted, token repeat limit reached")
        super().__init__(f"Ollama {path} HTTP {status}: {detail}")


class Ollama:
    def __init__(self, host="http://localhost:11434", timeout=300):
        parsed = urlsplit(host)
        if parsed.scheme not in ("http", "https") or parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("Use a local Ollama server so saved hardware details describe the inference computer")
        if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/"):
            raise ValueError("Host must be a local server origin without credentials, path, or query")
        self.host = host.rstrip("/")
        self.timeout = timeout

    def request(self, path, data=None):
        raw = None if data is None else json.dumps(data).encode("utf-8")
        request = Request(self.host + path, data=raw, headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
        except HTTPError as exc:
            with exc:
                detail = exc.read(4096).decode("utf-8", errors="replace").strip()
            try:
                body = json.loads(detail)
                if isinstance(body, dict) and body.get("error"):
                    detail = str(body["error"])
            except ValueError:
                pass
            raise OllamaHTTPError(path, exc.code, detail or exc.reason) from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise RuntimeError(f"Ollama {path}: {exc}. Check that Ollama is running and the models are installed.") from exc
        if not isinstance(result, dict) or result.get("error"):
            raise RuntimeError(f"Ollama {path} returned an error: {result}")
        return result

    def chat(self, model, prompt, options):
        return self.request("/api/chat", {"model": model, "stream": False, "keep_alive": "10m",
            "messages": [{"role": "user", "content": prompt}], "options": options})

    def unload(self, model):
        self.request("/api/generate", {"model": model, "stream": False, "keep_alive": 0})
        deadline = time.monotonic() + 10
        while self.request("/api/ps").get("models", []):
            if time.monotonic() > deadline:
                raise RuntimeError("Ollama still has a model loaded after unload; stop other clients and retry.")
            time.sleep(0.2)


def positive_int(value, name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def load_inputs(models_path, config_path, limit=None, repetitions=None):
    models = json.loads(models_path.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))
    conditions = models["conditions"]
    if not conditions or len({c["condition"] for c in conditions}) != len(conditions):
        raise ValueError("Model conditions must be nonempty and uniquely named")
    if any(not c.get("ollama_model") or not c.get("expected_digest") for c in conditions):
        raise ValueError("Every condition needs an ollama_model and expected_digest")
    if len({c["ollama_model"] for c in conditions}) != len(conditions):
        raise ValueError("Each condition needs a distinct model tag")
    if repetitions is not None:
        config["repetitions"] = positive_int(repetitions, "repetitions")
    positive_int(config["repetitions"], "repetitions")
    positive_int(config["warmup_requests_per_model_session"], "warm-up count")
    positive_int(config["options"]["num_predict"], "num_predict")
    positive_int(config["options"]["num_ctx"], "num_ctx")
    if config.get("concurrent_requests") != 1 or not config.get("fresh_conversation_per_request"):
        raise ValueError("This runner requires one request at a time and fresh conversations")
    if config["options"]["num_predict"] >= config["options"]["num_ctx"]:
        raise ValueError("Output limit must leave room for the prompt in the context")
    path = ROOT / config["prompt_file"]
    raw = path.read_bytes()
    canonical = raw.replace(b"\r\n", b"\n")
    if config.get("prompt_sha256") != sha256(canonical):
        raise ValueError("Prompt hash differs from the configured snapshot; review and freeze it before running")
    config["prompt_file_observed_sha256"] = sha256(raw)
    config["prompt_checksum_policy"] = "Normalize CRLF record separators to LF; all other bytes must match the pinned snapshot"
    prompts = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if len({p["question_id"] for p in prompts}) != len(prompts):
        raise ValueError("Prompt IDs must be unique")
    for p in prompts:
        if not isinstance(p["prompt"], str) or not p["prompt"].strip() or not p["category"]:
            raise ValueError("Every prompt needs nonempty text and a category")
    if limit is not None:
        positive_int(limit, "limit")
        # Round-robin categories for a pilot rather than only the first writing prompts.
        categories = sorted({p["category"] for p in prompts})
        groups = [[p for p in prompts if p["category"] == c] for c in categories]
        prompts = [g[i] for i in range(max(map(len, groups))) for g in groups if i < len(g)][:limit]
    if not prompts:
        raise ValueError("No prompts selected")
    return models, config, prompts


def make_plan(conditions, prompts, repetitions, seed):
    plan = []
    for rep in range(repetitions):
        offset = rep % len(conditions)
        order = conditions[offset:] + conditions[:offset]
        ids = [p["question_id"] for p in prompts]
        random.Random(seed + rep).shuffle(ids)
        for condition in order:
            plan.append({"condition": condition["condition"], "model": condition["ollama_model"],
                         "repetition": rep + 1, "question_ids": ids[:]})
    return plan


def digest(value):
    return str(value).removeprefix("sha256:")


def preflight(client, conditions):
    version = client.request("/api/version")
    installed = client.request("/api/tags").get("models", [])
    metadata = {}
    signatures = []
    for condition in conditions:
        name = condition["ollama_model"]
        match = next((m for m in installed if name in (m.get("name"), m.get("model"))), None)
        if match is None:
            raise ValueError(f"Missing {name}. Install it with: ollama pull {name}")
        if digest(match.get("digest")) != digest(condition["expected_digest"]):
            raise ValueError(f"Digest mismatch for {name}; the tag changed or a different artifact was installed. Review configs/models.json.")
        show = client.request("/api/show", {"model": name})
        details = show.get("details", {})
        if str(details.get("quantization_level", "")).upper() != condition["quantization"].upper():
            raise ValueError(f"Unexpected quantization for {name}: {details.get('quantization_level')}")
        if details.get("family") != "qwen2":
            raise ValueError(f"Unexpected model family for {name}")
        signatures.append((show.get("template"), show.get("system"), show.get("parameters"),
                           details.get("parameter_size"), show.get("model_info", {}).get("general.parameter_count")))
        metadata[condition["condition"]] = {"installed": match, "show": show}
    if any(s != signatures[0] for s in signatures[1:]):
        raise ValueError("Models have different templates, system prompts, parameters, or parameter counts")
    return {"version": version, "models": metadata}


def placement(client, condition, expected_digest, context):
    loaded = client.request("/api/ps").get("models", [])
    if len(loaded) != 1:
        raise RuntimeError("Expected exactly one loaded model; close other Ollama clients")
    model = loaded[0]
    if digest(model.get("digest")) != digest(expected_digest):
        raise RuntimeError("Loaded model digest does not match this condition")
    if model.get("context_length") is not None and model["context_length"] != context:
        raise RuntimeError("Ollama reports a different context length from the configured value")
    size = model.get("size", 0)
    vram = model.get("size_vram", 0)
    # A strict check: partial offload must not silently enter a GPU-only experiment.
    full = isinstance(size, (int, float)) and size > 0 and isinstance(vram, (int, float)) and vram >= size
    return {"condition": condition, "gpu_resident": full, "ollama_ps": model}


def response_metrics(response, wall_seconds, max_tokens, context):
    def number(key, positive=False):
        value = response.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
            raise ValueError(f"Invalid or missing {key}")
        if value < 0 or (positive and value == 0):
            raise ValueError(f"Invalid {key}: {value}")
        return value
    if response.get("done") is not True:
        raise ValueError("Ollama did not finish the response")
    output = number("eval_count", positive=True)
    generation = number("eval_duration", positive=True)
    inputs = number("prompt_eval_count", positive=True)
    if inputs + max_tokens > context:
        raise ValueError("Prompt plus output budget exceeds the configured context; increase context and rerun all conditions")
    if not math.isfinite(wall_seconds) or wall_seconds <= 0:
        raise ValueError("Invalid wall time")
    return {
        "wall_seconds": wall_seconds, "tokens_per_second": output * 1e9 / generation,
        "output_tokens": output, "input_tokens": inputs,
        "generation_ns": generation, "load_ns": number("load_duration"),
        "prompt_eval_ns": number("prompt_eval_duration"), "total_ns": number("total_duration"),
        "done_reason": response.get("done_reason"),
        "hit_token_limit": response.get("done_reason") == "length" or output >= max_tokens,
    }


def export_csv(directory):
    path = directory / "responses.jsonl"
    records = [] if not path.exists() else [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]
    with (directory / "measurements.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def prepare_session(client, block, condition, config, output, allow_cpu, recovery=None):
    model = block["model"]
    session = {"condition": block["condition"], "repetition": block["repetition"],
               "recovery_after_question": recovery}
    if recovery is not None:
        # A crashed runner may already have dropped the model.
        loaded = client.request("/api/ps").get("models", [])
        if loaded:
            if len(loaded) != 1 or digest(loaded[0].get("digest")) != digest(condition["expected_digest"]):
                raise RuntimeError("Unexpected model in memory during recovery")
            client.unload(model)
        time.sleep(2)
    preflight(client, [condition])
    for warmup in range(config["warmup_requests_per_model_session"]):
        options = {**config["options"], "num_predict": min(32, config["options"]["num_predict"])}
        response = client.chat(model, "Explain briefly why measuring computer performance requires repeated experiments.", options)
        if response.get("done") is not True:
            raise RuntimeError("Warm-up did not complete")
        append_record(output / "warmups.jsonl", {**session, "warmup": warmup + 1, "response": response})
    state = placement(client, block["condition"], condition["expected_digest"], config["options"]["num_ctx"])
    telemetry = command(["nvidia-smi", "--query-gpu=temperature.gpu,pstate,utilization.gpu,power.draw", "--format=csv,noheader"])
    append_record(output / "placement.jsonl", {"timestamp": now(), **session,
        "nvidia_temperature_c_pstate_utilization_percent_power_w": telemetry, **state})
    if not state["gpu_resident"] and not allow_cpu:
        raise RuntimeError(f"{model} is not fully GPU-resident according to Ollama. Choose settings that fit all five models, or explicitly use --allow-cpu and report offloading.")
    return state


def run(client, models, config, prompts, output, allow_cpu=False, notes=""):
    output.mkdir(parents=True, exist_ok=False)
    conditions = models["conditions"]
    plan = make_plan(conditions, prompts, config["repetitions"], config.get("order_seed", 42))
    by_condition = {c["condition"]: c for c in conditions}
    by_id = {p["question_id"]: p for p in prompts}
    write_json(output / "plan.json", plan)
    write_json(output / "prompts.json", prompts)
    metadata = {"schema_version": 1, "started_at": now(), "status": "running",
                "experiment": "ollama_speed", "synthetic": False, "host": client.host,
                "models_config": models, "benchmark_config": config, "hardware": hardware(),
                "allow_cpu": allow_cpu, "notes": notes, "selected_prompts": len(prompts),
                "expected_requests": sum(len(p["question_ids"]) for p in plan),
                "completed_requests": 0, "failed_requests": 0, "server_errors": 0,
                "recovered_requests": 0, "repeat_limit_failures": 0, "max_attempts_per_chat_5xx": 2}
    write_json(output / "metadata.json", metadata)
    current = None
    try:
        if client.request("/api/ps").get("models", []):
            raise RuntimeError("Ollama already has models loaded. Run ollama ps and ollama stop MODEL for each, then retry in a new output directory.")
        metadata["ollama"] = preflight(client, conditions)
        write_json(output / "metadata.json", metadata)
        for block in plan:
            condition = by_condition[block["condition"]]
            current = block["model"]
            state = prepare_session(client, block, condition, config, output, allow_cpu)
            consecutive_server_failures = 0
            for question_id in block["question_ids"]:
                prompt = by_id[question_id]
                number = metadata["completed_requests"] + metadata["failed_requests"] + 1
                record = {"condition": block["condition"], "model": current, "request_number": number,
                          "question_id": question_id, "category": prompt["category"],
                          "repetition": block["repetition"], "status": "ok", "gpu_resident": state["gpu_resident"]}
                metadata["current_request"] = {key: record[key] for key in ("condition", "question_id", "repetition", "request_number")}
                repeat_only = True
                try:
                    for attempt in (1, 2):
                        record.update(timestamp=now(), attempt=attempt)
                        start = time.perf_counter()
                        try:
                            response = client.chat(current, prompt["prompt"], config["options"])
                            wall = time.perf_counter() - start
                            break
                        except OllamaHTTPError as exc:
                            if exc.path != "/api/chat" or not 500 <= exc.status < 600:
                                raise
                            elapsed = time.perf_counter() - start
                            metadata["server_errors"] += 1
                            repeat_only = repeat_only and exc.repeat_limit
                            append_record(output / "server_errors.jsonl", {**record, "status": "error",
                                "failure_kind": "token_repeat_limit" if exc.repeat_limit else "server_error",
                                "error": str(exc), "http_status": exc.status, "wall_seconds": elapsed})
                            print(f"Request {number}, {current}, question {question_id}, attempt {attempt}: {exc}", flush=True)
                            if attempt == 2:
                                record.update(status="error", error=str(exc), wall_seconds=elapsed,
                                              failure_kind="token_repeat_limit" if repeat_only else "server_error")
                                break
                            print("Reloading and warming up before one retry.", flush=True)
                            state = prepare_session(client, block, condition, config, output, allow_cpu, question_id)
                    if record["status"] == "error":
                        append_record(output / "responses.jsonl", record)
                        metadata["failed_requests"] += 1
                        # The repeat guard terminates a generation even when the server is healthy.
                        metadata["repeat_limit_failures"] += int(repeat_only)
                        consecutive_server_failures = 0 if repeat_only else consecutive_server_failures + 1
                        write_json(output / "metadata.json", metadata)
                        if consecutive_server_failures >= 2:
                            raise RuntimeError(f"Two consecutive prompts failed twice with server errors. Last error: {record['error']}")
                        reason = "Token repeat limit on both attempts" if repeat_only else "Both attempts failed"
                        print(f"[{number}/{metadata['expected_requests']}] {reason}. Failure recorded. Continuing.", flush=True)
                        if question_id != block["question_ids"][-1]:
                            state = prepare_session(client, block, condition, config, output, allow_cpu, question_id)
                        continue
                    record["response"] = response  # Preserve raw output even if validation fails.
                    record.update(response_metrics(response, wall, config["options"]["num_predict"], config["options"]["num_ctx"]))
                    state = placement(client, block["condition"], condition["expected_digest"], config["options"]["num_ctx"])
                    record["gpu_resident"] = state["gpu_resident"]
                    if not state["gpu_resident"] and not allow_cpu:
                        raise RuntimeError("GPU placement changed during the run")
                except Exception as exc:
                    if record["status"] == "error":
                        raise  # This request was already recorded before session recovery.
                    record.update(status="error", error=str(exc))
                    record.setdefault("wall_seconds", time.perf_counter() - start)
                    metadata["failed_requests"] += 1
                    append_record(output / "responses.jsonl", record)
                    raise  # Abort rather than create a silently biased sample.
                append_record(output / "responses.jsonl", record)
                consecutive_server_failures = 0
                metadata["recovered_requests"] += int(record["attempt"] == 2)
                metadata["completed_requests"] += 1
                print(f"[{number}/{metadata['expected_requests']}] {block['condition']} question={question_id} rep={block['repetition']}: {record['tokens_per_second']:.2f} tok/s, {record['wall_seconds']:.2f} s", flush=True)
            metadata.pop("current_request", None)
            client.unload(current)
            current = None
            write_json(output / "metadata.json", metadata)
        metadata["status"] = "partial" if metadata["failed_requests"] else "completed"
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
        metadata["finished_at"] = now()
        write_json(output / "metadata.json", metadata)
        export_csv(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-config", type=Path, default=ROOT / "configs/models.json")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/benchmark.json")
    parser.add_argument("--host", default="http://localhost:11434")
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--limit", type=int, help="Category-balanced pilot subset")
    parser.add_argument("--repetitions", type=int)
    parser.add_argument("--output", type=Path, help="New directory; existing directories are never overwritten")
    parser.add_argument("--allow-cpu", action="store_true", help="Explicitly allow and label CPU/partial offload")
    parser.add_argument("--notes", default="", help="Laptop/desktop, AC power, performance mode, server settings")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="Validate inputs and print schedule counts without Ollama")
    mode.add_argument("--check", action="store_true", help="Check installed model identities without inference")
    args = parser.parse_args()
    try:
        models, config, prompts = load_inputs(args.models_config, args.config, args.limit, args.repetitions)
        if args.timeout <= 0:
            raise ValueError("Timeout must be positive")
        if args.plan:
            print(json.dumps({"prompts": len(prompts), "conditions": len(models["conditions"]),
                "repetitions": config["repetitions"], "measured_requests": len(prompts) * len(models["conditions"]) * config["repetitions"],
                "warmup_requests": len(models["conditions"]) * config["repetitions"] * config["warmup_requests_per_model_session"]}, indent=2))
            return 0
        client = Ollama(args.host, args.timeout)
        if args.check:
            checked = preflight(client, models["conditions"])
            print(json.dumps({"ollama": checked["version"], "verified_conditions": list(checked["models"]),
                              "hardware": hardware(), "note": "GPU residency is checked during actual runs, after loading."}, indent=2))
            return 0
        output = args.output or ROOT / "results/speed" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        run(client, models, config, prompts, output, args.allow_cpu, args.notes)
        print(f"Saved run: {output}")
        return 0
    except KeyboardInterrupt:
        print("Interrupted; completed measurements were preserved.", file=sys.stderr)
        return 130
    except (ValueError, RuntimeError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
