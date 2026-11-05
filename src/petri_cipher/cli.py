"""Small command-line interface for repeatable experiments and reporting."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .artifacts import write_json
from .config import parse_config, preflight


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce the tyag019 image-cipher study")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="Run image experiments, official NIST STS and report")
    run.add_argument("--config", type=Path, default=Path("configs/reproduction.json"))
    run.add_argument("--output", type=Path, default=Path("results/reproduction"))
    run.add_argument("--skip-nist", action="store_true", help="Explicitly omit NIST testing")

    nist = commands.add_parser("nist", help="Run official STS on an existing raw byte stream")
    nist.add_argument("--input", type=Path, required=True)
    nist.add_argument("--output", type=Path, required=True)
    nist.add_argument("--sequence-bits", type=int, default=1_000_000)
    nist.add_argument("--sequences", type=int, default=1)

    report = commands.add_parser("report", help="Rebuild comparison from measured results")
    report.add_argument("--run", type=Path, default=Path("results/reproduction"))
    args = parser.parse_args()
    root = args.root.resolve()

    def resolved(path: Path) -> Path:
        return path if path.is_absolute() else root / path

    if args.command == "nist":
        from .nist import run_nist

        result = run_nist(
            resolved(args.input),
            resolved(args.output),
            sequence_bits=args.sequence_bits,
            sequences=args.sequences,
            project_root=root,
        )
        print(json.dumps(result, indent=2))
    elif args.command == "report":
        from .report import write_report

        print(write_report(root, resolved(args.run)))
    else:
        from .experiments import run_experiments
        from .report import write_report

        output = resolved(args.output)
        if output.exists() and any(output.iterdir()):
            parser.error("output directory is nonempty; choose a new path to retain the prior run")
        settings = parse_config(json.loads(resolved(args.config).read_text(encoding="utf-8")))
        preflight(root, output, settings, include_nist=not args.skip_nist)
        pipeline = {
            "scope": "requested_generation_stages",
            "status": "running",
            "stages": {
                "images": "pending",
                "nist": "skipped" if args.skip_nist else "pending",
                "report": "pending",
            },
            "verification_artifact": "verification.json",
        }
        stage = "images"
        try:
            run_experiments(root, output, settings.to_dict(), include_nist=not args.skip_nist)
            pipeline["stages"]["images"] = "complete"
            write_json(output / "pipeline.json", pipeline)
            if not args.skip_nist:
                from .nist import run_nist

                stage = "nist"
                run_nist(
                    output / "keystream.bin",
                    output / "nist",
                    sequence_bits=settings.nist.sequence_bits,
                    sequences=settings.nist.sequence_count,
                    project_root=root,
                    run_root=output,
                )
                pipeline["stages"]["nist"] = "complete"
            stage = "report"
            write_json(output / "pipeline.json", pipeline)
            print(write_report(root, output))
            pipeline["stages"]["report"] = "complete"
            pipeline["status"] = "generated"
            write_json(output / "pipeline.json", pipeline)
        except Exception as error:
            if (output / "summary.json").exists():
                pipeline["status"] = "failed"
                pipeline["stages"][stage] = "failed"
                pipeline["error"] = f"{type(error).__name__}: {error}"
                write_json(output / "pipeline.json", pipeline)
            raise


if __name__ == "__main__":
    main()
