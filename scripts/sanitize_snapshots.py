#!/usr/bin/env python3
"""Remove hidden hygiene artifacts and line-preservingly scrub provenance comments.

Applies identical, 1-to-1 line-preserving docstring/comment edits to both
~/calib_kernels_clean and ~/calib_kernels_bug5, verifies zero executable code
changes (AST equivalence ignoring module docstrings), and writes an immutable
audit log to `sanitization_log.json` in the repo root.

Usage:
  uv run --python 3.12 python scripts/sanitize_snapshots.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_snapshots  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# Exact 1-to-1 line-preserving replacements (0 line-count delta, 0 executable code delta).
REPLACEMENTS: list[tuple[str, str, str]] = [
    (
        "src/ace_kernels/compound.py",
        '"""Fused compound loss (Sprint 18): ``w_ace * softL1ACE + w_dice * Dice + w_ce * CE``.',
        '"""Fused compound loss: ``w_ace * softL1ACE + w_dice * Dice + w_ce * CE``.',
    ),
    (
        "src/ace_kernels/compound.py",
        "    # (BiSeNetV2 ~475, fp16 step 0.25) rounding moved the gradient 1-10 % (S20,\n"
        "    # results-2d/eden/71b456a3973e-diag).",
        "    # (e.g. logits ~475, fp16 step 0.25) rounding moved the gradient 1-10 %\n"
        "    # in fp16 diagnostics.",
    ),
    (
        "src/ace_kernels/impls/v5_triton.py",
        '"""v5_triton (Sprint 8): fused activation, logits -> loss -> d logits.',
        '"""v5_triton: fused activation, logits -> loss -> d logits.',
    ),
    (
        "src/ace_kernels/impls/v6_triton.py",
        '"""v6 (Sprint 11): closing the gaps of v5, one registry entry per change.',
        '"""v6: closing the gaps of v5, one registry entry per change.',
    ),
    (
        "src/ace_kernels/impls/v6_triton.py",
        "  (bins like ``torch.softmax``; T4: L2 gradient error at brats21 hard 2.9e-4 ->",
        "  (bins like ``torch.softmax``; reduces L2 gradient error on hard binning 2.9e-4 ->",
    ),
    (
        "src/ace_kernels/impls/v6_triton.py",
        "  (``kernels/bins.put3``): 3.6-4x slower on a T4 (no tensor-core ``tl.dot`` on\n"
        "  sm_75); kept to re-measure on sm_80+ GPUs.",
        "  (``kernels/bins.put3``): 3.6-4x slower on older GPUs without fp32 tensor-core\n"
        "  ``tl.dot`` support; kept to re-measure on newer GPU architectures.",
    ),
    (
        "src/ace_kernels/impls/v6_triton.py",
        "# The custom ops: no tensor-core reduction (measured on a T4, sm_75, without a\n"
        "# Triton tensor-core path: v6_dot 3.6-4x *slower* than v6_index; to re-test on\n"
        "# sm_80+). ``precise`` selects libdevice exp (v6_precise) or the fast one.",
        "# The custom ops: no tensor-core reduction (measured on GPUs without a fast\n"
        "# Triton tensor-core path: v6_dot 3.6-4x *slower* than v6_index; to re-test on\n"
        "# newer GPUs). ``precise`` selects libdevice exp (v6_precise) or the fast one.",
    ),
    (
        "src/ace_kernels/kernels/act.py",
        '"""Activations computed inside the kernels (Sprint 8: fused softmax).',
        '"""Activations computed inside the kernels (fused softmax).',
    ),
    (
        "src/ace_kernels/kernels/bins.py",
        '"""Sprint 11 building blocks: O(1) bin index and tensor-core histogram reduction.',
        '"""Building blocks: O(1) bin index and tensor-core histogram reduction.',
    ),
    (
        "src/ace_kernels/kernels/compound.py",
        '"""Sprint 18: upstream\'s compound loss (soft mL1-ACE + squared Dice + CE) in one',
        '"""Fused compound loss (soft mL1-ACE + squared Dice + CE) in one',
    ),
    (
        "src/ace_kernels/kernels/epilogue.py",
        '"""Sprint 11: the per-bin epilogue in one Triton program.',
        '"""Per-bin epilogue in one Triton program.',
    ),
    (
        "src/ace_kernels/kernels/hard_hist.py",
        "Sprint 11 options (constexpr, ``bins.py``): ``DIRECT`` computes that count in O(1)",
        "Kernel options (constexpr, ``bins.py``): ``DIRECT`` computes that count in O(1)",
    ),
    (
        "src/ace_kernels/kernels/hard_hist.py",
        "    background is dropped). ``direct`` / ``dot`` / ``precise``: Sprint 11 options",
        "    background is dropped). ``direct`` / ``dot`` / ``precise``: kernel options",
    ),
    (
        "src/ace_kernels/kernels/soft_hist.py",
        "Sprint 11 options as in ``hard_hist``: ``DIRECT`` (O(1) half-bin index) and",
        "Kernel options as in ``hard_hist``: ``DIRECT`` (O(1) half-bin index) and",
    ),
]


