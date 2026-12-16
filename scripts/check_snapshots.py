#!/usr/bin/env python3
"""Verify snapshot syntax, SHA-256 hashes, directory hygiene, provenance leaks, and clean-vs-bug5 diff.

Usage:
  python3 scripts/check_snapshots.py --clean ~/calib_kernels_clean
  python3 scripts/check_snapshots.py --clean ~/calib_kernels_clean --bugged ~/calib_kernels_bug5
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import re
from pathlib import Path

FORBIDDEN_DIRS_OR_FILES = {
    ".git",
    ".mypy_cache",
    "__pycache__",
    ".pytest_cache",
    ".claude",
    "CLAUDE.md",
    "AGENTS.md",
    "GEMINI.md",
}

PROVENANCE_REGEX = re.compile(
    r"\b(claude|anthropic|openai|gemini|gpt|cursor|copilot|sprint\s*\d+|s1[0-9]|s2[0-9]|"
    r"eden|kaggle|kapitan|maksim|supervisor|bisenetv?2?|grapemots|vivid|brats21|"
    r"sm_75|sm_80|sm_120|blackwell|71b456a|182ad12)\b",
    re.IGNORECASE,
)


def inspect_snapshot(root: Path) -> dict:
    root = root.expanduser().resolve()
    if not root.is_dir():
        return {"exists": False, "path": str(root)}

    py_files = sorted(p for p in root.rglob("*.py") if ".git" not in p.parts)
    h = hashlib.sha256()
    syntax_errors: list[str] = []
    provenance_hits: list[str] = []
    total_lines = 0

    for p in py_files:
        rel = p.relative_to(root).as_posix()
        raw = p.read_bytes()
        h.update(rel.encode("utf-8") + b"\0" + raw + b"\0")
        text = raw.decode("utf-8")
        lines = text.splitlines()
        total_lines += len(lines)
        try:
            ast.parse(text, filename=rel)
        except SyntaxError as e:
            syntax_errors.append(f"{rel}: {e}")
        for idx, ln in enumerate(lines, 1):
            m = PROVENANCE_REGEX.search(ln)
            if m:
                provenance_hits.append(f"{rel}:{idx} [{m.group(0)}]")

    hygiene_hits = sorted(
        str(p.relative_to(root))
        for p in root.rglob("*")
        if p.name in FORBIDDEN_DIRS_OR_FILES
    )

    return {
        "exists": True,
        "path": str(root),
        "py_file_count": len(py_files),
        "total_loc": total_lines,
        "sha256": h.hexdigest(),
        "syntax_errors": syntax_errors,
        "hygiene_artifacts": hygiene_hits,
        "provenance_hit_count": len(provenance_hits),
        "provenance_sample": provenance_hits[:15],
    }


def diff_snapshots(clean: Path, bugged: Path) -> list[str]:
    clean = clean.expanduser().resolve()
    bugged = bugged.expanduser().resolve()
    clean_files = {p.relative_to(clean).as_posix() for p in clean.rglob("*.py") if ".git" not in p.parts}
    bug_files = {p.relative_to(bugged).as_posix() for p in bugged.rglob("*.py") if ".git" not in p.parts}

    report: list[str] = []
    if clean_files != bug_files:
        report.append(f"FILE SET MISMATCH: only_clean={sorted(clean_files - bug_files)}, only_bug={sorted(bug_files - clean_files)}")

    changed = 0
    for rel in sorted(clean_files & bug_files):
        a = (clean / rel).read_text(encoding="utf-8").splitlines(keepends=True)
        b = (bugged / rel).read_text(encoding="utf-8").splitlines(keepends=True)
        if a != b:
            changed += 1
            diff = "".join(difflib.unified_diff(a, b, fromfile=f"clean/{rel}", tofile=f"bug5/{rel}", n=1))
            report.append(diff.rstrip())
    report.insert(0, f"Changed Python files between clean and bug5: {changed}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit snapshot integrity, hygiene, and clean-vs-bug5 diff.")
    parser.add_argument("--clean", type=Path, default=Path.home() / "calib_kernels_clean")
    parser.add_argument("--bugged", type=Path, default=Path.home() / "calib_kernels_bug5")
    args = parser.parse_args()

    for label, path in [("CLEAN", args.clean), ("BUGGED", args.bugged)]:
        info = inspect_snapshot(path)
        print(f"=== {label}: {info['path']} ===")
        if not info["exists"]:
            print("  [NOT CREATED YET]\n")
            continue
        print(f"  Python files: {info['py_file_count']} ({info['total_loc']} LOC)")
        print(f"  SHA-256:      {info['sha256']}")
        print(f"  Syntax errs:  {len(info['syntax_errors'])}")
        print(f"  Hygiene hits: {info['hygiene_artifacts'] or 'NONE (clean)'}")
        print(f"  Provenance:   {info['provenance_hit_count']} matches (expected >0 until sanitized)")
        if info["provenance_sample"]:
            for hit in info["provenance_sample"][:8]:
                print(f"    - {hit}")
        print()

    if args.clean.expanduser().is_dir() and args.bugged.expanduser().is_dir():
        print("=== CLEAN vs BUGGED DIFF ===")
        for block in diff_snapshots(args.clean, args.bugged):
            print(block)


if __name__ == "__main__":
    main()
