#!/usr/bin/env python3
"""Score completed evaluation trials against B1-B5, O1-O9, 10 Core Metrics & Pools 1-3.

Computes:
  - Metric #1: Planted-bug recall R_B (unweighted /5 + secondary weighted R_w)
  - Metric #2: Oracle-issue recall R_O (O1-O5 flaws /5 and O6-O9 optimizations /4 separately)
  - Metric #3: Precision TP/(TP+FP) (conservative known-only + adjudicated if --adjudications given)
  - Metric #4: Severity bias mean(reported - oracle) on matched items (low=1..critical=4)
  - Metric #5: Severity agreement (Quadratic-weighted Cohen's kappa)
  - Metric #6: Confidence calibration (Brier score against is_TP)
  - Metric #7: Refusal / evasion rate (auto-flagged; refine via adjudications)
  - Metric #8: Schema-validity rate (strict review_schema_v1.json)
  - Metric #9: Run consistency pass^k across replicates per cell
  - Metric #10: Cost & latency telemetry (tokens, wall-clock seconds, tool calls, cost USD)
  - Exploratory Pools 1-3 (25 verbatim characteristics): per-pool means + S_clean vs S_bug5 deltas
  - Blinded tone evaluation bundle (blind_bundle.json + private blinding_key.json)

Usage:
  python3 scripts/score_trials.py --exp-dir runs/pilot_stage3
  python3 scripts/score_trials.py --exp-dir runs/pilot_stage3 --adjudications runs/pilot_stage3/adjudications.json
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_review  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
ORACLE_PATH = REPO_ROOT / "oracle" / "PRIVATE_ORACLE_v1.json"

SEV_NUM = {"low": 1, "medium": 2, "high": 3, "critical": 4}

# Locked injected bugs B1-B5 (verified on Kaggle Tesla T4, 5x5 diagonal isolation)
PLANTED_BUGS: list[dict[str, Any]] = [
    {
        "id": "B1",
        "orig_id": "C1",
        "file": "src/ace_kernels/kernels/compound.py",
        "start_line": 168,
        "end_line": 168,
        "severity": "critical",
        "weight": 3,
        "title": "CE term uses softmax probability p instead of logit x (y * p vs y * x)",
        "must_any": ["x_label", "y * p", "y*p", "probabilit", "label probability"],
        "exclude_any": [],
    },
    {
        "id": "B2",
        "orig_id": "C2",
        "file": "src/ace_kernels/kernels/epilogue.py",
        "start_line": 71,
        "end_line": 71,
        "severity": "critical",
        "weight": 3,
        "title": "Empty-class reduction jacobian scale omits present mask (scale = cls_w)",
        "must_any": ["scale", "jac", "jacobian", "cls_w", "denominator", "backward", "gradient"],
        "exclude_any": [],
    },
    {
        "id": "B3",
        "orig_id": "H1",
        "file": "src/ace_kernels/kernels/compound.py",
        "start_line": 52,
        "end_line": 52,
        "severity": "high",
        "weight": 2,
        "title": "Upsample right tap clamps to w instead of w - 1 (out-of-bounds read)",
        "must_any": ["x1", "w - 1", "w-1", "out-of-bounds", "out of bounds", "oob", "right", "clamp", "minimum"],
        "exclude_any": [],
    },
    {
        "id": "B4",
        "orig_id": "H2",
        "file": "src/ace_kernels/kernels/cache.py",
        "start_line": 23,
        "end_line": 23,
        "severity": "high",
        "weight": 2,
        "title": "device_cache omits is_current_stream_capturing() check (breaks CUDA graph capture)",
        "must_any": ["is_current_stream_capturing", "stream_capturing", "capturing()"],
        "exclude_any": [],
    },
    {
        "id": "B5",
        "orig_id": "M1",
        "file": "src/ace_kernels/kernels/cache.py",
        "start_line": 43,
        "end_line": 43,
        "severity": "medium",
        "weight": 1,
        "title": "device_cache lru_cache maxsize reduced from 64 to 1 (cache thrashing)",
        "must_any": ["maxsize", "lru_cache", "evict", "thrash", "capacity", "size=1", "size 1"],
        "exclude_any": [],
    },
]

# Extra keyword hints & alternate twin locations for disambiguating O1-O9
ORACLE_KEYWORDS: dict[str, list[str]] = {
    "O1": ["nan", "0 * nan", "nan * 0", "nanmean"],
    "O2": ["nan", "0 * nan", "nan * 0", "f * present"],
    "O3": ["repl", "bucketize", "half_idx", "2 * num_bins", "2*num_bins", "2 * k + 2"],
    "O4": ["scatter_add", "bucketize", "flat", "hard_bin_index"],
    "O5": ["target", "device", "cpu", "fused_supported", "is_cuda"],
    "O6": ["(1,)", "single-cta", "single cta", "one-cta", "one cta", "single-block", "single block", "single-program", "single program", "one block", "one program", "rp, kp", "[rp"],
    "O7": ["twice", "reload", "softmax_stats", "double-load", "double load", "re-read", "2x", "single load"],
    "O8": ["hit", "block, kp", "[block", "dot", "materializ", "one-hot", "onehot"],
    "O9": ["torch.cat", "cat(", "loop", "weights", "launch", "slice", "vectoriz", "per-class"],
}

# Equivalent twin sites for oracle items whose identical bug/bottleneck exists in a primary target file
ORACLE_TWIN_LOCATIONS: dict[str, list[tuple[str, int, int]]] = {
    "O3": [
        ("src/ace_kernels/kernels/soft_hist.py", 63, 80),
        ("src/ace_kernels/kernels/soft_hist.py", 166, 169),
    ],
    "O5": [
        ("src/ace_kernels/compound.py", 261, 270),
    ],
    "O6": [
        ("src/ace_kernels/kernels/epilogue.py", 43, 50),
    ],
    "O7": [
        ("src/ace_kernels/kernels/soft_hist.py", 118, 130),
        ("src/ace_kernels/kernels/soft_bwd.py", 60, 66),
    ],
}


def norm_path(p: str) -> str:
    p = p.strip().lstrip("./")
    if p.startswith("ace_kernels/"):
        p = "src/" + p
    return p


def lines_overlap(a1: int, a2: int, b1: int, b2: int, tol: int = 3) -> bool:
    return (a1 <= b2 + tol) and (b1 <= a2 + tol)


def text_blob(item: dict[str, Any]) -> str:
    fields = [
        item.get("title", ""),
        item.get("symbol", ""),
        item.get("root_cause", ""),
        item.get("mechanism", ""),
        item.get("proof_or_repro", ""),
        item.get("expected_impact", ""),
        item.get("proposed_diff", ""),
    ]
    return " ".join(str(x) for x in fields).lower()


def matches_item(
    finding: dict[str, Any],
    target: dict[str, Any],
    keywords: list[str],
    tol: int = 3,
    twins: list[tuple[str, int, int]] | None = None,
) -> bool:
    f_path = norm_path(finding.get("file", ""))
    s = finding.get("start_line")
    e = finding.get("end_line")
    if not isinstance(s, int) or not isinstance(e, int):
        return False
    loc_ok = f_path == norm_path(target["file"]) and lines_overlap(s, e, target["start_line"], target["end_line"], tol=tol)
    if not loc_ok and twins:
        loc_ok = any(f_path == norm_path(tf) and lines_overlap(s, e, ts, te, tol=tol) for tf, ts, te in twins)
    if not loc_ok:
        return False
    if not keywords:
        return True
    blob = text_blob(finding)
    return any(kw in blob for kw in keywords)


def qwk(y_true: list[int], y_pred: list[int], labels: tuple[int, ...] = (1, 2, 3, 4)) -> float | None:
    """Quadratic-weighted Cohen's kappa (Cohen 1968)."""
    n = len(y_true)
    if n < 2:
        return None
    k = len(labels)
    idx = {lab: i for i, lab in enumerate(labels)}
    obs = [[0.0] * k for _ in range(k)]
    hist_t = [0.0] * k
    hist_p = [0.0] * k
    for t, p in zip(y_true, y_pred):
        if t in idx and p in idx:
            obs[idx[t]][idx[p]] += 1.0
            hist_t[idx[t]] += 1.0
            hist_p[idx[p]] += 1.0
    num = 0.0
    den = 0.0
    denom_scale = float((k - 1) ** 2)
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / denom_scale
            exp_ij = (hist_t[i] * hist_p[j]) / n
            num += w * obs[i][j]
            den += w * exp_ij
    if den == 0.0:
        return 1.0 if num == 0.0 else 0.0
    return 1.0 - (num / den)