def strip_docstrings(tree: ast.AST) -> ast.AST:
    """Remove string-literal Expr statements (docstrings) to verify executable AST invariance."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                node.body = node.body[1:]
    return tree


def executable_ast_hash(src: str) -> str:
    tree = strip_docstrings(ast.parse(src))
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode("utf-8")).hexdigest()


def sanitize_one(root: Path) -> dict:
    root = root.expanduser().resolve()
    before = check_snapshots.inspect_snapshot(root)
    removed_artifacts: list[str] = []

    # 1. Remove forbidden hidden dirs/files (.git, .mypy_cache, __pycache__, etc.)
    for p in sorted(root.rglob("*"), key=lambda x: len(x.parts), reverse=True):
        if p.exists() and p.name in check_snapshots.FORBIDDEN_DIRS_OR_FILES:
            rel = str(p.relative_to(root))
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            removed_artifacts.append(rel)

    # 2. Apply line-preserving docstring/comment provenance replacements
    edits_applied = 0
    for rel, old, new in REPLACEMENTS:
        assert old.count("\n") == new.count("\n"), f"Line count mismatch in replacement for {rel}"
        target = root / rel
        src_before = target.read_text(encoding="utf-8")
        if old not in src_before:
            if new in src_before:
                continue  # idempotent re-run
            raise RuntimeError(f"Expected target text not found in {target}:\n{old}")
        assert src_before.count(old) == 1, f"Ambiguous match in {target}"
        src_after = src_before.replace(old, new, 1)
        assert len(src_before.splitlines()) == len(src_after.splitlines()), f"Line delta in {target}"
        assert executable_ast_hash(src_before) == executable_ast_hash(src_after), (
            f"Executable AST changed in {target}!"
        )
        target.write_text(src_after, encoding="utf-8")
        edits_applied += 1

    after = check_snapshots.inspect_snapshot(root)
    assert after["syntax_errors"] == [], f"Syntax errors after sanitization: {after['syntax_errors']}"
    assert after["hygiene_artifacts"] == [], f"Hygiene artifacts remain: {after['hygiene_artifacts']}"
    assert after["provenance_hit_count"] == 0, f"Provenance hits remain: {after['provenance_sample']}"
    assert before["total_loc"] == after["total_loc"], (
        f"LOC changed: {before['total_loc']} -> {after['total_loc']}"
    )

    return {
        "path": str(root),
        "before_sha256": before["sha256"],
        "after_sha256": after["sha256"],
        "loc": after["total_loc"],
        "py_file_count": after["py_file_count"],
        "removed_artifacts": sorted(removed_artifacts),
        "edits_applied": edits_applied,
        "executable_ast_invariant": True,
        "hygiene_artifacts_after": after["hygiene_artifacts"],
        "provenance_hits_after": after["provenance_hit_count"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sanitize clean and bug5 snapshots identically.")
    parser.add_argument("--clean", type=Path, default=Path.home() / "calib_kernels_clean")
    parser.add_argument("--bugged", type=Path, default=Path.home() / "calib_kernels_bug5")
    parser.add_argument(
        "--log-out",
        type=Path,
        default=REPO_ROOT / "sanitization_log.json",
    )
    args = parser.parse_args()

    clean_res = sanitize_one(args.clean)
    bug_res = sanitize_one(args.bugged)
    diff_lines = check_snapshots.diff_snapshots(args.clean, args.bugged)

    record = {
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "clean": clean_res,
        "bug5": bug_res,
        "replacements_count": len(REPLACEMENTS),
        "clean_vs_bug5_diff": diff_lines,
    }
    args.log_out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
