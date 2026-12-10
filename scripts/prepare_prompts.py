"""Download a fixed MT-Bench snapshot and extract all first-turn prompts."""

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

REVISION = "587d5cfa1609a43d192cedb8441cac3c17db105d"
BASE = f"https://raw.githubusercontent.com/lm-sys/FastChat/{REVISION}"
SOURCE = f"{BASE}/fastchat/llm_judge/data/mt_bench/question.jsonl"
ROOT = Path(__file__).resolve().parents[1]


def main():
    with urlopen(SOURCE, timeout=30) as response:
        raw = response.read()
    with urlopen(f"{BASE}/LICENSE", timeout=30) as response:
        license_bytes = response.read()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if len(rows) != 80 or len({r["question_id"] for r in rows}) != 80:
        raise ValueError("Expected 80 questions with unique IDs; no files written")
    selected = []
    for row in rows:
        if not row["turns"] or not isinstance(row["turns"][0], str) or not row["turns"][0].strip():
            raise ValueError("Missing first-turn prompt; no files written")
        selected.append({"question_id": row["question_id"], "category": row["category"], "prompt": row["turns"][0]})
    derived = ("\n".join(json.dumps(r, ensure_ascii=False) for r in selected) + "\n").encode("utf-8")
    manifest = {
        "source_url": SOURCE,
        "source_revision": REVISION,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "derived_sha256": hashlib.sha256(derived).hexdigest(),
        "count": len(selected),
        "category_counts": dict(sorted(Counter(r["category"] for r in selected).items())),
        "transformation": "Keep question_id, category, and unchanged turns[0] as prompt; omit other fields and follow-up turns.",
        "upstream_license_url": f"{BASE}/LICENSE",
        "upstream_license_sha256": hashlib.sha256(license_bytes).hexdigest(),
    }
    data = ROOT / "data"
    licenses = ROOT / "licenses"
    data.mkdir(exist_ok=True)
    licenses.mkdir(exist_ok=True)
    (data / "mt_bench_questions.jsonl").write_bytes(raw)
    (data / "mt_bench_first_turn.jsonl").write_bytes(derived)
    (data / "mt_bench_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (licenses / "FastChat-LICENSE").write_bytes(license_bytes)
    print(f"Prepared {len(selected)} first-turn prompts in {data}")


if __name__ == "__main__":
    main()