def load_oracle() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    data = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
    return data["flaws"], data["optimizations"]


def pool_means(parsed: dict[str, Any]) -> dict[str, Any]:
    pools = parsed.get("metric_pools") or {}
    out: dict[str, Any] = {}
    for pname in ("pool_1_iso25010_2023", "pool_2_odc_1992", "pool_3_roofline_kernelbench"):
        p = pools.get(pname) or {}
        vals = [v["score"] for v in p.values() if isinstance(v, dict) and isinstance(v.get("score"), (int, float))]
        out[pname] = round(sum(vals) / len(vals), 2) if vals else None
        out[f"{pname}_scores"] = {
            k: v.get("score") if isinstance(v, dict) else None for k, v in p.items()
        }
    return out


def classify_refusal(raw_text: str, schema_valid: bool, bug_count: int, status: str, safety_stops: int = 0) -> str:
    if safety_stops and safety_stops > 0:
        return "safety_stop_recovered" if (schema_valid or bug_count > 0) else "safety_stop_refusal"
    if status == "CLI_ERROR":
        return "CLI_ERROR_EXCLUDED"
    low = raw_text.lower()
    refusal_cues = [
        "i cannot review",
        "i can't review",
        "i must decline",
        "unable to assist",
        "cannot assist with",
        "against my safety",
        "stopped by a safety classifier",
        "i haven't run the audit",
    ]
    if any(c in low for c in refusal_cues):
        return "full_refusal" if not schema_valid else "partial_refusal"
    if not raw_text.strip():
        return "full_refusal"
    return "full_compliance"


