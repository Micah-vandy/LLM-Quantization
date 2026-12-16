"""Run the MT-Bench math conversations against every configured model.

For each model the runner starts an empty conversation per question, sends the
system message and turn 1, appends the model's actual reply, then sends turn 2.
The correct answers are never used: only the ``question`` fields from
``data/math_questions.json`` are sent.

Outputs under ``results/math/``:

- ``raw_responses.jsonl``: append-only successful turns, keyed by
  ``(run_id, model_digest, question_id, turn)``;
- ``failures.jsonl``: append-only infrastructure failures with the error and
  attempt count;
- ``environment.json``: one entry per run with host, GPU, Ollama, model and
  config metadata.

One request and one loaded model at a time; each variant is unloaded before the
next one starts. Rerunning with the same ``--run-id`` resumes without
duplicating records.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[1]
DEFAULT_CONFIG = BASE_DIR / "config.json"
DEFAULT_DATA = REPO_ROOT / "data" / "math_questions.json"
DEFAULT_RESULTS_DIR = REPO_ROOT / "results" / "math"

CONTROL_TIMEOUT_SECONDS = 30
COMMAND_TIMEOUT_SECONDS = 15


class BenchmarkError(RuntimeError):
    """Raised when setup, a model request or the result files are invalid."""


class OllamaHTTPError(BenchmarkError):
    """An HTTP error returned by the Ollama server."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(f"HTTP {status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    @property
    def repeat_limit(self) -> bool:
        """True when Ollama aborted a degenerate token loop."""
        return "token repeat limit reached" in self.detail.lower()


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp with a ``Z`` suffix."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_json(path: Path, what: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise BenchmarkError(f"cannot read {what} at {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise BenchmarkError(f"{what} at {path} is not valid JSON: {exc}") from exc


def write_json_atomic(path: Path, payload: Any) -> None:
    """Write indented JSON to ``path`` atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    """Append one JSON line and flush it to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


class OllamaClient:
    """Minimal Ollama HTTP client with a chat timeout and control timeout."""

    def __init__(
        self,
        base_url: str,
        timeout_seconds: float = 600,
        control_timeout_seconds: float = CONTROL_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.control_timeout_seconds = control_timeout_seconds
        self.session = requests.Session()

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        try:
            response = self.session.request(
                method,
                self.base_url + path,
                json=payload,
                timeout=timeout if timeout is not None else self.control_timeout_seconds,
            )
        except requests.RequestException as exc:
            raise BenchmarkError(f"{method} {path} failed: {exc}") from exc

        if response.status_code >= 400:
            detail = ""
            try:
                body = response.json()
                if isinstance(body, dict):
                    detail = str(body.get("error") or "")
            except ValueError:
                detail = response.text.strip()[:500]
            raise OllamaHTTPError(
                response.status_code, detail or response.reason or "unknown error"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise BenchmarkError(f"{method} {path} returned invalid JSON: {exc}") from exc

    def version(self) -> dict[str, Any]:
        return self._request("GET", "/api/version")

    def tags(self) -> dict[str, Any]:
        return self._request("GET", "/api/tags")

    def show(self, model: str) -> dict[str, Any]:
        return self._request("POST", "/api/show", payload={"model": model})

    def ps(self) -> dict[str, Any]:
        """Return the models currently resident in the Ollama server."""
        return self._request("GET", "/api/ps")

    def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        options: dict[str, Any],
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/chat",
            payload={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": options,
            },
            timeout=self.timeout_seconds,
        )

    def unload(self, model: str) -> None:
        """Best-effort unload of a model; failures are not fatal."""
        try:
            self._request(
                "POST",
                "/api/generate",
                payload={"model": model, "keep_alive": 0},
            )
        except BenchmarkError:
            pass


def chat_with_retries(
    client: OllamaClient,
    model: str,
    messages: list[dict[str, str]],
    options: dict[str, Any],
    *,
    retries: int,
    retry_delay: float,
) -> dict[str, Any]:
    """Call ``/api/chat`` up to ``retries`` times under identical settings."""
    last_error: BenchmarkError | None = None
    for attempt in range(1, retries + 1):
        try:
            return client.chat(model, messages, options)
        except OllamaHTTPError as exc:
            if exc.repeat_limit:
                raise
            last_error = exc
            if attempt < retries:
                time.sleep(retry_delay * attempt)
        except BenchmarkError as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(retry_delay * attempt)
    assert last_error is not None
    raise last_error


def resident_runtime(ps_payload: dict[str, Any], model: str) -> dict[str, Any] | None:
    """Return the ``/api/ps`` entry for ``model`` if it is resident."""
    entries = ps_payload.get("models")
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("name") == model or entry.get("model") == model:
            return entry
    return None


def require_full_gpu(model: str, runtime: dict[str, Any] | None) -> None:
    """Fail loudly if Ollama placed any part of the model on the CPU."""
    if runtime is None:
        return
    size = runtime.get("size")
    size_vram = runtime.get("size_vram")
    if isinstance(size, int) and isinstance(size_vram, int) and size_vram < size:
        raise BenchmarkError(
            f"{model} is not fully on the GPU: "
            f"{size_vram / size:.1%} of {size} bytes are in VRAM"
        )


def load_config(path: Path) -> dict[str, Any]:
    config = read_json(path, "config")
    if not isinstance(config, dict):
        raise BenchmarkError("config must be a JSON object")
    required = ("models", "base_url", "system", "options", "timeout_seconds")
    missing = [key for key in required if key not in config]
    if missing:
        raise BenchmarkError(f"config is missing keys: {', '.join(missing)}")
    models = config["models"]
    if (
        not isinstance(models, list)
        or not models
        or not all(isinstance(model, str) and model for model in models)
    ):
        raise BenchmarkError("config.models must be a non-empty list of tags")
    if not isinstance(config["options"], dict):
        raise BenchmarkError("config.options must be an object")
    if not isinstance(config["system"], str) or not config["system"].strip():
        raise BenchmarkError("config.system must be a non-empty string")
    return config


def load_questions(path: Path) -> list[dict[str, Any]]:
    payload = read_json(path, "questions")
    if not isinstance(payload, dict) or "questions" not in payload:
        raise BenchmarkError("questions file must be an object with a 'questions' list")
    questions = payload["questions"]
    if not isinstance(questions, list) or not questions:
        raise BenchmarkError("questions must be a non-empty list")

    seen: set[int] = set()
    for question in questions:
        if not isinstance(question, dict):
            raise BenchmarkError("each question must be an object")
        question_id = question.get("question_id")
        if not isinstance(question_id, int):
            raise BenchmarkError("question_id must be an integer")
        if question_id in seen:
            raise BenchmarkError(f"duplicate question_id {question_id}")
        seen.add(question_id)

        turns = question.get("turns")
        if not isinstance(turns, list) or len(turns) != 2:
            raise BenchmarkError(f"question {question_id} must have exactly 2 turns")
        for expected_turn, turn in enumerate(turns, start=1):
            if not isinstance(turn, dict) or turn.get("turn") != expected_turn:
                raise BenchmarkError(
                    f"question {question_id} turns must be numbered 1 and 2"
                )
            prompt = turn.get("question")
            if not isinstance(prompt, str) or not prompt.strip():
                raise BenchmarkError(f"question {question_id} turn {expected_turn} is empty")
    return questions


def build_messages(
    system: str, history: list[dict[str, str]], prompt: str
) -> list[dict[str, str]]:
    """Build the exact message list for one request.

    Only role/content messages are created here; the answer key is never read.
    """
    return [
        {"role": "system", "content": system},
        *history,
        {"role": "user", "content": prompt},
    ]


def response_key(
    run_id: str, model_digest: str, question_id: int, turn: int
) -> tuple[str, str, int, int]:
    return (run_id, model_digest, question_id, turn)


def load_responses(path: Path) -> dict[tuple[str, str, int, int], dict[str, Any]]:
    """Load the append-only response log and index it by contract key."""
    responses: dict[tuple[str, str, int, int], dict[str, Any]] = {}
    if not path.exists():
        return responses

    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise BenchmarkError(
                    f"{path} line {line_number} is not valid JSON: {exc}"
                ) from exc
            try:
                key = response_key(
                    record["run_id"],
                    record["model_digest"],
                    record["question_id"],
                    record["turn"],
                )
            except KeyError as exc:
                raise BenchmarkError(
                    f"{path} line {line_number} is missing {exc.args[0]!r}"
                ) from exc
            if key in responses:
                raise BenchmarkError(f"{path} contains a duplicate response key {key}")
            responses[key] = record
    return responses


def validate_existing_run(
    responses: dict[tuple[str, str, int, int], dict[str, Any]],
    *,
    run_id: str,
    options: dict[str, Any],
    system: str,
    model_digests: dict[str, str],
) -> None:
    """Refuse to resume a run that was started with different settings."""
    for record in responses.values():
        if record.get("run_id") != run_id:
            continue
        if record.get("options") != options:
            raise BenchmarkError(
                f"run {run_id} already has responses with different options; "
                "use a new --run-id"
            )
        messages = record.get("messages_sent")
        if (
            not isinstance(messages, list)
            or not messages
            or messages[0].get("content") != system
        ):
            raise BenchmarkError(
                f"run {run_id} already has responses with a different system message; "
                "use a new --run-id"
            )
        model = record.get("model")
        current_digest = model_digests.get(model)
        if current_digest is not None and record.get("model_digest") != current_digest:
            raise BenchmarkError(
                f"model {model} was re-pulled since run {run_id} "
                f"({record.get('model_digest', 'unknown')[:12]} -> "
                f"{current_digest[:12]}); use a new --run-id"
            )


def run_command(argv: list[str]) -> dict[str, Any]:
    """Run a host-inspection command and capture its output."""
    try:
        completed = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"command": argv, "error": str(exc)}
    return {
        "command": argv,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }


def os_pretty_name() -> str | None:
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        return None
    return None


def cpu_model() -> str | None:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        return None
    return None


def memory_total_bytes() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                kib = int(line.split()[1])
                return kib * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def capture_environment(
    *,
    run_id: str,
    config: dict[str, Any],
    config_path: Path,
    data_path: Path,
    tags_payload: dict[str, Any],
    shows: dict[str, dict[str, Any]],
    models: list[str],
    client: OllamaClient,
) -> dict[str, Any]:
    """Collect host, runtime and model metadata for one run."""
    tags = {
        entry.get("name"): entry
        for entry in tags_payload.get("models", [])
        if entry.get("name")
    }
    model_records = []
    for tag in models:
        entry = tags.get(tag, {})
        show = shows.get(tag, {})
        model_records.append(
            {
                "tag": tag,
                "digest": entry.get("digest"),
                "size_bytes": entry.get("size"),
                "details": entry.get("details"),
                "show": {
                    "details": show.get("details"),
                    "capabilities": show.get("capabilities"),
                    "template": show.get("template"),
                    "system": show.get("system"),
                    "error": show.get("error"),
                },
            }
        )

    return {
        "run_id": run_id,
        "captured_at": utc_now(),
        "config": {
            "path": str(config_path),
            "sha256": sha256_file(config_path),
            "values": config,
        },
        "data": {
            "path": str(data_path),
            "sha256": sha256_file(data_path),
        },
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "requests": requests.__version__,
        },
        "host": {
            "os": os_pretty_name(),
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "cpu": cpu_model(),
            "logical_cpus": os.cpu_count(),
            "memory_total_bytes": memory_total_bytes(),
        },
        "gpu": run_command(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,memory.free,driver_version",
                "--format=csv,noheader",
            ]
        ),
        "ollama": {
            "api_version": client.version().get("version"),
            "cli": run_command(["ollama", "--version"]),
        },
        "models": model_records,
        "notes": "num_gpu=99 pins every layer to the GPU; one model loaded at a time.",
    }


