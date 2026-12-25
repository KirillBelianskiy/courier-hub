"""Проверки сводки замеров на синтетических фрагментах планов."""

from pathlib import Path

import pytest

from scripts.benchmark import INDEXES, NAMES, summarize, update_document


def test_representative_plan_and_report_boundaries(tmp_path: Path) -> None:
    """Проверяет учёт буферов корневого узла и сохранение текста за пределами таблицы."""
    samples = [
        {
            "Execution Time": n,
            "Plan": {
                "Actual Rows": 1,
                "Node Type": "Limit",
                "Shared Hit Blocks": n,
                "Shared Read Blocks": 0,
                "Plans": [
                    {"Node Type": "Index Scan", "Index Name": "test_index", "Shared Hit Blocks": n}
                ],
            },
        }
        for n in (10, 30, 20)
    ]
    summary = summarize(samples)
    assert summary["median_ms"] == summary["hit"] == 20
    assert summary["indexes"] == ["test_index"]
    doc = tmp_path / "report.md"
    doc.write_text(
        "Начало<!-- benchmark:start -->old<!-- benchmark:end -->Конец", encoding="utf-8"
    )
    results = dict.fromkeys(NAMES, summary)
    update_document(
        {
            "period": {"start": "a", "end": "b"},
            "before": results,
            "after": results,
            "operational_rows": {"test": 1},
            "index_bytes": dict.fromkeys(INDEXES, 100),
            "repeats": 3,
            "server_version": "test",
        },
        doc,
    )
    report = doc.read_text(encoding="utf-8")
    assert report.startswith("Начало") and report.endswith("Конец")
    assert report.count("20.000") == 6 and "old" not in report


@pytest.mark.parametrize("rows", [(0, 0), (1, 2)])
def test_reject_unrepresentative_results(rows: tuple[int, int]) -> None:
    """Проверяет отказ при пустой выборке или изменении числа строк."""
    with pytest.raises(ValueError, match="row counts"):
        summarize([{"Plan": {"Actual Rows": n}, "Execution Time": 1} for n in rows])
