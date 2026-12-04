"""Validate or execute a notebook using this interpreter and a private kernel."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import nbformat
from jupyter_client import AsyncKernelManager
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "notebook", type=Path, nargs="?", default=ROOT / "notebooks/01_reproduce_tyag019.ipynb"
    )
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    path = args.notebook.resolve()
    temporary_root = (ROOT / ".tmp").resolve()
    if not path.is_relative_to(ROOT) or not temporary_root.is_relative_to(ROOT):
        parser.error("Notebook and temporary files must stay inside the project")
    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    for index, cell in enumerate(notebook.cells, 1):
        if cell.cell_type == "code":
            compile(cell.source, f"{path.name}:cell_{index}", "exec")
    print(f"Validated {len(notebook.cells)} cells: {path}", flush=True)
    if args.check_only:
        return
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    temporary_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="execute-notebook-", dir=temporary_root) as folder:
        temporary = Path(folder)
        kernel_root = temporary / "kernels"
        specification = kernel_root / "current-python"
        specification.mkdir(parents=True)
        (specification / "kernel.json").write_text(
            json.dumps(
                {
                    "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                    "display_name": "Current project interpreter",
                    "language": "python",
                    "env": {"IPYTHONDIR": str(temporary / "ipython")},
                }
            ),
            encoding="utf-8",
        )
        manager = AsyncKernelManager(
            kernel_name="current-python",
            kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernel_root)]),
            connection_file=str(temporary / "connection.json"),
        )

        def progress(cell, cell_index):
            if cell.cell_type == "code":
                print(f"Executing cell {cell_index + 1}/{len(notebook.cells)}", flush=True)

        client = NotebookClient(
            notebook,
            km=manager,
            timeout=3600,
            allow_errors=False,
            force_raise_errors=True,
            on_cell_start=progress,
            shutdown_kernel="immediate",
        )
        print(f"Kernel interpreter: {sys.executable}; cwd: {path.parent}", flush=True)
        try:
            client.execute(cwd=str(path.parent), cleanup_kc=True)
            nbformat.validate(notebook)
            executed = temporary / "executed.ipynb"
            nbformat.write(notebook, executed)
            executed.replace(path)
        except BaseException:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            failed = temporary_root / f"{path.stem}-failed-{stamp}.ipynb"
            nbformat.write(notebook, failed)
            print(f"Original notebook retained; inspect failed copy: {failed}", flush=True)
            raise
        finally:
            # Also clean up a kernel whose startup failed before nbclient's context yielded.
            if client.km is not None:
                client._cleanup_kernel()
    print(f"Executed and saved: {path}", flush=True)


if __name__ == "__main__":
    main()