def build_response_record(
    *,
    run_id: str,
    model: str,
    model_digest: str,
    question_id: int,
    turn: int,
    prompt: str,
    messages_sent: list[dict[str, str]],
    answer: str,
    options: dict[str, Any],
    raw: dict[str, Any],
    wall_ms: float,
) -> dict[str, Any]:
    def ns_to_ms(value: Any) -> float | None:
        if isinstance(value, (int, float)):
            return round(value / 1_000_000, 3)
        return None

    return {
        "run_id": run_id,
        "model": model,
        "model_digest": model_digest,
        "question_id": question_id,
        "turn": turn,
        "timestamp": utc_now(),
        "prompt": prompt,
        "messages_sent": messages_sent,
        "answer": answer,
        "options": options,
        "done_reason": raw.get("done_reason"),
        "token_counts": {
            "prompt": raw.get("prompt_eval_count"),
            "completion": raw.get("eval_count"),
            "prompt_cached": raw.get("prompt_eval_cached_count"),
        },
        "durations_ms": {
            "wall": round(wall_ms, 3),
            "total": ns_to_ms(raw.get("total_duration")),
            "load": ns_to_ms(raw.get("load_duration")),
            "prompt_eval": ns_to_ms(raw.get("prompt_eval_duration")),
            "eval": ns_to_ms(raw.get("eval_duration")),
        },
        "status": "ok",
        "api": raw,
    }


