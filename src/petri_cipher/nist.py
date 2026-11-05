"""Run the official NIST STS executable and preserve every first-level p-value."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

from .artifacts import record_stage

ALPHA = 0.01
DEFAULT_PARAMETERS = {
    "block_frequency_M": 128,
    "nonoverlapping_template_m": 9,
    "overlapping_template_m": 9,
    "approximate_entropy_m": 10,
    "serial_m": 16,
    "linear_complexity_M": 500,
}
TEST_COUNTS = {
    "Frequency": 1,
    "BlockFrequency": 1,
    "CumulativeSums": 2,
    "Runs": 1,
    "LongestRun": 1,
    "Rank": 1,
    "FFT": 1,
    "NonOverlappingTemplate": 148,
    "OverlappingTemplate": 1,
    "Universal": 1,
    "ApproximateEntropy": 1,
    "RandomExcursions": 8,
    "RandomExcursionsVariant": 18,
    "Serial": 2,
    "LinearComplexity": 1,
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _labels(test: str, template_file: Path) -> list[str]:
    if test == "CumulativeSums":
        return ["forward", "reverse"]
    if test == "Serial":
        return ["delta_1", "delta_2"]
    if test == "RandomExcursions":
        return [str(state) for state in (-4, -3, -2, -1, 1, 2, 3, 4)]
    if test == "RandomExcursionsVariant":
        return [str(state) for state in range(-9, 10) if state]
    if test == "NonOverlappingTemplate":
        digits = template_file.read_text(encoding="ascii").split()
        return ["".join(digits[i : i + 9]) for i in range(0, len(digits), 9)]
    return ["p_value"]


def _parse_results(output_dir: Path, sequence_bits: int, sequences: int) -> list[dict]:
    tests = []
    template_file = output_dir / "templates" / "template9"
    for name, count in TEST_COUNTS.items():
        directory = output_dir / "experiments" / "AlgorithmTesting" / name
        values = [float(value) for value in (directory / "results.txt").read_text().split()]
        if len(values) != count * sequences:
            raise RuntimeError(f"Incomplete STS results for {name}: {len(values)} values")
        if any(not math.isfinite(value) or not 0 <= value <= 1 for value in values):
            raise RuntimeError(f"Invalid STS p-value in {name}")
        labels = _labels(name, template_file)
        if len(labels) != count:
            raise RuntimeError(f"Unexpected subtest count for {name}")

        cycles = []
        if name.startswith("RandomExcursions"):
            statistics = (directory / "stats.txt").read_text()
            cycles = [
                int(value)
                for value in re.findall(r"Number Of Cycles \(J\)\s*=\s*(\d+)", statistics)
            ]
            if len(cycles) != sequences:
                raise RuntimeError(f"Missing STS cycle counts for {name}")
        samples = []
        for index in range(sequences):
            threshold = max(500, 0.005 * math.sqrt(sequence_bits))
            if name == "RandomExcursionsVariant":
                threshold = int(threshold)
            applicable = not cycles or cycles[index] >= threshold
            sample_values = values[index * count : (index + 1) * count]
            sample = {
                "sequence_index": index,
                "applicable": applicable,
                "p_values": [
                    {
                        "subtest": label,
                        "p_value": value if applicable else None,
                        "raw_sts_value": value,
                        "status": ("pass" if value >= ALPHA else "fail")
                        if applicable
                        else "not_applicable",
                    }
                    for label, value in zip(labels, sample_values, strict=False)
                ],
            }
            if cycles:
                sample.update({"cycles": cycles[index], "minimum_cycles": threshold})
            samples.append(sample)
        tests.append({"name": name, "subtests_per_sequence": count, "sequences": samples})
    return tests


def validate_installation(root: Path) -> tuple[Path, dict]:
    executable = root / ".tools/nist_sts/assess.exe"
    build_path = executable.with_name("build.json")
    if not executable.is_file() or not build_path.is_file():
        raise FileNotFoundError("Build official STS first: python scripts/setup_nist.py")
    build = json.loads(build_path.read_text(encoding="utf-8"))
    if _sha256(executable) != build["executable_sha256"]:
        raise ValueError("NIST executable no longer matches its build provenance")
    return executable, build


def run_nist(
    input_path: str | Path,
    output_dir: str | Path,
    *,
    sequence_bits: int = 1_000_000,
    sequences: int = 1,
    project_root: str | Path | None = None,
    run_root: str | Path | None = None,
) -> dict:
    """Use original STS defaults, testing successive MSB-first binary sequences.

    A fresh output directory protects previous scientific runs. The official
    binary reader consumes 32 bits per read, so sequence lengths must align.
    """
    if sequence_bits < 1_000_000 or sequence_bits % 32 or sequences < 1:
        raise ValueError("Use positive sequence count and >=1,000,000 bits divisible by 32.")
    root = Path(project_root) if project_root else Path(__file__).resolve().parents[2]
    executable, build = validate_installation(root)

    input_path = Path(input_path).resolve()
    output_dir = Path(output_dir).resolve()
    bytes_needed = sequence_bits * sequences // 8
    if input_path.stat().st_size < bytes_needed:
        raise ValueError(
            f"STS needs {bytes_needed} input bytes; received {input_path.stat().st_size}."
        )
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Use a fresh NIST output directory: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    with input_path.open("rb") as stream:
        (output_dir / "input.bin").write_bytes(stream.read(bytes_needed))
    templates = output_dir / "templates"
    templates.mkdir()
    shutil.copyfile(
        root / "third_party" / "nist_sts" / "source" / "templates" / "template9",
        templates / "template9",
    )
    for name in TEST_COUNTS:
        (output_dir / "experiments" / "AlgorithmTesting" / name).mkdir(parents=True)

    # Input file, all test families, unchanged defaults, stream count, binary mode.
    answers = f"0\ninput.bin\n1\n0\n{sequences}\n1\n"
    (output_dir / "stdin.txt").write_text(answers, encoding="ascii")
    start = time.perf_counter()
    completed = subprocess.run(
        [str(executable), str(sequence_bits)],
        input=answers,
        cwd=output_dir,
        text=True,
        capture_output=True,
        timeout=600,
    )
    elapsed = time.perf_counter() - start
    (output_dir / "stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (output_dir / "stderr.txt").write_text(completed.stderr, encoding="utf-8")
    # The official assess.c main() returns 1 after successful completion.
    if completed.returncode != 1 or "READ ERROR" in completed.stdout:
        raise RuntimeError(f"Official STS execution failed; inspect {output_dir / 'stdout.txt'}")
    tests = _parse_results(output_dir, sequence_bits, sequences)
    subtests = [
        value for test in tests for sample in test["sequences"] for value in sample["p_values"]
    ]
    summary = {
        "suite": "Official NIST STS 2.1.2; unmodified C source",
        "alpha": ALPHA,
        "sequence_bits": sequence_bits,
        "sequence_count": sequences,
        "parameters": DEFAULT_PARAMETERS,
        "bit_order": "most-significant bit first within each byte",
        "source_input": str(input_path),
        "source_input_sha256": _sha256(input_path),
        "tested_input_sha256": _sha256(output_dir / "input.bin"),
        "tested_bytes": bytes_needed,
        "ignored_trailing_bytes": input_path.stat().st_size - bytes_needed,
        "elapsed_seconds": elapsed,
        "official_exit_code": completed.returncode,
        "build_provenance": build,
        "passed_p_values": sum(value["status"] == "pass" for value in subtests),
        "failed_p_values": sum(value["status"] == "fail" for value in subtests),
        "not_applicable_p_values": sum(value["status"] == "not_applicable" for value in subtests),
        "second_level_claim": None,
        "interpretation": (
            "First-level p-values only. No uniformity or passing-proportion conclusion "
            "is made from this run."
        ),
        "paper_comparison_limit": (
            "The paper does not disclose its NIST sequence length, sequence count, or test "
            "parameters; exact Table 1 p-values are not reproducible "
            "from the published description."
        ),
        "tests": tests,
        "raw_file_sha256": {
            path.relative_to(output_dir).as_posix(): _sha256(path)
            for path in sorted((output_dir / "experiments").rglob("*"))
            if path.is_file()
        },
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    artifact_root = Path(run_root).resolve() if run_root else output_dir
    record_stage(
        root.resolve(),
        artifact_root,
        "nist",
        inputs=[
            Path(__file__),
            root / "src/petri_cipher/artifacts.py",
            input_path if input_path.is_relative_to(root.resolve()) else output_dir / "input.bin",
            root / "scripts/setup_nist.py",
            executable,
            executable.with_name("build.json"),
            root / "third_party/nist_sts/sts-2_1_2.zip",
            root / "third_party/nist_sts/source/templates/template9",
        ],
        outputs=[
            path
            for path in output_dir.rglob("*")
            if path.is_file() and "provenance" not in path.relative_to(output_dir).parts
        ],
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sequence-bits", type=int, default=1_000_000)
    parser.add_argument("--sequences", type=int, default=1)
    args = parser.parse_args()
    summary = run_nist(
        args.input, args.output, sequence_bits=args.sequence_bits, sequences=args.sequences
    )
    print(
        json.dumps(
            {
                key: summary[key]
                for key in ("passed_p_values", "failed_p_values", "not_applicable_p_values")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
