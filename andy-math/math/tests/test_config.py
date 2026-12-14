"""Sanity checks for the frozen run configuration.

These tests pin the protocol constants that every phase depends on. If a test
fails, either the config drifted or the protocol changed on purpose; update
DESIGN.md and AGENTS.md together with the config.
"""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.json"

EXPECTED_MODELS = [
    "qwen2.5:3b-instruct-fp16",
    "qwen2.5:3b-instruct-q8_0",
    "qwen2.5:3b-instruct-q6_K",
    "qwen2.5:3b-instruct-q4_K_M",
    "qwen2.5:3b-instruct-q2_K",
]

EXPECTED_OPTIONS = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 8192,
    "num_predict": 4096,
    "num_gpu": 99,
}


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def test_models_match_design() -> None:
    assert load_config()["models"] == EXPECTED_MODELS


def test_models_are_unique() -> None:
    models = load_config()["models"]
    assert len(models) == len(set(models)) == 5


def test_sampling_options_match_design() -> None:
    assert load_config()["options"] == EXPECTED_OPTIONS


def test_endpoint_and_timeout() -> None:
    config = load_config()
    assert config["base_url"] == "http://localhost:11434"
    assert config["timeout_seconds"] == 600


def test_dataset_scope() -> None:
    config = load_config()
    assert config["category"] == "math"


def test_system_message_is_frozen() -> None:
    assert load_config()["system"] == (
        "Solve the mathematical problem and clearly state your final answer."
    )