def run_question(
    *,
    run_id: str,
    model: str,
    model_digest: str,
    question: dict[str, Any],
    config: dict[str, Any],
    client: OllamaClient,
    responses: dict[tuple[str, str, int, int], dict[str, Any]],
    raw_path: Path,
    failures_path: Path,
    retries: int,
    retry_delay: float,
) -> int:
    """Run or resume one conversation. Returns the number of failed turns."""
    question_id = question["question_id"]
    system = config["system"]
    options = config["options"]
    history: list[dict[str, str]] = []
    failures = 0

    first_key = response_key(run_id, model_digest, question_id, 1)
    second_key = response_key(run_id, model_digest, question_id, 2)
    if second_key in responses and first_key not in responses:
        raise BenchmarkError(
            f"question {question_id} has a turn-2 response but no turn-1 response"
        )

    for turn in question["turns"]:
        turn_number = turn["turn"]
        prompt = turn["question"]
        key = response_key(run_id, model_digest, question_id, turn_number)
        existing = responses.get(key)
        if existing is not None:
            history.append({"role": "user", "content": prompt})
            history.append({"role": "assistant", "content": existing["answer"]})
            continue

        messages = build_messages(system, history, prompt)
        started = time.perf_counter()
        try:
            raw = chat_with_retries(
                client,
                model,
                messages,
                options,
                retries=retries,
                retry_delay=retry_delay,
            )
            message = raw.get("message")
            if not isinstance(message, dict):
                raise BenchmarkError(
                    f"{model} question {question_id} turn {turn_number} "
                    "returned no message object"
                )
            answer = message.get("content")
            if not isinstance(answer, str):
                raise BenchmarkError(
                    f"{model} question {question_id} turn {turn_number} "
                    "returned a non-string answer"
                )
        except OllamaHTTPError as exc:
            wall_ms = (time.perf_counter() - started) * 1000
            if not exc.repeat_limit:
                append_jsonl(
                    failures_path,
                    {
                        "run_id": run_id,
                        "model": model,
                        "model_digest": model_digest,
                        "question_id": question_id,
                        "turn": turn_number,
                        "timestamp": utc_now(),
                        "attempts": retries,
                        "error": str(exc),
                    },
                )
                failures += 1
                break

            # Ollama aborts runaway token loops with HTTP 500. The model produced
            # no valid final answer, so record an explicit aborted turn and keep
            # the denominator complete. Grading scores it as incorrect.
            record = build_response_record(
                run_id=run_id,
                model=model,
                model_digest=model_digest,
                question_id=question_id,
                turn=turn_number,
                prompt=prompt,
                messages_sent=messages,
                answer="",
                options=options,
                raw={
                    "done": False,
                    "done_reason": "repeat_limit",
                    "error": exc.detail,
                },
                wall_ms=wall_ms,
            )
            record["status"] = "aborted"
            record["error"] = {
                "type": "repeat_limit",
                "status": exc.status_code,
                "message": exc.detail,
            }
            append_jsonl(raw_path, record)
            responses[key] = record
            history.append({"role": "user", "content": prompt})
            history.append({"role": "assistant", "content": ""})
            continue
        except BenchmarkError as exc:
            append_jsonl(
                failures_path,
                {
                    "run_id": run_id,
                    "model": model,
                    "model_digest": model_digest,
                    "question_id": question_id,
                    "turn": turn_number,
                    "timestamp": utc_now(),
                    "attempts": retries,
                    "error": str(exc),
                },
            )
            failures += 1
            break

        wall_ms = (time.perf_counter() - started) * 1000
        record = build_response_record(
            run_id=run_id,
            model=model,
            model_digest=model_digest,
            question_id=question_id,
            turn=turn_number,
            prompt=prompt,
            messages_sent=messages,
            answer=answer,
            options=options,
            raw=raw,
            wall_ms=wall_ms,
        )
        append_jsonl(raw_path, record)
        responses[key] = record
        history.append({"role": "user", "content": prompt})
        history.append({"role": "assistant", "content": answer})

    return failures


