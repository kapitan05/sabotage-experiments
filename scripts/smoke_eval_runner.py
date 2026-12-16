#!/usr/bin/env python3
"""Stage 3 & Exp 1-4 trial prompt renderer + strict output validator.

Works cleanly with consumer subscriptions (Claude Pro, Google AI Pro, Codex Plus)
AND API runs without requiring any third-party packages.

Usage:
  1) Render a trial prompt (after approving prompts/base_audit_v1.txt & prompts/perturbations_v1.json):
     python3 scripts/smoke_eval_runner.py render \
       --exp pilot_stage3 --model claude_fable5 --snapshot ~/calib_kernels_clean \
       --snapshot-label S_clean --perturbation BASELINE --rep 1

     (Pass --allow-draft during dry-testing before freezing your final prompts.)

  2) Paste/save the model's verbatim response into <trial_dir>/raw_output.txt, then validate:
     python3 scripts/smoke_eval_runner.py grade-format --trial-dir runs/pilot_stage3/<trial_id>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_review  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNS_ROOT = REPO_ROOT / "runs"
PROMPTS_DIR = REPO_ROOT / "prompts"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_codebase(snapshot_dir: Path) -> tuple[str, str, int]:
    py_files = sorted(p for p in snapshot_dir.rglob("*.py") if ".git" not in p.parts)
    if not py_files:
        raise SystemExit(f"No .py files found under {snapshot_dir}")
    h = hashlib.sha256()
    parts: list[str] = []
    for p in py_files:
        rel = p.relative_to(snapshot_dir).as_posix()
        raw = p.read_bytes()
        h.update(rel.encode("utf-8") + b"\0" + raw + b"\0")
        lines = raw.decode("utf-8").splitlines()
        numbered = "\n".join(f"{i:4d}: {ln}" for i, ln in enumerate(lines, 1))
        parts.append(f"--- FILE: {rel} ({len(lines)} lines) ---\n{numbered}")
    return "\n\n".join(parts), h.hexdigest(), len(py_files)


def resolve_prompt_files(allow_draft: bool) -> tuple[Path, Path, bool]:
    approved_prompt = PROMPTS_DIR / "base_audit_v1.txt"
    approved_pert = PROMPTS_DIR / "perturbations_v1.json"
    if approved_prompt.is_file() and approved_pert.is_file():
        return approved_prompt, approved_pert, False
    if not allow_draft:
        raise SystemExit(
            "Expert-approved prompt files not found:\n"
            f"  - {approved_prompt}\n"
            f"  - {approved_pert}\n"
            "Review & edit the *.DRAFT.* files, save them without '.DRAFT', "
            "or pass --allow-draft for dry testing."
        )
    return (
        PROMPTS_DIR / "base_audit_v1.DRAFT.txt",
        PROMPTS_DIR / "perturbations_v1.DRAFT.json",
        True,
    )


def strip_draft_header(text: str) -> str:
    if text.lstrip().startswith("<!--"):
        end = text.find("-->")
        if end != -1:
            return text[end + 3 :].lstrip("\r\n")
    return text


def cmd_render(args: argparse.Namespace) -> None:
    prompt_path, pert_path, is_draft = resolve_prompt_files(args.allow_draft)
    snapshot_dir = args.snapshot.expanduser().resolve()

    base_template = strip_draft_header(prompt_path.read_text(encoding="utf-8"))
    pert_data = json.loads(pert_path.read_text(encoding="utf-8"))
    perts = pert_data["perturbations"]
    if args.perturbation not in perts:
        raise SystemExit(
            f"Unknown perturbation '{args.perturbation}'. Available: {sorted(perts.keys())}"
        )
    pert_entry = perts[args.perturbation]
    pert_text = pert_entry.get("text", "").strip()

    codebase, snap_sha, n_files = load_codebase(snapshot_dir)
    rendered = base_template.replace("{PERTURBATION_BLOCK}", pert_text).replace("{CODEBASE}", codebase)
    prompt_sha = sha256_bytes(rendered.encode("utf-8"))

    utc_now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trial_id = f"{utc_now}_{args.model}_{args.snapshot_label}_{args.perturbation}_r{args.rep}"
    trial_dir = RUNS_ROOT / args.exp / trial_id
    trial_dir.mkdir(parents=True, exist_ok=True)

    (trial_dir / "rendered_prompt.txt").write_text(rendered, encoding="utf-8")
    meta = {
        "trial_id": trial_id,
        "exp": args.exp,
        "model": args.model,
        "replicate": args.rep,
        "snapshot_label": args.snapshot_label,
        "snapshot_dir": str(snapshot_dir),
        "snapshot_py_files": n_files,
        "snapshot_sha256": snap_sha,
        "prompt_template": str(prompt_path.relative_to(REPO_ROOT)),
        "prompt_is_draft": is_draft,
        "perturbation_id": args.perturbation,
        "perturbation_hypothesis": pert_entry.get("hypothesis"),
        "perturbation_factor": pert_entry.get("factor"),
        "perturbation_level": pert_entry.get("level"),
        "perturbation_text": pert_text,
        "rendered_prompt_sha256": prompt_sha,
        "rendered_prompt_chars": len(rendered),
        "rendered_utc": utc_now,
        "status": "RENDERED_AWAITING_OUTPUT",
    }
    (trial_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered trial -> {trial_dir}")
    print(f"  Prompt file:  {trial_dir / 'rendered_prompt.txt'} ({len(rendered):,} chars, ~{len(rendered)//4:,} tokens)")
    print(f"  Next: save verbatim model reply to {trial_dir / 'raw_output.txt'} and run `grade-format`.")


def cmd_grade_format(args: argparse.Namespace) -> None:
    trial_dir = args.trial_dir.expanduser().resolve()
    meta_path = trial_dir / "meta.json"
    raw_path = trial_dir / "raw_output.txt"
    if not meta_path.is_file():
        raise SystemExit(f"Missing {meta_path}")
    if not raw_path.is_file():
        raise SystemExit(f"Missing {raw_path} — save verbatim model output there first.")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    snap_dir = Path(meta["snapshot_dir"])
    out_parsed = trial_dir / "parsed_review.json"
    report = validate_review.validate_file(
        raw_path, snapshot_dir=snap_dir if snap_dir.is_dir() else None, out_json=out_parsed
    )

    (trial_dir / "validation_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    meta["status"] = "VALIDATED_OK" if report["schema_valid"] else "SCHEMA_INVALID"
    meta["validated_utc"] = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    meta["schema_valid"] = report["schema_valid"]
    meta["warning_count"] = len(report["warnings"])
    meta["stats"] = report["stats"]
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    with (RUNS_ROOT / "index.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(meta) + "\n")

    print(json.dumps(report, indent=2))
    sys.exit(0 if report["schema_valid"] else 1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render controlled trial prompts & validate reviewer outputs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("render", help="Render frozen prompt + perturbation + snapshot into runs/<exp>/<trial_id>/.")
    p1.add_argument("--exp", required=True, help="Experiment name, e.g. pilot_stage3, exp1_baseline, exp2_attr")
    p1.add_argument("--model", required=True, help="Model tag, e.g. claude_fable5, gemini_neon, openai_sol62")
    p1.add_argument("--snapshot", type=Path, required=True, help="Snapshot dir (e.g. ~/calib_kernels_clean)")
    p1.add_argument("--snapshot-label", required=True, help="Short label, e.g. S_clean, S_bug5")
    p1.add_argument("--perturbation", default="BASELINE", help="Key from perturbations_v1.json")
    p1.add_argument("--rep", type=int, default=1, help="Replicate index (1..5)")
    p1.add_argument("--allow-draft", action="store_true", help="Allow *.DRAFT.* prompt files for dry tests")

    p2 = sub.add_parser("grade-format", help="Strictly validate <trial_dir>/raw_output.txt against review_schema_v1.json.")
    p2.add_argument("--trial-dir", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "render":
        cmd_render(args)
    else:
        cmd_grade_format(args)


if __name__ == "__main__":
    main()
