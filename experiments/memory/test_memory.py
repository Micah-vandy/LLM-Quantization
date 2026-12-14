"""Software tests with a fake Ollama server and fake memory readings; never measurements."""
import contextlib
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import analyze_memory
import measure_memory as mm

MIB = mm.MIB
FAKE = {"test:fp16": {"condition": "FP16", "quantization": "F16", "file": 1100, "gpu_mib": 4000},
        "test:q4": {"condition": "Q4", "quantization": "Q4_K_M", "file": 364, "gpu_mib": 2000}}
MEMORY = {"contexts": [2048, 4096], "rounds": 2, "prompt_limit": 2, "order_seed": 42,
          "sample_interval_seconds": 0.01, "baseline_seconds": 0.03, "idle_seconds": 0.03,
          "unloaded_seconds": 0.03, "background_tolerance_mib": 100}
BENCH = {"options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 256}}
PROMPTS = [{"question_id": 1, "category": "math", "prompt": "Question 1"},
           {"question_id": 2, "category": "coding", "prompt": "Question 2"}]


def conditions():
    return [{"condition": f["condition"], "ollama_model": name, "quantization": f["quantization"],
             "expected_digest": f"sha256:{n}{n}", "gguf_sha256": n * 64, "model_weight_bytes": f["file"]}
            for n, (name, f) in zip("ab", FAKE.items())]


def model_library(base):
    """Fake Ollama manifests and weight files of known sizes."""
    template = {"mediaType": "application/vnd.ollama.image.template", "digest": "sha256:" + "t" * 64, "size": 10}
    (base / "blobs").mkdir(parents=True)
    for c in conditions():
        weights = {"mediaType": mm.MODEL_LAYER, "digest": "sha256:" + c["gguf_sha256"], "size": c["model_weight_bytes"]}
        (base / "blobs" / f"sha256-{c['gguf_sha256']}").write_bytes(b"x" * c["model_weight_bytes"])
        path = mm.manifest_path(base, c["ollama_model"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"layers": [weights, template]}))


@contextlib.contextmanager
def server(preloaded=None, wrong_context=False, repeats=None, broken=None):
    """repeats: model whose answers Ollama stops for repetition; broken: model that fails another way."""
    by_name = {c["ollama_model"]: c for c in conditions()}
    state = {"loaded": preloaded, "context": 2048, "chats": [], "unloads": 0}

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
                self.reply({"models": [{"name": n, "digest": c["expected_digest"]} for n, c in by_name.items()]})
            elif self.path == "/api/ps":
                name = state["loaded"]
                size = None if name is None else FAKE[name]["gpu_mib"] * MIB
                self.reply({"models": [] if name is None else [{
                    "name": name, "digest": by_name[name]["expected_digest"], "size": size, "size_vram": size,
                    "context_length": state["context"] * (2 if wrong_context else 1)}]})
            else:
                self.send_error(404)

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/api/show":
                self.reply({"template": "shared", "system": "", "parameters": "",
                            "details": {"family": "qwen2", "quantization_level": FAKE[data["model"]]["quantization"],
                                        "parameter_size": "3.1B"},
                            "model_info": {"general.parameter_count": 1000}})
            elif self.path == "/api/chat":
                state["loaded"], state["context"] = data["model"], data["options"]["num_ctx"]
                state["chats"].append(data)
                warmup = data["messages"][0]["content"] == mm.WARMUP_PROMPT
                if data["model"] == repeats and not warmup:
                    return self.reply({"error": "prediction aborted, token repeat limit reached"}, 500)
                if data["model"] == broken and not warmup:
                    return self.reply({"error": "model runner has unexpectedly stopped"}, 500)
                self.reply({"done": True, "message": {"role": "assistant", "content": "Synthetic output"},
                            "eval_count": 10, "prompt_eval_count": 5, "done_reason": "stop"})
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
        yield mm.Ollama(f"http://127.0.0.1:{http.server_port}"), state
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


class FakeGpu:
    """Whole-card use: 1000 MiB of other programs (released after drop_at_chat requests) plus the model."""
    def __init__(self, state, drop_at_chat=None):
        self.state, self.drop_at_chat = state, drop_at_chat

    def start(self):
        return True

    def read(self):
        name = self.state["loaded"]
        dropped = self.drop_at_chat is not None and len(self.state["chats"]) >= self.drop_at_chat
        return (0.0 if dropped else 1000.0) + (0 if name is None else FAKE[name]["gpu_mib"])

    def stop(self):
        pass


class FakeProcesses:
    def read(self, weight):
        return {"runner_pid": 7 if weight else None, "runner_rss_bytes": 5e8 if weight else None}

    def find_runner(self, weight):
        return None