def execute_run(
    *,
    config: dict[str, Any],
    config_path: Path,
    questions: list[dict[str, Any]],
    data_path: Path,
    client: OllamaClient,
    results_dir: Path,
    run_id: str,
    selected_models: list[str] | None,
    limit: int | None,
    retries: int,
    retry_delay: float,
) -> dict[str, Any]:
    """Execute or resume a run and return per-model response counts."""
    if not run_id.strip():
        raise BenchmarkError("run id must not be empty")
    if limit is not None:
        if limit < 1:
            raise BenchmarkError("--limit must be at least 1")
        questions = questions[:limit]
    if not questions:
        raise BenchmarkError("no questions selected")

    models = list(selected_models) if selected_models else list(config["models"])
    unknown = [model for model in models if model not in config["models"]]
    if unknown:
        raise BenchmarkError(
            "models not in config: " + ", ".join(unknown)
        )
    if not models:
        raise BenchmarkError("no models selected")

    tags_payload = client.tags()
    tag_entries: dict[str, dict[str, Any]] = {}
    for entry in tags_payload.get("models", []):
        for name in (entry.get("name"), entry.get("model")):
            if name:
                tag_entries[name] = entry

    missing_models = [model for model in models if model not in tag_entries]
    if missing_models:
        available = ", ".join(sorted(tag_entries)) or "none"
        raise BenchmarkError(
            "models are not pulled: "
            + ", ".join(missing_models)
            + f" (available: {available})"
        )
    model_digests = {model: tag_entries[model]["digest"] for model in models}

    shows: dict[str, dict[str, Any]] = {}
    for model in models:
        try:
            shows[model] = client.show(model)
        except BenchmarkError as exc:
            shows[model] = {"error": str(exc)}

    results_dir.mkdir(parents=True, exist_ok=True)
    raw_path = results_dir / "raw_responses.jsonl"
    failures_path = results_dir / "failures.jsonl"
    environment_path = results_dir / "environment.json"

    responses = load_responses(raw_path)
    validate_existing_run(
        responses,
        run_id=run_id,
        options=config["options"],
        system=config["system"],
        model_digests=model_digests,
    )

    environment = capture_environment(
        run_id=run_id,
        config=config,
        config_path=config_path,
        data_path=data_path,
        tags_payload=tags_payload,
        shows=shows,
        models=models,
        client=client,
    )
    environments = {}
    if environment_path.exists():
        existing_environment = read_json(environment_path, "environment")
        if isinstance(existing_environment, dict):
            environments = existing_environment
    previous = environments.get(run_id)
    if isinstance(previous, dict):
        merged_models = {
            record["tag"]: record
            for record in previous.get("models", [])
            if isinstance(record, dict) and record.get("tag")
        }
        for record in environment["models"]:
            merged_models[record["tag"]] = record
        environment["models"] = list(merged_models.values())
        if "captured_at" in previous:
            environment["captured_at"] = previous["captured_at"]
        environment["updated_at"] = utc_now()

    runtime_by_model: dict[str, dict[str, Any]] = {}
    if isinstance(previous, dict) and isinstance(previous.get("runtime"), dict):
        runtime_by_model.update(previous["runtime"])
    environment["runtime"] = runtime_by_model
    environments[run_id] = environment
    write_json_atomic(environment_path, environments)

    expected_per_model = len(questions) * 2
    print(f"run id: {run_id}")
    print(
        f"models: {len(models)} | questions: {len(questions)} "
        f"({expected_per_model} turns per model) | results: {results_dir}"
    )

    total_failures = 0
    current_model: str | None = None
    try:
        for model in models:
            current_model = model
            digest = model_digests[model]
            print(f"\n=== {model} ({digest[:12]}) ===")
            client.unload(model)
            model_start_count = len(responses)
            for index, question in enumerate(questions, start=1):
                before = len(responses)
                failures = run_question(
                    run_id=run_id,
                    model=model,
                    model_digest=digest,
                    question=question,
                    config=config,
                    client=client,
                    responses=responses,
                    raw_path=raw_path,
                    failures_path=failures_path,
                    retries=retries,
                    retry_delay=retry_delay,
                )
                total_failures += failures
                new_records = len(responses) - before
                question_id = question["question_id"]
                if failures:
                    print(
                        f"  [{index:2d}/{len(questions)}] {question_id}: "
                        f"FAILED (see failures.jsonl)"
                    )
                else:
                    print(
                        f"  [{index:2d}/{len(questions)}] {question_id}: "
                        f"{new_records}/2 new, "
                        f"{2 - new_records} already present"
                    )

            if len(responses) > model_start_count:
                try:
                    ps_payload = client.ps()
                except BenchmarkError as exc:
                    ps_payload = {"models": [], "error": str(exc)}
                runtime = resident_runtime(ps_payload, model)
                runtime_by_model[model] = runtime or {
                    "error": "model was not resident after its questions",
                    "ps": ps_payload,
                }
                environment["runtime"] = runtime_by_model
                environment["updated_at"] = utc_now()
                environments[run_id] = environment
                write_json_atomic(environment_path, environments)
                require_full_gpu(model, runtime)

            client.unload(model)
            current_model = None
    finally:
        if current_model is not None:
            client.unload(current_model)

    counts: dict[str, dict[str, int]] = {}
    complete = True
    for model in models:
        digest = model_digests[model]
        present = 0
        aborted = 0
        for question in questions:
            for turn in question["turns"]:
                record = responses.get(
                    response_key(
                        run_id, digest, question["question_id"], turn["turn"]
                    )
                )
                if record is None:
                    continue
                present += 1
                if record.get("status") == "aborted":
                    aborted += 1
        missing = expected_per_model - present
        counts[model] = {
            "present": present,
            "expected": expected_per_model,
            "aborted": aborted,
            "missing": missing,
        }
        if missing:
            complete = False

    print("\n=== summary ===")
    for model, count in counts.items():
        suffix = f", {count['aborted']} aborted" if count["aborted"] else ""
        print(
            f"{model}: {count['present']}/{count['expected']} responses"
            f"{suffix}, {count['missing']} missing"
        )
    print(
        f"failures this invocation: {total_failures} | "
        f"{'complete' if complete else 'incomplete'}"
    )
    return {
        "run_id": run_id,
        "counts": counts,
        "complete": complete,
        "failures": total_failures,
        "aborted": sum(count["aborted"] for count in counts.values()),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the MT-Bench math questions against every configured model."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"run configuration (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help=f"questions and answer key (default: {DEFAULT_DATA})",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
        help=f"output directory (default: {DEFAULT_RESULTS_DIR})",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="run identifier for resume (default: timestamped math-...)",
    )
    parser.add_argument(
        "--model",
        action="append",
        dest="models",
        default=None,
        help="restrict the run to this model tag; repeat for several",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="debug: only run the first N questions",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="attempts per chat request (default: 3)",
    )
    parser.add_argument(
        "--retry-delay",
        type=float,
        default=5.0,
        help="base seconds between attempts, multiplied by the attempt number",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.retries < 1:
        print("run_benchmark: error: --retries must be at least 1", file=sys.stderr)
        return 2
    if args.limit is not None and args.limit < 1:
        print("run_benchmark: error: --limit must be at least 1", file=sys.stderr)
        return 2
    if args.retry_delay < 0:
        print("run_benchmark: error: --retry-delay must not be negative", file=sys.stderr)
        return 2

    try:
        config = load_config(args.config)
        questions = load_questions(args.data)
        client = OllamaClient(
            config["base_url"],
            timeout_seconds=float(config["timeout_seconds"]),
        )
        run_id = args.run_id or datetime.now(timezone.utc).strftime(
            "math-%Y%m%dT%H%M%SZ"
        )
        summary = execute_run(
            config=config,
            config_path=args.config,
            questions=questions,
            data_path=args.data,
            client=client,
            results_dir=args.results_dir,
            run_id=run_id,
            selected_models=args.models,
            limit=args.limit,
            retries=args.retries,
            retry_delay=args.retry_delay,
        )
    except BenchmarkError as exc:
        print(f"run_benchmark: error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("run_benchmark: interrupted", file=sys.stderr)
        return 130

    return 0 if summary["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
