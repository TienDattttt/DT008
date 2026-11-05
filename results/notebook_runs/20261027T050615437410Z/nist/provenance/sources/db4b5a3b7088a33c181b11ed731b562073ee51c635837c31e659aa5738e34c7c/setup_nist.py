"""Build the unmodified official NIST STS 2.1.2 with a pinned Zig C compiler."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
NIST_DIR = ROOT / "third_party" / "nist_sts"
TOOLS_DIR = ROOT / ".tools"
NIST_URL = "https://csrc.nist.gov/CSRC/media/Projects/Random-Bit-Generation/documents/sts-2_1_2.zip"
NIST_SHA256 = "0238d2f1d26e120e3cc748ed2d4c674cdc636de37fc4027c76cc2a394fff9157"
ZIG_URL = "https://ziglang.org/download/0.13.0/zig-windows-x86_64-0.13.0.zip"
ZIG_SHA256 = "d859994725ef9402381e557c60bb57497215682e355204d754ee3df75ee3c158"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(url: str, path: Path, expected_hash: str) -> None:
    if not path.exists():
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=180) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != expected_hash:
            raise ValueError(f"Unexpected checksum from {url}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    if sha256(path) != expected_hash:
        raise ValueError(f"Checksum mismatch: {path}")


def extract_sources(archive: Path) -> Path:
    """Keep pristine source files plus only the default template and reference data."""
    destination = NIST_DIR / "source"
    prefix = "sts-2.1.2/sts-2.1.2/"
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            if not name.startswith(prefix) or name.endswith("/"):
                continue
            relative = name[len(prefix) :]
            if not (
                relative.startswith(("src/", "include/"))
                or relative in {"makefile", "templates/template9", "data/data.e"}
            ):
                continue
            path = destination / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.read(name))
    return destination


def validate_reference(source: Path, executable_hash: str) -> None:
    """Compare official sample e with published Appendix B reference values."""
    sys.path.insert(0, str(ROOT / "src"))
    from petri_cipher.nist import run_nist

    validation_dir = TOOLS_DIR / "nist_reference"
    validation_dir.mkdir(exist_ok=True)
    digits = b"".join((source / "data" / "data.e").read_bytes().split())[:1_000_000]
    if len(digits) != 1_000_000 or set(digits) != {48, 49}:
        raise ValueError("Unexpected format in official data.e reference sample.")
    input_path = validation_dir / "e.bin"
    input_path.write_bytes(int(digits, 2).to_bytes(125_000, "big"))
    output_dir = validation_dir / executable_hash[:12]
    summary_path = output_dir / "summary.json"
    summary = (
        json.loads(summary_path.read_text(encoding="utf-8"))
        if summary_path.exists()
        else run_nist(input_path, output_dir)
    )
    if summary["build_provenance"]["executable_sha256"] != executable_hash:
        raise ValueError("Reference validation belongs to a different executable.")
    # NIST SP 800-22r1a, Appendix B, Example #2 (binary expansion of e).
    expected = {
        ("Frequency", "p_value"): 0.953749,
        ("BlockFrequency", "p_value"): 0.211072,
        ("CumulativeSums", "forward"): 0.669887,
        ("CumulativeSums", "reverse"): 0.724266,
        ("Runs", "p_value"): 0.561917,
        ("LongestRun", "p_value"): 0.718945,
        ("Rank", "p_value"): 0.306156,
        ("FFT", "p_value"): 0.847187,
        ("NonOverlappingTemplate", "000000001"): 0.078790,
        ("OverlappingTemplate", "p_value"): 0.110434,
        ("Universal", "p_value"): 0.282568,
        ("ApproximateEntropy", "p_value"): 0.700073,
        ("RandomExcursions", "1"): 0.786868,
        ("RandomExcursionsVariant", "-1"): 0.826009,
        ("LinearComplexity", "p_value"): 0.826335,
        ("Serial", "delta_1"): 0.766182,
    }
    actual = {
        (test["name"], value["subtest"]): value["p_value"]
        for test in summary["tests"]
        for value in test["sequences"][0]["p_values"]
    }
    tolerance = 0.000002
    checks = [
        {
            "test": test,
            "subtest": subtest,
            "expected": value,
            "actual": actual[(test, subtest)],
            "matches": abs(actual[(test, subtest)] - value) <= tolerance,
        }
        for (test, subtest), value in expected.items()
    ]
    report = {
        "reference": "https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-22r1a.pdf",
        "location": "Appendix B, Example #2, document page B-2 (PDF page 108)",
        "tolerance": tolerance,
        "tolerance_reason": (
            "Published reference and STS outputs are rounded to six decimal places; "
            "cumulative sums differ by one unit in the last place."
        ),
        "input_sha256": sha256(input_path),
        "executable_sha256": executable_hash,
        "all_reference_values_match": all(check["matches"] for check in checks),
        "checks": checks,
    }
    report_text = json.dumps(report, indent=2) + "\n"
    (validation_dir / "validation.json").write_text(report_text, encoding="utf-8")
    (NIST_DIR / "validation.json").write_text(report_text, encoding="utf-8")
    if not report["all_reference_values_match"]:
        raise RuntimeError(f"Reference validation failed: {validation_dir / 'validation.json'}")
    print(f"Matched all {len(checks)} published reference values.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate", action="store_true", help="Check official data.e against NIST Appendix B."
    )
    args = parser.parse_args()
    if platform.system() != "Windows" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise SystemExit(
            "This setup pins the Windows x86_64 compiler; "
            "use official STS makefile on other platforms."
        )
    NIST_DIR.mkdir(parents=True, exist_ok=True)
    TOOLS_DIR.mkdir(exist_ok=True)
    archive = NIST_DIR / "sts-2_1_2.zip"
    download(NIST_URL, archive, NIST_SHA256)
    source = extract_sources(archive)

    compiler_archive = TOOLS_DIR / "zig-0.13.0.zip"
    download(ZIG_URL, compiler_archive, ZIG_SHA256)
    compiler = TOOLS_DIR / "zig-windows-x86_64-0.13.0" / "zig.exe"
    if not compiler.exists():
        with zipfile.ZipFile(compiler_archive) as bundle:
            bundle.extractall(TOOLS_DIR)

    build_dir = TOOLS_DIR / "nist_sts"
    build_dir.mkdir(exist_ok=True)
    temporary = TOOLS_DIR / "temp"
    temporary.mkdir(exist_ok=True)
    environment = os.environ.copy()
    environment.update(
        {
            "ZIG_GLOBAL_CACHE_DIR": str(TOOLS_DIR / "zig-cache" / "global"),
            "ZIG_LOCAL_CACHE_DIR": str(TOOLS_DIR / "zig-cache" / "local"),
            "TMP": str(temporary),
            "TEMP": str(temporary),
        }
    )
    executable = build_dir / "assess.exe"
    command = [
        str(compiler),
        "cc",
        "-target",
        "x86_64-windows-gnu",
        "-std=gnu99",
        "-O2",
        "-fcommon",
        *map(str, sorted((source / "src").glob("*.c"))),
        "-o",
        str(executable),
        "-lm",
    ]
    completed = subprocess.run(command, env=environment, capture_output=True, text=True)
    (build_dir / "build.log").write_text(completed.stdout + completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise SystemExit(f"Build failed; inspect {build_dir / 'build.log'}")

    source_hashes = {
        path.relative_to(source).as_posix(): sha256(path)
        for path in sorted(source.rglob("*"))
        if path.is_file()
    }
    provenance = {
        "suite": "NIST STS 2.1.2",
        "official_source_url": NIST_URL,
        "archive_sha256": NIST_SHA256,
        "archive_hash_note": (
            "Pinned from the downloaded official NIST archive; "
            "NIST does not provide a checksum on the download page."
        ),
        "compiler": "Zig 0.13.0, Windows x86_64",
        "compiler_url": ZIG_URL,
        "compiler_archive_sha256": ZIG_SHA256,
        "compiler_hash_source": "https://ziglang.org/download/index.json",
        "command": command,
        "source_patches": [],
        "source_hashes": source_hashes,
        "executable_sha256": sha256(executable),
        "executable": executable.relative_to(ROOT).as_posix(),
    }
    (build_dir / "build.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"Built {executable}")
    print(f"Executable SHA-256: {provenance['executable_sha256']}")
    if args.validate:
        validate_reference(source, provenance["executable_sha256"])


if __name__ == "__main__":
    main()
