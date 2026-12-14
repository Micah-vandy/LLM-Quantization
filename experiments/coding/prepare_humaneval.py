"""Download a pinned HumanEval snapshot (164 problems) and write a manifest.

Usage: python experiments/coding/prepare_humaneval.py
"""

import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

REVISION = "b9453e8f1865df0a0057a1383767caa400acfbcf"
BASE = f"https://raw.githubusercontent.com/openai/human-eval/{REVISION}"
SOURCE = f"{BASE}/data/HumanEval.jsonl.gz"
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "humaneval"


def main():
    with urlopen(SOURCE, timeout=60) as r:
        raw_gz = r.read()
    raw = gzip.decompress(raw_gz)
    rows = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    required = {"task_id", "prompt", "entry_point", "test", "canonical_solution"}
    if len(rows) != 164 or any(not required <= r.keys() for r in rows):
        raise ValueError("Unexpected HumanEval format; no files written")
    with urlopen(f"{BASE}/LICENSE", timeout=30) as r:
        license_bytes = r.read()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "HumanEval.jsonl").write_bytes(raw)
    (OUT_DIR / "LICENSE").write_bytes(license_bytes)
    manifest = {
        "source_url": SOURCE,
        "source_revision": REVISION,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "gz_sha256": hashlib.sha256(raw_gz).hexdigest(),
        "jsonl_sha256": hashlib.sha256(raw).hexdigest(),
        "count": len(rows),
        "license": "MIT (see data/humaneval/LICENSE)",
        "citation": "Chen et al. (2021), Evaluating Large Language Models Trained on Code, arXiv:2107.03374",
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {len(rows)} problems to {OUT_DIR}")


if __name__ == "__main__":
    main()
