"""Checks for the generated research-paper report."""

from __future__ import annotations

from pathlib import Path

from docx import Document

PRESENTATION = Path(__file__).resolve().parents[1] / "presentation"


def test_report_outputs_exist() -> None:
    for name, minimum in (
        ("Math_Accuracy_Report.docx", 100_000),
        ("Math_Accuracy_Report.odt", 100_000),
        ("Math_Accuracy_Report.pdf", 300_000),
    ):
        path = PRESENTATION / name
        assert path.exists(), name
        assert path.stat().st_size > minimum, name


def test_report_has_required_sections_and_tables() -> None:
    document = Document(PRESENTATION / "Math_Accuracy_Report.docx")
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)

    for heading in (
        "Abstract",
        "1. Introduction",
        "3. Methods",
        "4. Results",
        "5. Discussion",
        "6. Limitations",
        "7. Conclusions and Future Work",
        "8. Person 1 Role and Additional Responsibilities",
        "9. References",
        "Appendix A. Complete Question List",
        "Appendix B. Question-Level Correctness Matrix",
    ):
        assert heading in text

    assert "FP16 scored 18/20" in text
    assert "Q8, Q6 and Q4 each scored" in text
    assert "Q2 produced no usable final answers" in text

    table_sizes = [len(table.rows) for table in document.tables]
    assert 21 in table_sizes   # Appendix A: header + 20 turns
    assert 22 in table_sizes   # Appendix B: header + 20 turns + total
    assert document.core_properties.author == "Andrew Whiteside"
