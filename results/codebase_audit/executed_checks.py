"""Collect fresh, read-only evidence for the independent codebase review."""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import nbformat
import numpy as np

ROOT = Path.cwd().resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from petri_cipher import core, nist  # noqa: E402
from scripts import audit_paper_alignment as alignment  # noqa: E402

OUTPUT = ROOT / "results/codebase_audit"
RUN = ROOT / "results/reproduction"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder: Path) -> dict:
    return {
        path.relative_to(ROOT).as_posix(): digest(path)
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def main() -> None:
    OUTPUT.mkdir(exist_ok=False)
    before = inventory(RUN)
    alignment.OUTPUT = OUTPUT / "alignment"
    alignment.main()
    verification = read_json(alignment.OUTPUT / "verification.json")
    article_evidence = read_json(alignment.OUTPUT / "evidence.json")

    config = core.CipherConfig(**read_json(RUN / "config.json")["cipher"])
    key = core.load_key(RUN / "key.npz")
    wrong = core.load_key(RUN / "wrong_key.npz")
    marking_xor = np.bitwise_xor(key.initial_marking, wrong.initial_marking)
    key_error_bits = sum(int(value).bit_count() for value in marking_xor)
    assert np.array_equal(key.input_matrix, wrong.input_matrix)
    assert np.array_equal(key.output_matrix, wrong.output_matrix)
    assert key_error_bits == 1

    # Exercise the real default nonce path, without supplying an experiment nonce.
    plaintext = bytes(range(64))
    fingerprint = key.fingerprint()
    blobs = [core.encrypt(plaintext, key, config) for _ in range(2)]
    nonces = [blob[: config.nonce_bytes] for blob in blobs]
    assert nonces[0] != nonces[1]
    assert all(core.decrypt(blob, key, config) == plaintext for blob in blobs)
    assert key.fingerprint() == fingerprint
    (OUTPUT / "probe_plaintext.bin").write_bytes(plaintext)
    for index, blob in enumerate(blobs):
        (OUTPUT / f"probe_ciphertext_{index}.bin").write_bytes(blob)

    nist_saved = read_json(RUN / "nist/summary.json")
    nist_parsed = nist._parse_results(
        RUN / "nist", nist_saved["sequence_bits"], nist_saved["sequence_count"]
    )
    assert nist_parsed == nist_saved["tests"]
    p_values = [
        value
        for test in nist_parsed
        for sample in test["sequences"]
        for value in sample["p_values"]
    ]
    summary = read_json(RUN / "summary.json")
    crop = read_json(RUN / "cropping_reconstruction/summary.json")
    assert [case["rectangle_count"] for case in crop["cases"]] == [4, 1, 14]

    notebook_path = ROOT / "notebooks/01_reproduce_tyag019.ipynb"
    notebook = nbformat.read(notebook_path, as_version=4)
    nbformat.validate(notebook)
    code = [cell for cell in notebook.cells if cell.cell_type == "code"]
    errors = [output for cell in code for output in cell.outputs if output.output_type == "error"]
    assert not errors
    assert [cell.execution_count for cell in code] == list(range(1, len(code) + 1))
    assert (
        digest(notebook_path)
        == read_json(ROOT / "results/notebook_validation.json")["notebook_sha256"]
    )

    source_paths = [
        *sorted((ROOT / "src").rglob("*.py")),
        *sorted((ROOT / "scripts").glob("*.py")),
        *sorted((ROOT / "tests").glob("*.py")),
    ]
    source_map = {}
    for path in source_paths:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        source_map[path.relative_to(ROOT).as_posix()] = {
            "sha256": digest(path),
            "definitions": [
                {"name": node.name, "first_line": node.lineno, "last_line": node.end_lineno}
                for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            ],
        }

    unchanged = before == inventory(RUN)
    assert unchanged
    evidence = {
        "audited_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        "method": "Read source and algorithm graphics; remeasure saved pixels and raw outputs",
        "baseline_verification": {
            field: verification[field]
            for field in ("status", "check_count", "error_count", "generation_provenance")
        },
        "reference_checks": len(article_evidence["reference_transcription_checks"]),
        "independent_metric_checks": len(article_evidence["independent_metric_checks"]),
        "baseline_files": len(before),
        "baseline_unchanged": unchanged,
        "baseline_hashes": before,
        "paper_and_algorithm_hashes": {
            name: digest(ROOT / "references" / name)
            for name in ("article.html", "algorithm_1.jpeg", "algorithm_2.jpeg")
        },
        "nominal_keyspace_log2_lower_bound": 65536 * np.log2(5) + 256 * np.log2(246),
        "keyspace_interpretation": "Structural count only; public fixture is not a secret key",
        "wrong_key_changed_bits": key_error_bits,
        "default_encrypt_probe": {
            "nonce_source": "secrets.token_bytes via encrypt(nonce=None)",
            "nonce_hex": [nonce.hex() for nonce in nonces],
            "all_plaintexts_recovered": True,
            "key_unchanged": key.fingerprint() == fingerprint,
            "scope": "Two short real API roundtrips; not a rerun of image benchmark timings",
        },
        "nist": {
            "families": len(nist_parsed),
            "p_values": len(p_values),
            "counts": {
                status: sum(value["status"] == status for value in p_values)
                for status in ("pass", "fail", "not_applicable")
            },
            "failures": [value for value in p_values if value["status"] == "fail"],
            "raw_reparsed_matches_saved": True,
            "execution_scope": "Reparse previous official STS outputs; no new STS execution",
        },
        "same_nonce_center_differential": {
            name: next(case for case in cases if case["position"] == "center")
            for name, cases in summary["differential"].items()
        },
        "cropping": crop["cases"],
        "notebook": {
            "sha256": digest(notebook_path),
            "total_cells": len(notebook.cells),
            "executed_code_cells": len(code),
            "error_outputs": len(errors),
            "scope": "Validate existing default-mode execution; full REBUILD not rerun",
        },
        "source_map": source_map,
    }
    (OUTPUT / "evidence.json").write_text(
        json.dumps(evidence, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    shutil.copyfile(Path(__file__), OUTPUT / "executed_checks.py")
    print(json.dumps({"output": str(OUTPUT), "baseline_unchanged": unchanged}))


if __name__ == "__main__":
    main()