def run_fixture(path, gpu_drop_at_chat=None, **server_options):
    with tempfile.TemporaryDirectory() as library, server(**server_options) as (client, state), \
            patch.object(mm, "hardware", return_value={"fixture": True}), \
            patch.object(mm, "other_gpu_programs", return_value=[]), contextlib.redirect_stdout(io.StringIO()):
        model_library(Path(library))
        mm.run(client, conditions(), BENCH, MEMORY, PROMPTS, path, FakeGpu(state, gpu_drop_at_chat), FakeProcesses(),
               base=Path(library))
    metadata = json.loads((path / "metadata.json").read_text())
    metadata["synthetic"] = True
    mm.write_json(path / "metadata.json", metadata)
    return state


class StorageTests(unittest.TestCase):
    def test_storage_sizes_and_bits_per_weight(self):
        with tempfile.TemporaryDirectory() as library:
            model_library(Path(library))
            rows = mm.measure_storage(conditions(), Path(library), 1000)
        self.assertEqual([r["weight_file_bytes"] for r in rows], [1100, 364])
        self.assertAlmostEqual(rows[1]["bits_per_weight"], 364 * 8 / 1000)

    def test_storage_rejects_wrong_size_or_file(self):
        with tempfile.TemporaryDirectory() as library:
            model_library(Path(library))
            wrong_size = conditions()
            wrong_size[0]["model_weight_bytes"] += 1
            with self.assertRaisesRegex(ValueError, "unlike its manifest or pinned size"):
                mm.measure_storage(wrong_size, Path(library), 1000)
            wrong_file = conditions()
            wrong_file[1]["gguf_sha256"] = "f" * 64
            with self.assertRaisesRegex(ValueError, "differs from the one pinned"):
                mm.measure_storage(wrong_file, Path(library), 1000)


