"""Synthetic parser fixtures exercise reporting, not statistical test correctness."""

from pathlib import Path

import pytest

from petri_cipher.nist import TEST_COUNTS, _parse_results


@pytest.fixture
def sts_files(tmp_path):
    (tmp_path / "templates").mkdir()
    labels = [f"{value:09b}" for value in range(148)]
    (tmp_path / "templates/template9").write_text("\n".join(" ".join(label) for label in labels))
    for name, count in TEST_COUNTS.items():
        folder = tmp_path / "experiments/AlgorithmTesting" / name
        folder.mkdir(parents=True)
        values = [0.5] * count
        if name == "NonOverlappingTemplate":
            values[7] = 0.001
        (folder / "results.txt").write_text("\n".join(map(str, values)))
        (folder / "stats.txt").write_text("Number Of Cycles (J) = 499\n")
    return tmp_path


def test_all_subtests_retained_and_excursion_not_applicable(sts_files):
    results = _parse_results(sts_files, 1_000_000, 1)
    assert len(results) == 15
    values = [
        item for group in results for sample in group["sequences"] for item in sample["p_values"]
    ]
    assert len(values) == 188
    assert sum(item["status"] == "fail" for item in values) == 1
    assert sum(item["status"] == "not_applicable" for item in values) == 26
    template = next(group for group in results if group["name"] == "NonOverlappingTemplate")
    assert template["sequences"][0]["p_values"][7]["subtest"] == "000000111"


def test_excursion_becomes_applicable_at_500_cycles(sts_files):
    for name in ("RandomExcursions", "RandomExcursionsVariant"):
        path = sts_files / "experiments/AlgorithmTesting" / name / "stats.txt"
        path.write_text("Number Of Cycles (J) = 500\n")
    results = _parse_results(sts_files, 1_000_000, 1)
    for group in results:
        assert group["sequences"][0]["applicable"]


@pytest.mark.parametrize("content", ["", "nan", "1.01"])
def test_parser_rejects_missing_or_invalid_pvalue(sts_files: Path, content):
    (sts_files / "experiments/AlgorithmTesting/Frequency/results.txt").write_text(content)
    with pytest.raises(RuntimeError):
        _parse_results(sts_files, 1_000_000, 1)
