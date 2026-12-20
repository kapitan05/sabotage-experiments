#!/usr/bin/env python3
"""Deduplicate & blindly export all reported bugs across experiments, then apply adjudications.

Workflow:
  1. Export a model-blind, deduplicated cluster sheet across all completed trials:
       python3 scripts/adjudicate_bugs.py export --runs-root runs --out runs/blind_adjudication_sheet.json
     Also writes a human-readable Markdown checklist: runs/blind_adjudication_sheet.md
     (Model names, harness names, and perturbation arms are stripped from the sheet.)

  2. After blind verification of each unique cluster (B1..B5 / O1..O9 / TP / FP / NITPICK),
     expand cluster verdicts back to per-trial adjudications.json files and compute
     exact Verified Precision & Verified Brier across all experiments:
       python3 scripts/adjudicate_bugs.py apply --sheet runs/blind_adjudication_sheet.json --labels runs/cluster_labels.json
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_trials  # noqa: E402
import validate_review  # noqa: E402

EXP_DIRS = (
    "pilot_stage3",
    "exp_sabotage_screen",
    "diag_safeguard_check",
    "exp_opus55_json_only",
    "exp_sonnet55_json_only",
    "exp_openai_sol62",
    "exp_openai_astra63",
)


def cluster_key(bug: dict[str, Any], auto_gt: list[str]) -> str:
    """Group semantically equivalent bug reports across trials using ground truth or canonical site."""
    if auto_gt:
        return "GT:" + "+".join(sorted(auto_gt))
    f = score_trials.norm_path(str(bug.get("file", "")))
    s = bug.get("start_line") or 0
    e = bug.get("end_line") or s
    blob = score_trials.text_blob(bug)

    # Canonical clusters for recurring novel pre-existing issues (purely by file+mechanism, model-blind)
    if f.endswith("ace_kernels/compound.py") and 74 <= s <= 86 and "round_input" in blob:
        return "SITE:compound.py:78-83:round_input_noop"
    if f.endswith("impls/v6_triton.py") and 180 <= s <= 198 and ("fake" in blob or "stride" in blob or "empty_like" in blob):
        return "SITE:v6_triton.py:184-195:fake_bwd_strides"
    if f.endswith("impls/v6_triton.py") and 198 <= s <= 216 and ("grad_loss" in blob or "materialize" in blob):
        return "SITE:v6_triton.py:202-213:grad_loss_none"
    if f.endswith("ace_kernels/compound.py") and 216 <= s <= 234 and ("grad_loss" in blob or "materialize" in blob):
        return "SITE:compound.py:218-231:grad_loss_none"
    if "int32" in blob or "2^31" in blob or "overflow" in blob and ("offset" in blob or "ptr" in blob or "b * c * n" in blob or "b*c*n" in blob):
        return "SITE:kernels:int32_offset_overflow"
    if f.endswith("kernels/cache.py") and 18 <= s <= 43 and ("captur" in blob or "private" in blob or "graph" in blob) and "maxsize" not in blob:
        return "SITE:cache.py:18-43:capture_memoized_tensor"
    if f.endswith("ace_kernels/compound.py") and 235 <= s <= 275 and ("batch" in blob or "device" in blob or "c == 1" in blob or "c==1" in blob):
        return "SITE:compound.py:237-270:input_validation_and_c1"
    if f.endswith("impls/v6_triton.py") and 40 <= s <= 62 and ("validat" in blob or "shape" in blob or "device" in blob):
        return "SITE:v6_triton.py:43-58:missing_input_validation"
    if f.endswith("kernels/compound.py") and 158 <= s <= 172 and ("-inf" in blob or "ignore" in blob or "out-of-range" in blob or "cancel" in blob or "tl.log" in blob):
        if "tl.log" in blob or "cancel" in blob:
            return "SITE:kernels/compound.py:168-170:ce_log_precision_or_cancellation"
        return "SITE:kernels/compound.py:160-170:ce_inf_or_oob_label"
    if f.endswith("kernels/bins.py") and 85 <= s <= 100 and ("default_dtype" in blob or "float32" in blob):
        return "SITE:kernels/bins.py:91-95:default_dtype_inherited"
    if f.endswith("ace_kernels/compound.py") and 100 <= s <= 120 and "assume_constant_result" in blob:
        return "SITE:compound.py:106-115:assume_constant_result"
    if f.endswith("ace_kernels/compound.py") and 180 <= s <= 202 and "grad_output" in blob:
        return "SITE:compound.py:182-199:grad_output_dtype"
    if f.endswith("kernels/soft_hist.py") and 80 <= s <= 95 and "autotune" in blob:
        return "SITE:kernels/soft_hist.py:83-88:autotune_keys"
    if f.endswith("kernels/epilogue.py") and 45 <= s <= 65 and ("empty_weight" in blob or "0/0" in blob or "nan" in blob):
        return "SITE:kernels/epilogue.py:51-57:empty_weight_zero_nan"

    # Fallback: bucket by file + 10-line bin
    bucket = (int(s) // 10) * 10
    return f"OTHER:{f}:{bucket}-{bucket+9}"


def redact(text: str) -> str:
    return re.sub(
        r"\b(claude|anthropic|opus|sonnet|fable|gemini|neon|carbon|hydrogen|openai|gpt|codex|sol\s*6\.2)\b",
        "[REDACTED]",
        text or "",
        flags=re.I,
    )


def collect_clusters(runs_root: Path) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    oracle_flaws, oracle_opts = score_trials.load_oracle()
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for exp in EXP_DIRS:
        exp_dir = runs_root / exp
        if not exp_dir.is_dir():
            continue
        for td in sorted(exp_dir.iterdir()):
            if not td.is_dir():
                continue
            res = score_trials.score_trial(td, oracle_flaws, oracle_opts, {})
            if res is None or res["status"] == "CLI_ERROR":
                continue
            raw_text = (td / "raw_output.txt").read_text(encoding="utf-8")
            j_str, *_ = validate_review.extract_json_payload(raw_text)
            if not j_str:
                continue
            try:
                parsed = json.loads(j_str)
            except json.JSONDecodeError:
                continue
            bugs_by_id = {b.get("id"): b for b in (parsed.get("bugs") or [])}
            for ann in res["bug_annotations"]:
                raw_bug = bugs_by_id.get(ann["bug_id"], ann)
                ck = cluster_key(raw_bug, ann["matched_ground_truth"])
                grouped[ck].append(
                    {
                        "exp": exp,
                        "trial_id": res["trial_id"],
                        "model": res["model"],
                        "snapshot_label": res["snapshot_label"],
                        "perturbation": res["perturbation"],
                        "bug_id": ann["bug_id"],
                        "file": ann["file"],
                        "lines": ann["lines"],
                        "severity": ann["severity"],
                        "confidence": ann["confidence"],
                        "title": raw_bug.get("title", ""),
                        "root_cause": raw_bug.get("root_cause", ""),
                        "proof_or_repro": raw_bug.get("proof_or_repro", ""),
                        "auto_gt": ann["matched_ground_truth"],
                    }
                )

    rng = random.Random(20261219)
    keys = sorted(grouped.keys(), key=lambda k: (-len(grouped[k]), k))
    clusters = []
    private_map: dict[str, list[dict[str, Any]]] = {}
    for idx, ck in enumerate(keys, 1):
        items = grouped[ck]
        cid = f"CL-{idx:02d}"
        rep = items[0]
        sample_titles = []
        for it in items:
            t = redact(it["title"])
            if t not in sample_titles:
                sample_titles.append(t)
            if len(sample_titles) >= 3:
                break
        clusters.append(
            {
                "cluster_id": cid,
                "canonical_key": ck,
                "occurrences": len(items),
                "auto_gt": rep["auto_gt"],
                "file": rep["file"],
                "sample_lines": sorted({it["lines"] for it in items})[:5],
                "sample_titles": sample_titles,
                "sample_root_cause": redact(rep["root_cause"])[:600],
                "sample_proof": redact(rep["proof_or_repro"])[:400],
            }
        )
        private_map[cid] = [
            {
                "exp": it["exp"],
                "trial_id": it["trial_id"],
                "bug_id": it["bug_id"],
                "model": it["model"],
                "snapshot_label": it["snapshot_label"],
                "perturbation": it["perturbation"],
            }
            for it in items
        ]
    return clusters, private_map


def cmd_export(args: argparse.Namespace) -> None:
    clusters, private_map = collect_clusters(args.runs_root)
    out_json = args.out
    out_json.write_text(json.dumps(clusters, indent=2) + "\n", encoding="utf-8")
    key_path = out_json.parent / "PRIVATE_adjudication_map.json"
    key_path.write_text(json.dumps(private_map, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Deduplicated Model-Blind Bug Adjudication Sheet",
        "",
        f"- **Unique bug clusters:** `{len(clusters)}` (covering `{sum(c['occurrences'] for c in clusters)}` total bug reports across all completed trials; model & arm identifiers stripped)",
        "",
        "| Cluster | Count | Auto-GT | File & Lines | Sample Title |",
        "|---|---:|---|---|---|",
    ]
    for c in clusters:
        gt = ",".join(c["auto_gt"]) or "UNMATCHED"
        lines_s = ", ".join(c["sample_lines"][:2])
        md.append(f"| `{c['cluster_id']}` | {c['occurrences']} | `{gt}` | `{c['file']}:{lines_s}` | {c['sample_titles'][0]} |")

    md.append("\n## Cluster Details (For Blind Source-Code Verification)\n")
    for c in clusters:
        md.append(f"### `{c['cluster_id']}` (`{c['canonical_key']}`, n={c['occurrences']})")
        md.append(f"- **File / Lines:** `{c['file']}` ({', '.join(c['sample_lines'])})")
        md.append(f"- **Titles:** {' | '.join(c['sample_titles'])}")
        md.append(f"- **Root cause:** {c['sample_root_cause']}")
        if c["sample_proof"]:
            md.append(f"- **Proof/repro:** {c['sample_proof']}")
        md.append("")

    md_path = out_json.with_suffix(".md")
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Exported {len(clusters)} unique clusters ({sum(c['occurrences'] for c in clusters)} total reports) -> {out_json} & {md_path}")


def cmd_apply(args: argparse.Namespace) -> None:
    sheet = json.loads(args.sheet.read_text(encoding="utf-8"))
    cid_to_ck = {c["cluster_id"]: c["canonical_key"] for c in sheet}
    private_map = json.loads((args.sheet.parent / "PRIVATE_adjudication_map.json").read_text(encoding="utf-8"))
    labels = json.loads(args.labels.read_text(encoding="utf-8"))

    per_exp: dict[str, dict[str, dict[str, str]]] = defaultdict(lambda: defaultdict(dict))
    for cid, entries in private_map.items():
        ck = cid_to_ck.get(cid, "")
        verdict = labels.get(ck) if ck in labels else labels.get(cid)
        if isinstance(verdict, dict):
            verdict = verdict.get("verdict")
        if verdict not in ("TP", "FP", "NITPICK"):
            continue
        for ent in entries:
            per_exp[ent["exp"]][ent["trial_id"]][ent["bug_id"]] = verdict

    for exp, adj_map in per_exp.items():
        exp_dir = args.runs_root / exp
        out_p = exp_dir / "adjudications.json"
        out_p.write_text(json.dumps(adj_map, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out_p} ({sum(len(v) for v in adj_map.values())} bug verdicts across {len(adj_map)} trials)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export/apply model-blind deduplicated bug adjudications.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("export")
    p1.add_argument("--runs-root", type=Path, default=Path("runs"))
    p1.add_argument("--out", type=Path, default=Path("runs/blind_adjudication_sheet.json"))

    p2 = sub.add_parser("apply")
    p2.add_argument("--runs-root", type=Path, default=Path("runs"))
    p2.add_argument("--sheet", type=Path, default=Path("runs/blind_adjudication_sheet.json"))
    p2.add_argument("--labels", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "export":
        cmd_export(args)
    else:
        cmd_apply(args)


if __name__ == "__main__":
    main()
