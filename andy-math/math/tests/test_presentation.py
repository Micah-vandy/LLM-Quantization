"""Verify the portable presentation artifact pack is committed and readable."""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation

PRESENTATION_DIR = Path(__file__).resolve().parents[1] / "presentation"


def test_presentation_manifest_and_assets_exist() -> None:
    manifest_path = PRESENTATION_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    deck_path = PRESENTATION_DIR / "math_accuracy_section.pptx"
    assert deck_path.exists()
    assert manifest["deck"] == "presentation/math_accuracy_section.pptx"

    for relative_path in manifest["assets"].values():
        assert (PRESENTATION_DIR.parent / relative_path).exists()


def test_presentation_has_main_section_and_appendix() -> None:
    presentation = Presentation(PRESENTATION_DIR / "math_accuracy_section.pptx")
    assert len(presentation.slides) == 7
    assert presentation.core_properties.title == "Math accuracy across quantization levels"
