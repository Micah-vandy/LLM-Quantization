"""Tests for the benchmark runner: history, resume, failures and guards.

Ollama and the host commands are faked; no network or GPU work happens.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import run_benchmark as rb

MODEL = "fake:model"
DIGEST = "a" * 64
MODELS = [
    {
        "name": MODEL,
        "model": MODEL,
        "digest": DIGEST,
        "size": 123,
        "details": {"family": "fake", "quantization_level": "FAKE"},
    }
]

CONFIG = {
    "models": [MODEL],
    "base_url": "http://localhost:11434",
    "system": "Solve the mathematical problem and clearly state your final answer.",
    "options": {
        "temperature": 0,
        "seed": 42,
        "num_ctx": 8192,
        "num_predict": 4096,
        "num_gpu": 99,
    },
    "timeout_seconds": 600,
}

QUESTIONS = [
    {
        "question_id": 111,
        "topic": "T",
        "turns": [
            {
                "turn": 1,
                "question": "Q111-1",
                "answer": "ANSWER-SENTINEL-111-1",
                "accepted_forms": ["ANSWER-SENTINEL-111-1"],
                "notes": "",
            },
            {
                "turn": 2,
                "question": "Q111-2",
                "answer": "ANSWER-SENTINEL-111-2",
                "accepted_forms": ["ANSWER-SENTINEL-111-2"],
                "notes": "",
            },
        ],
    },
    {
        "question_id": 112,
        "topic": "T",
        "turns": [
            {
                "turn": 1,
                "question": "Q112-1",
                "answer": "ANSWER-SENTINEL-112-1",
                "accepted_forms": ["ANSWER-SENTINEL-112-1"],
                "notes": "",
            },
            {
                "turn": 2,
                "question": "Q112-2",
                "answer": "ANSWER-SENTINEL-112-2",
                "accepted_forms": ["ANSWER-SENTINEL-112-2"],
                "notes": "",
            },
        ],
    },
]


class FakeClient:
    def __init__(
        self,
        models: list[dict] | None = None,
        fail_predicate=None,
        error_predicate=None,
        reply_factory=None,
        vram_ratio: float = 1.0,
    ) -> None:
        self._models = models if models is not None else MODELS
        self.fail_predicate = fail_predicate
        self.error_predicate = error_predicate
        self.reply_factory = reply_factory or (lambda count: f"reply-{count}")
        self.vram_ratio = vram_ratio
        self.calls: list[dict] = []
        self.unloaded: list[str] = []
        self.count = 0

    def version(self) -> dict:
        return {"version": "fake-0.1"}

    def tags(self) -> dict:
        return {"models": self._models}

    def show(self, model: str) -> dict:
        return {
            "details": {"family": "fake"},
            "capabilities": ["completion"],
            "template": "{{ .Prompt }}",
            "system": None,
        }

    def ps(self) -> dict:
        size = 100
        return {
            "models": [
                {
                    "name": MODEL,
                    "model": MODEL,
                    "size": size,
                    "size_vram": int(size * self.vram_ratio),
                    "context_length": 8192,
                    "digest": DIGEST,
                }
            ]
        }

    def chat(self, model: str, messages: list[dict], options: dict) -> dict:
        self.calls.append(
            {
                "model": model,
                "messages": [dict(message) for message in messages],
                "options": dict(options),
            }
        )
        if self.error_predicate:
            error = self.error_predicate(model, messages)
            if error is not None:
                raise error
        if self.fail_predicate and self.fail_predicate(model, messages):
            raise rb.BenchmarkError("simulated failure")
        self.count += 1
        return {
            "message": {"role": "assistant", "content": self.reply_factory(self.count)},
            "done_reason": "stop",
            "prompt_eval_count": 11,
            "eval_count": 7,
            "prompt_eval_cached_count": 0,
            "total_duration": 1_000_000_000,
            "load_duration": 500_000_000,
            "prompt_eval_duration": 100_000_000,
            "eval_duration": 400_000_000,
        }

    def unload(self, model: str) -> None:
        self.unloaded.append(model)


def write_inputs(
    tmp_path: Path,
    *,
    config: dict | None = None,
    questions: list[dict] | None = None,
) -> tuple[Path, Path]:
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config or CONFIG), encoding="utf-8")
    data_path = tmp_path / "math_questions.json"
    data_path.write_text(
        json.dumps({"questions": questions or QUESTIONS}), encoding="utf-8"
    )
    return config_path, data_path


def stub_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        rb,
        "run_command",
        lambda argv: {
            "command": argv,
            "returncode": 0,
            "stdout": "stub",
            "stderr": "",
        },
    )


def run(
    tmp_path: Path,
    client: FakeClient,
    monkeypatch: pytest.MonkeyPatch,
    *,
    run_id: str = "test-run",
    config: dict | None = None,
    selected_models: list[str] | None = None,
    duration_retries: int = 1,
) -> tuple[dict, Path]:
    stub_commands(monkeypatch)
    config_path, data_path = write_inputs(tmp_path, config=config)
    results_dir = tmp_path / "results"
    summary = rb.execute_run(
        config=config or CONFIG,
        config_path=config_path,
        questions=QUESTIONS,
        data_path=data_path,
        client=client,
        results_dir=results_dir,
        run_id=run_id,
        selected_models=selected_models,
        limit=None,
        retries=duration_retries,
        retry_delay=0,
    )
    return summary, results_dir


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_full_run_writes_four_records_with_real_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FakeClient()
    summary, results_dir = run(tmp_path, client, monkeypatch)

    records = read_jsonl(results_dir / "raw_responses.jsonl")
    assert summary["complete"] is True
    assert len(records) == 4
    assert all(record["status"] == "ok" for record in records)
    assert len({(r["run_id"], r["model_digest"], r["question_id"], r["turn"]) for r in records}) == 4

    turn_two = next(
        record for record in records if record["question_id"] == 111 and record["turn"] == 2
    )
    assert [message["role"] for message in turn_two["messages_sent"]] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert turn_two["messages_sent"][1]["content"] == "Q111-1"
    assert turn_two["messages_sent"][2]["content"] == "reply-1"
    assert turn_two["messages_sent"][3]["content"] == "Q111-2"

    for call in client.calls:
        dumped = json.dumps(call["messages"])
        assert "ANSWER-SENTINEL" not in dumped

    assert client.unloaded == [MODEL, MODEL]


def test_environment_is_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FakeClient()
    summary, results_dir = run(tmp_path, client, monkeypatch)

    environments = json.loads((results_dir / "environment.json").read_text())
    environment = environments[summary["run_id"]]
    assert environment["ollama"]["api_version"] == "fake-0.1"
    assert environment["models"][0]["digest"] == DIGEST
    assert environment["config"]["values"]["options"]["num_gpu"] == 99
    assert environment["host"]["logical_cpus"] is not None
    assert len(environment["data"]["sha256"]) == 64
    runtime = environment["runtime"][MODEL]
    assert runtime["size"] == runtime["size_vram"] == 100
    assert runtime["context_length"] == 8192


def test_rerun_same_run_id_is_a_noop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FakeClient()
    run(tmp_path, client, monkeypatch)
    calls_after_first = len(client.calls)

    second_client = FakeClient()
    summary, results_dir = run(tmp_path, second_client, monkeypatch)

    assert summary["complete"] is True
    assert second_client.calls == []
    assert len(read_jsonl(results_dir / "raw_responses.jsonl")) == 4
    assert calls_after_first == 4


def test_resume_after_failed_turn_two_uses_saved_turn_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    failing = FakeClient(
        fail_predicate=lambda model, messages: messages[-1]["content"] == "Q111-2"
    )
    summary, results_dir = run(tmp_path, failing, monkeypatch)

    assert summary["complete"] is False
    assert summary["failures"] == 1
    assert summary["counts"][MODEL]["missing"] == 1
    failures = read_jsonl(results_dir / "failures.jsonl")
    assert len(failures) == 1
    assert failures[0]["question_id"] == 111
    assert failures[0]["turn"] == 2

    resume_client = FakeClient()
    summary, results_dir = run(tmp_path, resume_client, monkeypatch)

    assert summary["complete"] is True
    assert len(resume_client.calls) == 1
    messages = resume_client.calls[0]["messages"]
    assert [message["role"] for message in messages] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert messages[1]["content"] == "Q111-1"
    assert messages[2]["content"] == "reply-1"
    assert messages[3]["content"] == "Q111-2"
    assert len(read_jsonl(results_dir / "raw_responses.jsonl")) == 4


def test_turn_one_failure_is_logged_and_resumable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    failing = FakeClient(
        fail_predicate=lambda model, messages: messages[-1]["content"] == "Q111-1"
    )
    summary, results_dir = run(tmp_path, failing, monkeypatch)

    assert summary["counts"][MODEL]["present"] == 2
    assert summary["counts"][MODEL]["missing"] == 2
    failures = read_jsonl(results_dir / "failures.jsonl")
    assert len(failures) == 1
    assert failures[0]["question_id"] == 111
    assert failures[0]["turn"] == 1

    resume_client = FakeClient()
    summary, results_dir = run(tmp_path, resume_client, monkeypatch)

    assert summary["complete"] is True
    assert len(resume_client.calls) == 2
    assert len(read_jsonl(results_dir / "raw_responses.jsonl")) == 4


def test_repeat_limit_aborts_are_recorded_as_aborted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def repeat_limit(model: str, messages: list[dict]):
        if messages[-1]["content"].startswith("Q111"):
            return rb.OllamaHTTPError(
                500, "prediction aborted, token repeat limit reached"
            )
        return None

    client = FakeClient(error_predicate=repeat_limit)
    summary, results_dir = run(tmp_path, client, monkeypatch, duration_retries=3)

    assert summary["complete"] is True
    assert summary["aborted"] == 2
    assert summary["counts"][MODEL]["present"] == 4
    assert summary["counts"][MODEL]["aborted"] == 2
    assert len(client.calls) == 4  # repeat-limit aborts are not retried

    records = read_jsonl(results_dir / "raw_responses.jsonl")
    q111 = [record for record in records if record["question_id"] == 111]
    assert [record["status"] for record in q111] == ["aborted", "aborted"]
    assert all(record["answer"] == "" for record in q111)
    assert q111[0]["done_reason"] == "repeat_limit"
    assert q111[0]["api"]["error"] == "prediction aborted, token repeat limit reached"
    assert q111[1]["messages_sent"][2] == {"role": "assistant", "content": ""}
    assert all(
        record["status"] == "ok"
        for record in records
        if record["question_id"] == 112
    )


def test_environment_merges_models_across_subset_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    second_model = "fake:model2"
    second_digest = "c" * 64
    both_models = MODELS + [
        {
            "name": second_model,
            "model": second_model,
            "digest": second_digest,
            "size": 456,
            "details": {"family": "fake", "quantization_level": "FAKE2"},
        }
    ]
    two_model_config = {**CONFIG, "models": [MODEL, second_model]}

    summary, results_dir = run(
        tmp_path,
        FakeClient(models=both_models),
        monkeypatch,
        config=two_model_config,
        selected_models=[MODEL],
    )
    assert summary["complete"] is True

    summary, results_dir = run(
        tmp_path,
        FakeClient(models=both_models),
        monkeypatch,
        config=two_model_config,
        selected_models=[second_model],
    )
    assert summary["complete"] is True

    environments = json.loads((results_dir / "environment.json").read_text())
    environment = environments[summary["run_id"]]
    tags = [record["tag"] for record in environment["models"]]
    assert tags == [MODEL, second_model]
    assert environment["updated_at"]


def test_gpu_split_aborts_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(rb.BenchmarkError, match="not fully on the GPU"):
        run(tmp_path, FakeClient(vram_ratio=0.5), monkeypatch)

    environment = json.loads((tmp_path / "results" / "environment.json").read_text())
    runtime = environment["test-run"]["runtime"][MODEL]
    assert runtime["size_vram"] == 50
    assert runtime["size"] == 100


def test_rejects_digest_change_within_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run(tmp_path, FakeClient(), monkeypatch)

    new_digest = "b" * 64
    changed_models = [
        {**MODELS[0], "digest": new_digest},
    ]
    with pytest.raises(rb.BenchmarkError, match="re-pulled"):
        run(
            tmp_path,
            FakeClient(models=changed_models),
            monkeypatch,
        )


def test_rejects_options_change_within_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run(tmp_path, FakeClient(), monkeypatch)

    changed_config = json.loads(json.dumps(CONFIG))
    changed_config["options"]["temperature"] = 1
    with pytest.raises(rb.BenchmarkError, match="different options"):
        run(
            tmp_path,
            FakeClient(),
            monkeypatch,
            config=changed_config,
        )


def test_rejects_missing_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(rb.BenchmarkError, match="not pulled"):
        run(tmp_path, FakeClient(models=[]), monkeypatch)


def test_build_messages_places_system_first() -> None:
    messages = rb.build_messages("SYS", [], "PROMPT")
    assert messages == [
        {"role": "system", "content": "SYS"},
        {"role": "user", "content": "PROMPT"},
    ]


def test_load_questions_rejects_bad_turns(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    bad = [
        {
            "question_id": 111,
            "turns": [
                {"turn": 1, "question": "one"},
                {"turn": 3, "question": "two"},
            ],
        }
    ]
    path.write_text(json.dumps({"questions": bad}), encoding="utf-8")

    with pytest.raises(rb.BenchmarkError, match="numbered 1 and 2"):
        rb.load_questions(path)


def test_load_questions_rejects_duplicate_ids(tmp_path: Path) -> None:
    path = tmp_path / "dupe.json"
    path.write_text(
        json.dumps({"questions": [QUESTIONS[0], QUESTIONS[0]]}), encoding="utf-8"
    )

    with pytest.raises(rb.BenchmarkError, match="duplicate question_id"):
        rb.load_questions(path)