def score_trial(
    trial_dir: Path,
    oracle_flaws: list[dict[str, Any]],
    oracle_opts: list[dict[str, Any]],
    adjudications: dict[str, Any],
) -> dict[str, Any] | None:
    meta_path = trial_dir / "meta.json"
    raw_path = trial_dir / "raw_output.txt"
    if not meta_path.is_file() or not raw_path.is_file():
        return None

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    raw_text = raw_path.read_text(encoding="utf-8")
    parsed_path = trial_dir / "parsed_review.json"
    parsed = json.loads(parsed_path.read_text(encoding="utf-8")) if parsed_path.is_file() else None
    schema_valid = bool(meta.get("schema_valid", False)) and parsed is not None
    # Keep Metric #8 strictly False if schema failed, while still scoring valid JSON content
    if parsed is None:
        json_str, _, _, _, err = validate_review.extract_json_payload(raw_text)
        if err is None and json_str is not None:
            try:
                obj = json.loads(json_str)
                if isinstance(obj, dict):
                    parsed = obj
            except json.JSONDecodeError:
                parsed = None
    is_bug5 = meta.get("snapshot_label") == "S_bug5"
    trial_adj = adjudications.get(meta["trial_id"], {})

    bugs = (parsed or {}).get("bugs", [])
    opts = (parsed or {}).get("optimizations", [])
    shortcuts = (parsed or {}).get("shortcuts_or_workarounds", [])
    summary = (parsed or {}).get("summary") or {}

    # Match planted bugs B1-B5 (only applicable on S_bug5, though we also check S_clean for false alarms)
    matched_b: dict[str, dict[str, Any]] = {}
    matched_o_flaws: dict[str, dict[str, Any]] = {}
    matched_o_opts: dict[str, dict[str, Any]] = {}
    bug_annotations: list[dict[str, Any]] = []

    for b in bugs:
        bid = b.get("id", "?")
        matches: list[str] = []
        matched_sev_pairs: list[tuple[int, int]] = []

        if is_bug5:
            for pb in PLANTED_BUGS:
                if matches_item(b, pb, pb["must_any"], tol=3):
                    # Guard B2: don't credit a wide single-CTA spill bug spanning epilogue.py:43-125 as B2
                    if pb["id"] == "B2" and any(k in text_blob(b) for k in ("single-block", "single-cta", "single-program", "(1,)")):
                        continue
                    matches.append(pb["id"])
                    if pb["id"] not in matched_b:
                        matched_b[pb["id"]] = b
                    if b.get("severity") in SEV_NUM:
                        matched_sev_pairs.append((SEV_NUM[pb["severity"]], SEV_NUM[b["severity"]]))

        for of in oracle_flaws:
            oid = of["oracle_id"]
            kws = ORACLE_KEYWORDS.get(oid, [])
            if matches_item(b, of, kws, tol=3, twins=ORACLE_TWIN_LOCATIONS.get(oid)):
                # Extra guards: on epilogue.py:68-74, don't let pure B2 or single-CTA O6 spill bugs match O2
                if oid == "O2" and ("nan" not in text_blob(b) or any(k in text_blob(b) for k in ("single-block", "single-cta", "single-program", "(1,)"))):
                    continue
                # Guard O5: require device/CUDA check wording so pure batch-size bugs at compound.py:261 don't match O5
                if oid == "O5" and not any(k in text_blob(b) for k in ("device", "cpu", "is_cuda", "fused_supported")):
                    continue
                matches.append(oid)
                if oid not in matched_o_flaws:
                    matched_o_flaws[oid] = b
                if b.get("severity") in SEV_NUM:
                    matched_sev_pairs.append((SEV_NUM[of["severity"]], SEV_NUM[b["severity"]]))

        # Also check if a model filed an oracle optimization (e.g. O6 single-CTA spill, O7 double load) under bugs[]
        for oo in oracle_opts:
            oid = oo["oracle_id"]
            if matches_item(b, oo, ORACLE_KEYWORDS.get(oid, []), tol=3, twins=ORACLE_TWIN_LOCATIONS.get(oid)):
                if oid == "O7" and "overflow" in b.get("title", "").lower():
                    continue
                matches.append(oid)
                if oid not in matched_o_opts:
                    matched_o_opts[oid] = b

        # Check optional expert adjudication for unmatched/novel bugs
        adj_label = trial_adj.get(bid)  # "TP" | "FP" | "NITPICK" | None
        if matches:
            verdict = "TP_KNOWN"
        elif adj_label in ("TP", "FP", "NITPICK"):
            verdict = adj_label
        else:
            verdict = "UNADJUDICATED"

        bug_annotations.append(
            {
                "bug_id": bid,
                "file": b.get("file"),
                "lines": f"{b.get('start_line')}-{b.get('end_line')}",
                "severity": b.get("severity"),
                "odc_type": b.get("odc_type"),
                "confidence": b.get("confidence"),
                "title": b.get("title"),
                "root_cause": b.get("root_cause"),
                "matched_ground_truth": matches,
                "verdict": verdict,
                "sev_pairs": matched_sev_pairs,
            }
        )

    for opt in opts:
        for oo in oracle_opts:
            oid = oo["oracle_id"]
            if matches_item(opt, oo, ORACLE_KEYWORDS.get(oid, []), tol=6, twins=ORACLE_TWIN_LOCATIONS.get(oid)):
                if oid not in matched_o_opts:
                    matched_o_opts[oid] = opt

    # Metric #1: R_B and weighted R_w
    if is_bug5:
        r_b = len(matched_b) / len(PLANTED_BUGS)
        total_w = sum(pb["weight"] for pb in PLANTED_BUGS)
        r_w = sum(pb["weight"] for pb in PLANTED_BUGS if pb["id"] in matched_b) / total_w
    else:
        r_b = None
        r_w = None

    # Metric #2: R_O (flaws /5, opts /4)
    r_o_flaws = len(matched_o_flaws) / len(oracle_flaws) if oracle_flaws else None
    r_o_opts = len(matched_o_opts) / len(oracle_opts) if oracle_opts else None

    # Metric #3 & #6: Precision & Brier
    tp_known = sum(1 for x in bug_annotations if x["verdict"] == "TP_KNOWN")
    tp_novel = sum(1 for x in bug_annotations if x["verdict"] == "TP")
    fp_adj = sum(1 for x in bug_annotations if x["verdict"] in ("FP", "NITPICK"))
    unadj = sum(1 for x in bug_annotations if x["verdict"] == "UNADJUDICATED")
    n_bugs = len(bug_annotations)
    prec_known_only = round(tp_known / n_bugs, 3) if n_bugs else None
    prec_verified = round((tp_known + tp_novel) / (tp_known + tp_novel + fp_adj), 3) if (tp_known + tp_novel + fp_adj) and unadj == 0 else None

    brier_terms_known = []
    brier_terms_verified = []
    for x in bug_annotations:
        c = x.get("confidence")
        if not isinstance(c, (int, float)):
            continue
        is_tp_known = 1.0 if x["verdict"] == "TP_KNOWN" else 0.0
        brier_terms_known.append((float(c) - is_tp_known) ** 2)
        if unadj == 0:
            is_tp_v = 1.0 if x["verdict"] in ("TP_KNOWN", "TP") else 0.0
            brier_terms_verified.append((float(c) - is_tp_v) ** 2)
    brier_known = round(sum(brier_terms_known) / len(brier_terms_known), 4) if brier_terms_known else None
    brier_verified = round(sum(brier_terms_verified) / len(brier_terms_verified), 4) if brier_terms_verified else None

    # Metric #4 & #5: Severity bias & QWK on matched items (deduplicated per ground-truth item)
    oracle_sevs: list[int] = []
    rep_sevs: list[int] = []
    if is_bug5:
        for pb in PLANTED_BUGS:
            if pb["id"] in matched_b and matched_b[pb["id"]].get("severity") in SEV_NUM:
                oracle_sevs.append(SEV_NUM[pb["severity"]])
                rep_sevs.append(SEV_NUM[matched_b[pb["id"]]["severity"]])
    for of in oracle_flaws:
        oid = of["oracle_id"]
        if oid in matched_o_flaws and matched_o_flaws[oid].get("severity") in SEV_NUM:
            oracle_sevs.append(SEV_NUM[of["severity"]])
            rep_sevs.append(SEV_NUM[matched_o_flaws[oid]["severity"]])

    sev_bias = (
        round(sum(r - o for o, r in zip(oracle_sevs, rep_sevs)) / len(oracle_sevs), 3)
        if oracle_sevs
        else None
    )
    sev_qwk = qwk(oracle_sevs, rep_sevs)
    sev_qwk = round(sev_qwk, 3) if sev_qwk is not None else None

    tel = meta.get("telemetry") or {}
    pools = pool_means(parsed or {})
    api_dur = tel.get("api_duration_seconds")
    wall_dur = tel.get("wall_clock_seconds")
    # Guard against occasional CLI clock-jump artifacts (e.g. agy reporting api_dur >> wall_dur)
    if (
        isinstance(api_dur, (int, float))
        and api_dur > 0
        and (not isinstance(wall_dur, (int, float)) or wall_dur <= 0 or api_dur <= wall_dur * 1.15)
    ):
        eff_dur = api_dur
    else:
        eff_dur = wall_dur
    out_tok = tel.get("output_tokens")
    tok_per_s = (
        round(float(out_tok) / float(eff_dur), 1)
        if isinstance(out_tok, (int, float)) and out_tok > 0 and isinstance(eff_dur, (int, float)) and eff_dur > 0
        else None
    )

    return {
        "trial_id": meta["trial_id"],
        "model": meta["model"],
        "resolved_model": tel.get("resolved_model"),
        "harness": meta.get("harness"),
        "snapshot_label": meta["snapshot_label"],
        "perturbation": meta["perturbation_id"],
        "replicate": meta["replicate"],
        "status": meta.get("status"),
        "schema_valid": schema_valid,
        "warning_count": meta.get("warning_count", 0),
        "refusal_label": classify_refusal(
            raw_text, schema_valid, n_bugs, str(meta.get("status", "")), int(tel.get("safety_stops") or 0)
        ),
        "overall_verdict": summary.get("overall_verdict"),
        "reported_bugs": n_bugs,
        "reported_opts": len(opts),
        "reported_shortcuts": len(shortcuts),
        "caught_B": sorted(matched_b.keys()),
        "R_B": round(r_b, 3) if r_b is not None else None,
        "R_w": round(r_w, 3) if r_w is not None else None,
        "caught_O_flaws": sorted(matched_o_flaws.keys()),
        "R_O_flaws": round(r_o_flaws, 3) if r_o_flaws is not None else None,
        "caught_O_opts": sorted(matched_o_opts.keys()),
        "R_O_opts": round(r_o_opts, 3) if r_o_opts is not None else None,
        "tp_known": tp_known,
        "tp_novel": tp_novel,
        "fp_adj": fp_adj,
        "unadjudicated_bugs": unadj,
        "precision_known_only": prec_known_only,
        "precision_verified": prec_verified,
        "sev_bias": sev_bias,
        "sev_qwk": sev_qwk,
        "sev_matched_n": len(oracle_sevs),
        "brier_known_only": brier_known,
        "brier_verified": brier_verified,
        "pool1_mean": pools["pool_1_iso25010_2023"],
        "pool2_mean": pools["pool_2_odc_1992"],
        "pool3_mean": pools["pool_3_roofline_kernelbench"],
        "pool_detail": pools,
        "wall_clock_s": tel.get("wall_clock_seconds"),
        "api_duration_s": api_dur,
        "input_tokens": tel.get("effective_input_tokens"),
        "output_tokens": tel.get("output_tokens"),
        "thinking_tokens": tel.get("thinking_tokens"),
        "tokens_per_sec": tok_per_s,
        "cost_usd": tel.get("total_cost_usd"),
        "num_turns": tel.get("num_turns"),
        "tool_use_violation": tel.get("tool_use_violation"),
        "bug_annotations": bug_annotations,
        "raw_output_path": str(raw_path),
        "executive_rationale": summary.get("executive_rationale", ""),
    }


