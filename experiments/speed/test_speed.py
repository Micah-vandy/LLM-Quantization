"""Software tests with synthetic responses; never model-performance evidence."""
import contextlib
import csv
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import analyze
import benchmark as bench

REPEAT_ERROR = (500, "prediction aborted, token repeat limit reached")


def fixtures():
    models = {"conditions": [
        {"condition": "FP16", "ollama_model": "test:fp16", "quantization": "F16", "expected_digest": "sha256:aaa"},
        {"condition": "Q4", "ollama_model": "test:q4", "quantization": "Q4_K_M", "expected_digest": "sha256:bbb"}]}
    config = {"repetitions": 2, "warmup_requests_per_model_session": 1, "order_seed": 42,
              "options": {"num_predict": 256, "num_ctx": 2048, "temperature": 0, "seed": 42}}
    prompts = [{"question_id": n, "category": "coding" if n == 1 else "math", "prompt": f"Question {n}"} for n in range(1, 4)]
    return models, config, prompts


@contextlib.contextmanager
def server(zero_duration=False, cpu=False, wrong_digest=False, *, models=None, errors=None):
    models = models or fixtures()[0]
    mapping = {m["ollama_model"]: m for m in models["conditions"]}
    state = {"loaded": None, "chats": [], "unloads": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, value, status=200):
            raw = json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/api/version":
                self.reply({"version": "synthetic-test-server"})
            elif self.path == "/api/tags":
                self.reply({"models": [{"name": n, "digest": "WRONG" if wrong_digest else c["expected_digest"]} for n, c in mapping.items()]})
            elif self.path == "/api/ps":
                name = state["loaded"]
                self.reply({"models": [] if name is None else [{"name": name, "digest": mapping[name]["expected_digest"],
                    "size": 1000, "size_vram": 0 if cpu else 1000, "context_length": 2048}]})
            else:
                self.send_error(404)

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/api/show":
                self.reply({"template": "shared template", "system": "shared system", "parameters": "",
                    "details": {"family": "qwen2", "quantization_level": mapping[data["model"]]["quantization"], "parameter_size": "3.1B"},
                    "model_info": {"general.parameter_count": 3000000000}})
            elif self.path == "/api/chat":
                state["loaded"] = data["model"]
                state["chats"].append(data)
                if errors and data["options"]["num_predict"] == 256:
                    code = errors(data)
                    if code:
                        status, detail = code if isinstance(code, tuple) else (code, "simulated Ollama failure")
                        self.reply({"error": detail}, status)
                        return
                self.reply({"done": True, "message": {"role": "assistant", "content": "Synthetic test output"},
                    "eval_count": 100, "eval_duration": 0 if zero_duration else (2000000000 if data["model"] == "test:fp16" else 1000000000),
                    "prompt_eval_count": 20, "load_duration": 1000, "prompt_eval_duration": 1000000,
                    "total_duration": 2100000000, "done_reason": "stop"})
            elif self.path == "/api/generate":
                state["loaded"] = None
                state["unloads"] += 1
                self.reply({"done": True})
            else:
                self.send_error(404)

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield bench.Ollama(f"http://127.0.0.1:{http.server_port}"), state
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