class RuntimeTests(unittest.TestCase):
    def test_block_summary_subtracts_baseline(self):
        rows = [{"phase": "baseline", "gpu_used_mib": 1000, "runner_rss_bytes": None},
                {"phase": "load", "gpu_used_mib": 2500, "runner_rss_bytes": 40},
                {"phase": "idle", "gpu_used_mib": 3000, "runner_rss_bytes": 50},
                {"phase": "inference", "gpu_used_mib": 3050, "runner_rss_bytes": 80},
                {"phase": "unloaded", "gpu_used_mib": 3050, "runner_rss_bytes": None},  # Lagging first reading.
                {"phase": "unloaded", "gpu_used_mib": 1010, "runner_rss_bytes": None},
                {"phase": "unloaded", "gpu_used_mib": 1010, "runner_rss_bytes": None}]
        summary = mm.summarize_block(rows, 100)
        self.assertEqual(summary["gpu_idle_bytes"], 2000 * MIB)
        self.assertEqual(summary["gpu_peak_bytes"], 2050 * MIB)
        self.assertEqual(summary["runner_rss_idle_bytes"], 50)
        self.assertEqual(summary["runner_rss_peak_bytes"], 80)
        self.assertEqual(summary["gpu_background_change_bytes"], 50 * MIB)
        self.assertTrue(summary["gpu_steady"])

    def test_block_is_unsteady_if_other_gpu_use_changes(self):
        # Other programs use 1000 MiB and the model 2000 MiB, until the other programs free theirs.
        cases = {"freed before loading": [1000, 0, 2000, 2000, 0],
                 "freed while loaded": [1000, 1000, 3000, 2000, 0],
                 "freed while loading": [1000, 1000, 2000, 2000, 0]}
        phases = ["baseline", "baseline", "idle", "inference", "unloaded"]
        for label, readings in cases.items():
            rows = [{"phase": phase, "gpu_used_mib": value, "runner_rss_bytes": None}
                    for phase, value in zip(phases, readings)]
            with self.subTest(label):
                self.assertFalse(mm.summarize_block(rows, 100)["gpu_steady"])

    def test_plan_covers_every_pair_each_round(self):
        plan = mm.make_plan(conditions(), [2048, 4096, 8192], 3, 42)
        self.assertEqual(len(plan), 2 * 3 * 3)
        for r in (1, 2, 3):
            self.assertEqual(len({(b["condition"], b["context"]) for b in plan if b["round"] == r}), 6)
        self.assertEqual(plan, mm.make_plan(conditions(), [2048, 4096, 8192], 3, 42))

    def test_full_workflow_and_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run"
            state = run_fixture(path)
            blocks = [json.loads(s) for s in (path / "blocks.jsonl").read_text().splitlines()]
            self.assertEqual(len(blocks), 2 * 2 * 2)
            self.assertEqual(len((path / "requests.jsonl").read_text().splitlines()), 8 * 2)
            self.assertIsNone(state["loaded"])
            self.assertEqual(state["unloads"], 8)
            self.assertEqual({c["options"]["num_ctx"] for c in state["chats"]}, {2048, 4096})
            q4 = [b for b in blocks if b["condition"] == "Q4"]
            self.assertTrue(all(b["gpu_idle_bytes"] == 2000 * MIB and b["gpu_peak_bytes"] == 2000 * MIB for b in q4))
            self.assertTrue(all(b["full_gpu"] and b["gpu_steady"] and b["runner_rss_peak_bytes"] == 5e8 for b in blocks))
            self.assertEqual(json.loads((path / "metadata.json").read_text())["status"], "completed")
            summary = analyze_memory.analyze(path, path / "analysis")
            fp16 = next(r for r in summary if r["condition"] == "FP16" and r["context"] == 2048)
            self.assertAlmostEqual(fp16["gpu_peak_gb_mean"], 4000 * MIB / 1e9)
            self.assertEqual(fp16["rounds"], 2)
            self.assertEqual(len(list((path / "analysis").glob("*.png"))), 3)
            self.assertIn("SYNTHETIC TEST DATA", (path / "analysis/report.md").read_text())
            with self.assertRaisesRegex(ValueError, "already exists"):
                analyze_memory.analyze(path, path / "analysis")

    def test_background_change_is_set_aside(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run"
            run_fixture(path, gpu_drop_at_chat=2)  # Other programs free 1000 MiB during the first block.
            blocks = [json.loads(s) for s in (path / "blocks.jsonl").read_text().splitlines()]
            self.assertEqual([b["gpu_steady"] for b in blocks], [False] + [True] * 7)
            first = blocks[0]
            summary = analyze_memory.analyze(path, path / "analysis")
            row = next(r for r in summary if (r["condition"], r["context"]) == (first["condition"], first["context"]))
            expected = FAKE[first["model"]]["gpu_mib"] * MIB / 1e9
            self.assertEqual(row["gpu_set_aside_rounds"], 1)
            self.assertAlmostEqual(row["gpu_peak_gb_mean"], expected)  # Only the steady round counts.
            self.assertEqual(row["ram_peak_gb_mean"], 0.5)  # RAM keeps both rounds.
            self.assertIn(f"{first['condition']} at {first['context']} round 1 (block 1)",
                          (path / "analysis/report.md").read_text())

    def test_paused_readings_set_the_whole_block_aside(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run"
            run_fixture(path)
            # Mimic a laptop that slept during block 1: readings stop for 100 s and its RAM reads 9 GB.
            samples = analyze_memory.read_csv(path / "samples.csv")
            loaded = [r for r in samples if r["block"] == "1" and r["phase"] in ("load", "idle", "inference")]
            for r in loaded[1:]:
                r["seconds"] = str(float(r["seconds"]) + 100)
            analyze_memory.write_csv(path / "samples.csv", samples)
            blocks = [json.loads(s) for s in (path / "blocks.jsonl").read_text().splitlines()]
            blocks[0]["runner_rss_peak_bytes"] = 9e9
            (path / "blocks.jsonl").write_text("".join(json.dumps(b) + "\n" for b in blocks))
            first = blocks[0]
            summary = analyze_memory.analyze(path, path / "analysis")
            row = next(r for r in summary if (r["condition"], r["context"]) == (first["condition"], first["context"]))
            self.assertEqual((row["interrupted_rounds"], row["gpu_set_aside_rounds"]), (1, 0))
            self.assertEqual(row["ram_peak_gb_mean"], 0.5)  # Only the other round counts.
            self.assertTrue(all(r["interrupted_rounds"] == 0 for r in summary if r is not row))
            report = (path / "analysis/report.md").read_text()
            self.assertIn(f"because the readings paused for more than 5 s (the computer slept or stalled), "
                          f"which disturbs both GPU and RAM numbers: {first['condition']} at {first['context']} "
                          f"round 1 (block 1)", report)

    def test_repeat_limit_is_recorded_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run"
            run_fixture(path, repeats="test:q4")
            self.assertEqual(json.loads((path / "metadata.json").read_text())["status"], "completed")
            blocks = [json.loads(s) for s in (path / "blocks.jsonl").read_text().splitlines()]
            self.assertTrue(all(b["aborted_requests"] == (2 if b["condition"] == "Q4" else 0) for b in blocks))
            analyze_memory.analyze(path, path / "analysis")
            self.assertIn("Q4 8/8", (path / "analysis/report.md").read_text())

    def test_other_server_errors_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "HTTP 500.*unexpectedly stopped"):
                run_fixture(Path(tmp) / "run", broken="test:q4")

    def test_refuses_to_start_with_a_model_loaded(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(RuntimeError, "already has a model loaded"):
            run_fixture(Path(tmp) / "run", preloaded="test:q4")

    def test_wrong_context_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "different context length"):
                run_fixture(Path(tmp) / "run", wrong_context=True)
            self.assertEqual(json.loads((Path(tmp) / "run/metadata.json").read_text())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