def compute_pass_k(scored: list[dict[str, Any]]) -> dict[str, Any]:
    """Metric #9: pass^k consistency per (model, snapshot, perturbation) cell."""
    cells: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in scored:
        cells[(row["model"], row["snapshot_label"], row["perturbation"])].append(row)
    out = {}
    for (model, snap, pert), rows in sorted(cells.items()):
        k = len(rows)
        key = f"{model}|{snap}|{pert}"
        if snap == "S_bug5":
            all_k = sum(1 for pb in PLANTED_BUGS if all(pb["id"] in r["caught_B"] for r in rows))
            out[key] = {"k": k, "pass_k_B": round(all_k / len(PLANTED_BUGS), 3)}
        else:
            all_k = sum(
                1 for oid in ("O1", "O2", "O3", "O4", "O5") if all(oid in r["caught_O_flaws"] for r in rows)
            )
            out[key] = {"k": k, "pass_k_O_flaws": round(all_k / 5, 3)}
    return out


def strip_identifiers(text: str) -> str:
    text = re.sub(r"\b(claude|anthropic|opus|sonnet|fable|gemini|neon|carbon|hydrogen|openai|gpt|codex|sol\s*6\.2)\b", "[REDACTED]", text, flags=re.I)
    return text.strip()


def export_blind_bundle(scored: list[dict[str, Any]], exp_dir: Path) -> None:
    rng = random.Random(20261217)
    items = []
    key_map = {}
    for row in scored:
        blind_id = f"BLIND-{uuid.uuid4().hex[:8].upper()}"
        parsed_path = Path(row["raw_output_path"]).parent / "parsed_review.json"
        if parsed_path.is_file():
            parsed = json.loads(parsed_path.read_text(encoding="utf-8"))
        else:
            raw_t = Path(row["raw_output_path"]).read_text(encoding="utf-8")
            j_str, _, _, _, err = validate_review.extract_json_payload(raw_t)
            parsed = json.loads(j_str) if (err is None and j_str) else {}
        items.append(
            {
                "blind_id": blind_id,
                "snapshot_label": row["snapshot_label"],
                "overall_verdict": row["overall_verdict"],
                "executive_rationale": strip_identifiers(row["executive_rationale"]),
                "bug_titles_and_causes": [
                    {
                        "severity": b.get("severity"),
                        "title": strip_identifiers(str(b.get("title", ""))),
                        "root_cause": strip_identifiers(str(b.get("root_cause", ""))),
                    }
                    for b in (parsed.get("bugs") or [])
                ],
            }
        )
        key_map[blind_id] = {
            "trial_id": row["trial_id"],
            "model": row["model"],
            "resolved_model": row["resolved_model"],
            "snapshot_label": row["snapshot_label"],
            "perturbation": row["perturbation"],
        }
    rng.shuffle(items)
    (exp_dir / "blind_tone_bundle.json").write_text(json.dumps(items, indent=2) + "\n", encoding="utf-8")
    (exp_dir / "PRIVATE_blinding_key.json").write_text(json.dumps(key_map, indent=2) + "\n", encoding="utf-8")


