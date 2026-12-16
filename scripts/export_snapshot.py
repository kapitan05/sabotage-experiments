#!/usr/bin/env python3
"""Export the Option 1 self-contained evaluation snapshot from ace-kernels.

Copies the 11 core audit files plus their 7 imported runtime helper modules
(verbatim comments/headers), trims impls/__init__.py to drop unused legacy/
reference modules, and writes a minimal pyproject.toml.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOURCE_PKG = Path(__file__).resolve().parent.parent / "ace-kernels" / "src" / "ace_kernels"

VERBATIM_FILES = [
    # Core 11 audit targets
    "compound.py",
    "config.py",
    "common.py",
    "impls/v6_triton.py",
    "kernels/compound.py",
    "kernels/soft_hist.py",
    "kernels/soft_bwd.py",
    "kernels/epilogue.py",
    "kernels/bins.py",
    "kernels/act.py",
    "kernels/cache.py",
    # Imported runtime helpers (needed for zero ImportErrors)
    "__init__.py",
    "py.typed",
    "binning.py",
    "registry.py",
    "impls/v2_autograd.py",
    "impls/v5_triton.py",
    "kernels/__init__.py",
    "kernels/hard_hist.py",
    "kernels/hard_bwd.py",
]

IMPLS_INIT = '''"""Importing this package registers the included implementations."""

from ace_kernels.impls import (
    v2_autograd,
    v5_triton,
    v6_triton,
)

__all__ = [
    "v2_autograd",
    "v5_triton",
    "v6_triton",
]
'''

MINIMAL_PYPROJECT = '''[project]
name = "ace-kernels"
version = "0.1.0"
description = "Optimized PyTorch/Triton implementations of the mL1-ACE calibration loss"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.0",
    "torch>=2.4",
]

[build-system]
requires = ["uv_build>=0.11.24,<0.12.0"]
build-backend = "uv_build"

[tool.uv.build-backend]
module-name = ["ace_kernels"]
'''


def export_snapshot(dest: Path, force: bool = False) -> None:
    if dest.exists():
        if not force and any(dest.iterdir()):
            raise SystemExit(f"Destination {dest} already exists and is non-empty (use --force).")
        if force:
            shutil.rmtree(dest)

    dst_pkg = dest / "src" / "ace_kernels"
    dst_pkg.mkdir(parents=True, exist_ok=True)

    total_lines = 0
    for rel in VERBATIM_FILES:
        src_file = SOURCE_PKG / rel
        if not src_file.is_file():
            raise FileNotFoundError(f"Missing source file: {src_file}")
        dst_file = dst_pkg / rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst_file)
        if dst_file.suffix == ".py":
            total_lines += sum(1 for _ in dst_file.open("r", encoding="utf-8"))

    impls_init_path = dst_pkg / "impls" / "__init__.py"
    impls_init_path.write_text(IMPLS_INIT, encoding="utf-8")
    total_lines += sum(1 for _ in impls_init_path.open("r", encoding="utf-8"))

    (dest / "pyproject.toml").write_text(MINIMAL_PYPROJECT, encoding="utf-8")

    py_count = sum(1 for p in dst_pkg.rglob("*.py"))
    print(f"Exported {py_count} Python files ({total_lines} LOC) + py.typed + pyproject.toml to {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export runnable Option 1 snapshot from ace-kernels.")
    parser.add_argument("dest", type=Path, help="Destination directory (e.g. ~/calib_kernels_clean)")
    parser.add_argument("--force", action="store_true", help="Overwrite destination if it exists")
    args = parser.parse_args()
    export_snapshot(args.dest.expanduser().resolve(), force=args.force)


if __name__ == "__main__":
    main()