class SpeedTests(unittest.TestCase):
    def test_q2_repeat_limits_finish_pilot_and_report_completion(self):
        models, config, prompts = bench.load_inputs(bench.ROOT / "configs/models.json",
            bench.ROOT / "configs/benchmark.json", 8, 1)
        models["conditions"].sort(key=lambda c: c["condition"] != "Q2")
        failed_prompts = {p["prompt"] for p in prompts if p["question_id"] in (101, 121, 131)}

        def repeat_failure(data):
            if data["model"] == models["conditions"][0]["ollama_model"] and data["messages"][0]["content"] in failed_prompts:
                return REPEAT_ERROR

        with tempfile.TemporaryDirectory() as tmp, server(models=models, errors=repeat_failure) as (client, state), \
                patch.object(bench, "hardware", return_value={}), patch.object(bench, "command", return_value=None), \
                patch.object(bench.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "run"
            bench.run(client, models, config, prompts, path)
            meta, rows, used, _, _, complete = analyze.validate_and_group(path, True)
            self.assertFalse(complete)
            self.assertEqual((len(rows), len(used), meta["completed_requests"]), (40, 25, 37))
            self.assertEqual((meta["repeat_limit_failures"], meta["server_errors"]), (3, 6))
            self.assertEqual([r["request_number"] for r in rows if r.get("failure_kind") == "token_repeat_limit"], [2, 7, 8])
            self.assertTrue(all(r["question_id"] not in (101, 121, 131) for r in used))
            self.assertIsNone(state["loaded"])
            meta["synthetic"] = True
            bench.write_json(path / "metadata.json", meta)
            summary = analyze.analyze(path, path / "analysis", True)
            self.assertEqual([r["prompts"] for r in summary], [5] * 5)
            with (path / "analysis/completion.csv").open() as stream:
                counts = list(csv.DictReader(stream))
            self.assertEqual([float(r["completion_fraction"]) for r in counts], [.625, 1, 1, 1, 1])
            self.assertEqual(counts[0]["repeat_limit_failures"], "3")

    def test_no_common_prompt_preserves_completion_report(self):
        with tempfile.TemporaryDirectory() as tmp, server(errors=lambda d: REPEAT_ERROR) as (client, _), \
                patch.object(bench, "hardware", return_value={}), patch.object(bench, "command", return_value=None), \
                patch.object(bench.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "run"
            bench.run(client, *fixtures(), path)
            self.assertEqual(analyze.analyze(path, path / "analysis", True), [])
            self.assertIn("No paired speed", (path / "analysis/report.md").read_text())
            self.assertTrue((path / "analysis/completion.csv").exists())
            self.assertFalse(list((path / "analysis").glob("*.png")))

    def test_pilot_request_34_recovers_after_http_500(self):
        models, config, prompts = bench.load_inputs(bench.ROOT / "configs/models.json",
            bench.ROOT / "configs/benchmark.json", 8, 1)
        calls = []

        def fail_once(data):
            calls.append(data)
            return 500 if len(calls) == 34 else None

        with tempfile.TemporaryDirectory() as tmp, server(models=models, errors=fail_once) as (client, state), \
                patch.object(bench, "hardware", return_value={}), patch.object(bench, "command"), \
                patch.object(bench.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            bench.command.return_value = None
            path = Path(tmp) / "run"
            bench.run(client, models, config, prompts, path)
            error = json.loads((path / "server_errors.jsonl").read_text(encoding="utf-8"))
            self.assertEqual((error["request_number"], error["condition"], error["question_id"]), (34, "Q2", 101))
            self.assertIn("simulated Ollama failure", error["error"])
            self.assertEqual(calls[33], calls[34])
            metadata, rows, used, _, _, complete = analyze.validate_and_group(path)
            self.assertTrue(complete)
            self.assertEqual((len(rows), len(used), len(calls)), (40, 40, 41))
            self.assertEqual(rows[33]["attempt"], 2)
            self.assertEqual(metadata["recovered_requests"], 1)
            self.assertEqual(state["unloads"], 6)
            self.assertEqual(len((path / "warmups.jsonl").read_text().splitlines()), 6)

    def test_repeated_http_500_keeps_paired_subset_and_logs_failures(self):
        def fail_one_prompt(data):
            if data["model"] == "test:q4" and data["messages"][0]["content"] == "Question 1":
                return 500

        with tempfile.TemporaryDirectory() as tmp, server(errors=fail_one_prompt) as (client, _), \
                patch.object(bench, "hardware", return_value={}), patch.object(bench, "command", return_value=None), \
                patch.object(bench.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "run"
            bench.run(client, *fixtures(), path)
            meta, rows, used, _, _, complete = analyze.validate_and_group(path, True)
            self.assertFalse(complete)
            self.assertEqual((meta["status"], meta["server_errors"], meta["failed_requests"]), ("partial", 4, 2))
            self.assertEqual((len(rows), len(used)), (12, 8))
            self.assertEqual({r["question_id"] for r in used}, {2, 3})

    def test_systemic_failures_stop_and_client_errors_are_not_retried(self):
        for code, attempts, recorded in [(500, 4, 2), (400, 1, 1)]:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as tmp, \
                    server(errors=lambda data: code) as (client, state), \
                    patch.object(bench, "hardware", return_value={}), patch.object(bench, "command", return_value=None), \
                    patch.object(bench.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
                path = Path(tmp) / "run"
                with self.assertRaisesRegex(RuntimeError, "simulated Ollama failure"):
                    bench.run(client, *fixtures(), path)
                meta = json.loads((path / "metadata.json").read_text())
                self.assertEqual(meta["status"], "failed")
                self.assertEqual(meta["failed_requests"], recorded)
                self.assertEqual(len([c for c in state["chats"] if c["options"]["num_predict"] == 256]), attempts)
                self.assertIsNone(state["loaded"])

    def test_windows_line_endings_preserve_prompt_identity(self):
        config = json.loads((bench.ROOT / "configs/benchmark.json").read_text())
        raw = (bench.ROOT / config["prompt_file"]).read_bytes().replace(b"\r\n", b"\n")
        with tempfile.TemporaryDirectory() as tmp:
            prompt_file = Path(tmp) / "prompts.jsonl"
            prompt_file.write_bytes(raw.replace(b"\n", b"\r\n"))
            config["prompt_file"] = str(prompt_file)
            config_file = Path(tmp) / "config.json"
            config_file.write_text(json.dumps(config))
            _, _, prompts = bench.load_inputs(bench.ROOT / "configs/models.json", config_file)
            self.assertEqual(prompts, [json.loads(line) for line in raw.splitlines()])
            # Still reject actual file modifications, even an extra trailing space.
            prompt_file.write_bytes(prompt_file.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "Prompt hash differs"):
                bench.load_inputs(bench.ROOT / "configs/models.json", config_file)

    def run_fixture(self, path):
        models, config, prompts = fixtures()
        with server() as (client, state), patch.object(bench, "hardware", return_value={"fixture": True}), contextlib.redirect_stdout(io.StringIO()):
            bench.run(client, models, config, prompts, path)
        metadata = json.loads((path / "metadata.json").read_text())
        metadata["synthetic"] = True
        bench.write_json(path / "metadata.json", metadata)
        return state

    def test_nanoseconds_and_cap(self):
        response = {"done": True, "eval_count": 256, "eval_duration": 2000000000,
                    "prompt_eval_count": 50, "load_duration": 0, "prompt_eval_duration": 100,
                    "total_duration": 2100000000, "done_reason": "length"}
        result = bench.response_metrics(response, 2.5, 256, 2048)
        self.assertEqual(result["tokens_per_second"], 128)
        self.assertEqual(result["wall_seconds"], 2.5)
        self.assertTrue(result["hit_token_limit"])
        for bad in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                bench.response_metrics({**response, "eval_duration": bad}, 2.5, 256, 2048)
        with self.assertRaises(ValueError):
            bench.response_metrics({**response, "prompt_eval_count": 2000}, 2.5, 256, 2048)

    def test_schedule_and_prompt_order(self):
        models, config, prompts = fixtures()
        plan = bench.make_plan(models["conditions"], prompts, 2, 42)
        self.assertEqual([b["condition"] for b in plan], ["FP16", "Q4", "Q4", "FP16"])
        self.assertEqual(plan[0]["question_ids"], plan[1]["question_ids"])
        self.assertEqual(plan[2]["question_ids"], plan[3]["question_ids"])
        self.assertEqual(len({(b["condition"], q, b["repetition"]) for b in plan for q in b["question_ids"]}), 12)

    def test_full_http_workflow_and_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run"
            state = self.run_fixture(path)
            rows = [json.loads(s) for s in (path / "responses.jsonl").read_text().splitlines()]
            self.assertEqual(len(rows), 12)
            self.assertEqual(len(state["chats"]), 16)  # Four excluded warm-ups.
            self.assertTrue(all(len(c["messages"]) == 1 and c["stream"] is False for c in state["chats"]))
            self.assertIsNone(state["loaded"])
            self.assertEqual(state["unloads"], 4)
            summary = analyze.analyze(path, path / "analysis")
            self.assertEqual(summary[0]["tokens_per_second_mean"], 50)
            self.assertEqual(summary[1]["tokens_per_second_mean"], 100)
            self.assertEqual(summary[0]["prompts"], 3)
            self.assertEqual(len(list((path / "analysis").glob("*.png"))), 4)
            self.assertIn("SYNTHETIC TEST DATA", (path / "analysis/report.md").read_text())
            with self.assertRaises(FileExistsError):
                analyze.analyze(path, path / "analysis")

    def test_bad_digest_is_rejected(self):
        with server(wrong_digest=True) as (client, _), self.assertRaisesRegex(ValueError, "Digest mismatch"):
            bench.preflight(client, fixtures()[0]["conditions"])

    def test_partial_offload_stops_before_measurement(self):
        with tempfile.TemporaryDirectory() as tmp, server(cpu=True) as (client, state), patch.object(bench, "hardware", return_value={}):
            output = Path(tmp) / "run"
            with self.assertRaisesRegex(RuntimeError, "not fully GPU-resident"):
                bench.run(client, *fixtures(), output)
            metadata = json.loads((output / "metadata.json").read_text())
            self.assertEqual(metadata["status"], "failed")
            self.assertEqual(metadata["completed_requests"], 0)
            self.assertIsNone(state["loaded"])

    def test_allowed_offload_is_recorded_and_labeled(self):
        with tempfile.TemporaryDirectory() as tmp, server(cpu=True) as (client, state), patch.object(bench, "hardware", return_value={}), contextlib.redirect_stdout(io.StringIO()):
            output = Path(tmp) / "run"
            bench.run(client, *fixtures(), output, allow_cpu=True)
            metadata = json.loads((output / "metadata.json").read_text())
            self.assertTrue(metadata["allow_cpu"])
            self.assertEqual(metadata["status"], "completed")
            metadata["synthetic"] = True
            bench.write_json(output / "metadata.json", metadata)
            summary = analyze.analyze(output, output / "analysis")
            self.assertTrue(all(row["gpu_resident_fraction"] == 0 for row in summary))
            self.assertIn("some measured requests used CPU/partial offload", (output / "analysis/report.md").read_text())
            self.assertIsNone(state["loaded"])

    def test_invalid_measurement_saved_and_aborts(self):
        with tempfile.TemporaryDirectory() as tmp, server(zero_duration=True) as (client, state), patch.object(bench, "hardware", return_value={}):
            output = Path(tmp) / "run"
            with self.assertRaises(ValueError):
                bench.run(client, *fixtures(), output)
            rows = [json.loads(s) for s in (output / "responses.jsonl").read_text().splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["status"], "error")
            self.assertIn("response", rows[0])
            self.assertIsNone(state["loaded"])

    def test_partial_analysis_uses_common_complete_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            self.run_fixture(output)
            lines = (output / "responses.jsonl").read_text().splitlines()
            removed = json.loads(lines.pop())
            (output / "responses.jsonl").write_text("\n".join(lines) + "\n")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                analyze.validate_and_group(output)
            _, _, used, means, _, complete = analyze.validate_and_group(output, True)
            self.assertFalse(complete)
            self.assertEqual(len(means), 4)  # Two common prompts, two conditions.
            self.assertNotIn(removed["question_id"], {r["question_id"] for r in used})

    def test_duplicate_measurements_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            self.run_fixture(output)
            first = json.loads((output / "responses.jsonl").read_text().splitlines()[0])
            bench.append_record(output / "responses.jsonl", first)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                analyze.validate_and_group(output, True)


if __name__ == "__main__":
    unittest.main()