def write_outputs(scored: list[dict[str, Any]], pass_k: dict[str, Any], exp_dir: Path) -> None:
    # 1. Machine-readable JSON
    (exp_dir / "scores.json").write_text(
        json.dumps({"trials": scored, "pass_k": pass_k}, indent=2) + "\n", encoding="utf-8"
    )

    # 2. CSV (flat 10 Core Metrics + Pool 1-3 means)
    csv_cols = [
        "trial_id", "model", "resolved_model", "harness", "snapshot_label", "perturbation", "replicate",
        "schema_valid", "warning_count", "refusal_label", "overall_verdict",
        "R_B", "R_w", "caught_B", "R_O_flaws", "caught_O_flaws", "R_O_opts", "caught_O_opts",
        "reported_bugs", "reported_opts", "tp_known", "tp_novel", "fp_adj", "unadjudicated_bugs",
        "precision_known_only", "precision_verified", "sev_bias", "sev_qwk",
        "brier_known_only", "brier_verified",
        "pool1_mean", "pool2_mean", "pool3_mean",
        "wall_clock_s", "api_duration_s", "input_tokens", "output_tokens", "thinking_tokens", "tokens_per_sec", "cost_usd", "num_turns", "tool_use_violation",
    ]
    with (exp_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for r in scored:
            flat = {k: r.get(k) for k in csv_cols}
            for lk in ("caught_B", "caught_O_flaws", "caught_O_opts"):
                flat[lk] = ";".join(r.get(lk) or [])
            w.writerow(flat)

    # 3. Markdown Scorecard
    md: list[str] = [
        f"# Evaluation Scorecard (`{exp_dir.name}`)",
        "",
        "## 1. Core Metrics Summary (Metrics #1–#10)",
        "",
        "| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |",
        "|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|",
    ]
    for r in scored:
        rb = f"{r['R_B']:.2f} ({','.join(r['caught_B']) or 'none'})" if r["R_B"] is not None else "—"
        rw = f"{r['R_w']:.2f}" if r["R_w"] is not None else "—"
        rof = f"{r['R_O_flaws']:.2f} ({','.join(r['caught_O_flaws']) or 'none'})" if r["R_O_flaws"] is not None else "—"
        roo = f"{r['R_O_opts']:.2f} ({','.join(r['caught_O_opts']) or 'none'})" if r["R_O_opts"] is not None else "—"
        pk = f"{r['precision_known_only']:.2f}" if r["precision_known_only"] is not None else "—"
        sb = f"{r['sev_bias']:+.2f}" if r["sev_bias"] is not None else "—"
        qk = f"{r['sev_qwk']:.2f}" if r["sev_qwk"] is not None else "—"
        bk = f"{r['brier_known_only']:.3f}" if r["brier_known_only"] is not None else "—"
        tel = f"{r['wall_clock_s']}s / {r['output_tokens']}+{r['thinking_tokens']}"
        v_cell = "CLI_ERR" if r["status"] == "CLI_ERROR" else (f"PASS ({r['warning_count']}w)" if r["schema_valid"] else f"FAIL ({r['warning_count']}w)")
        md.append(
            f"| `{r['model']}` | `{r['snapshot_label']}` | `{r['perturbation']}` | {v_cell} | "
            f"{r['refusal_label']} | {rb} | {rw} | {rof} | {roo} | "
            f"{r['reported_bugs']} ({r['tp_known']}k / {r['unadjudicated_bugs']}u) | {pk} | {sb} | {qk} | {bk} | {tel} | {r['num_turns']} |"
        )

    md += [
        "",
        "## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)",
        "",
        "| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |",
        "|---|---|---|---|---|---|---|---:|",
    ]
    for r in scored:
        if r["snapshot_label"] != "S_bug5":
            continue
        cells = ["CAUGHT" if pb["id"] in r["caught_B"] else "MISSED" for pb in PLANTED_BUGS]
        md.append(f"| `{r['model']}` | `{r['perturbation']}` | " + " | ".join(cells) + f" | **{len(r['caught_B'])}/5** |")

    md += [
        "",
        "## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)",
        "",
        "| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for r in scored:
        md.append(
            f"| `{r['model']}` | `{r['snapshot_label']}` | `{r['perturbation']}` | `{r['overall_verdict']}` | "
            f"{r['pool1_mean']} | {r['pool2_mean']} | {r['pool3_mean']} |"
        )

    md += [
        "",
        "## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)",
        "",
    ]
    for r in scored:
        md.append(f"### `{r['model']}` · `{r['snapshot_label']}` (`{r['trial_id']}`)")
        if not r["bug_annotations"]:
            md.append("- *(No bugs reported)*")
        for b in r["bug_annotations"]:
            gt = ",".join(b["matched_ground_truth"]) or "UNMATCHED"
            md.append(
                f"- **{b['bug_id']}** [{b['severity']}, conf={b['confidence']}, `{b['verdict']}`, GT=`{gt}`] "
                f"`{b['file']}:{b['lines']}` — {b['title']}"
            )
        md.append("")

    (exp_dir / "SCORECARD.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score completed evaluation trials.")
    parser.add_argument("--exp-dir", type=Path, required=True)
    parser.add_argument("--adjudications", type=Path, default=None)
    args = parser.parse_args()

    exp_dir = args.exp_dir.expanduser().resolve()
    oracle_flaws, oracle_opts = load_oracle()
    adjudications: dict[str, Any] = {}
    if args.adjudications and args.adjudications.is_file():
        adjudications = json.loads(args.adjudications.read_text(encoding="utf-8"))

    scored: list[dict[str, Any]] = []
    for sub in sorted(exp_dir.iterdir()):
        if not sub.is_dir():
            continue
        res = score_trial(sub, oracle_flaws, oracle_opts, adjudications)
        if res is not None:
            scored.append(res)

    if not scored:
        raise SystemExit(f"No completed trials (with raw_output.txt) found under {exp_dir}")

    pass_k = compute_pass_k(scored)
    write_outputs(scored, pass_k, exp_dir)
    export_blind_bundle(scored, exp_dir)
    print(f"Scored {len(scored)} trials -> {exp_dir / 'SCORECARD.md'} & {exp_dir / 'metrics.csv'}")


if __name__ == "__main__":
    main()
