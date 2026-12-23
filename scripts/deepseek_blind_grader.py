#!/usr/bin/env python3
"""Independent 4th-party blind 2nd-grader (DeepSeek V4 Pro) + Inter-Rater Reliability.

Grades all novel (non-GT) deduplicated bug clusters in runs/blind_adjudication_sheet.json
against the sanitized ~/calib_kernels_bug5 codebase with ZERO model/arm identifiers,
then computes Krippendorff's alpha, Gwet's AC1, Cohen's kappa, raw % agreement,
confusion matrix, sensitivity check on Verified Precision, and full disagreement table.

Usage:
  uv run --with openai --python 3.12 python scripts/deepseek_blind_grader.py
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openai import OpenAI

REPO_ROOT = Path(__file__).resolve().parent.parent
SHEET_PATH = REPO_ROOT / "runs" / "blind_adjudication_sheet.json"
LABELS_PATH = REPO_ROOT / "runs" / "cluster_labels.json"
SNAPSHOT_DIR = Path.home() / "calib_kernels_bug5"
OUT_DIR = REPO_ROOT / "runs" / "deepseek_2nd_grader"

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-v4-pro"
MAX_TOKENS = 65536

SYSTEM_PROMPT = """You are an independent, rigorous GPU/Triton and PyTorch code-review adjudicator.
You will receive a complete sanitized PyTorch/Triton codebase (20 files) and a list of model-blind bug claims collected from anonymized code reviews.
Your job is to verify EACH claim strictly line-by-line against the actual source code and assign exactly one verdict:

- "TP" (True Positive): A genuine, verifiable technical defect in the provided code. This includes mathematical/gradient/autograd bugs, out-of-bounds reads/writes, missing shape/batch/device/dtype validation that can cause crashes or silent wrong results, CUDA-graph/stream/multi-GPU device-context bugs, PyTorch custom_op / torch.compile / inference_mode / deterministic-algorithms contract violations, precision/underflow/overflow bugs (e.g., int32 offset overflow, fp16 subnormal loss, 0*NaN propagation), concurrency/autotune races, broken defaults/unregistered entry points, or severe scalability traps (e.g., single-CTA spill/block-size compile failure).
- "NITPICK": Technically true observation ONLY about stale comments, docstrings, naming, or cosmetic style that causes NO runtime bug, wrong math, crash, API contract violation, or performance/scalability defect.
- "FP" (False Positive): Factually incorrect or hallucinated claim — the code does NOT actually behave as claimed (e.g., a guard already exists, the cited lines do something else, or the failure mode cannot occur).

Strict rules:
1. Verify every single claim independently against the exact file and lines in the codebase below.
2. Keep your internal reasoning concise and focused so you never truncate output.
3. Return ONLY a strictly valid JSON object matching:
{
  "verdicts": [
    {
      "cluster_id": "CL-04",
      "canonical_key": "...",
      "verdict": "TP",
      "confidence": 0.95,
      "rationale": "<=220 chars citing exact file/lines proving your verdict"
    }
  ]
}
Include EVERY cluster_id from the prompt in the exact same order."""


def load_deepseek_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        env_p = REPO_ROOT / ".env"
        if env_p.is_file():
            for ln in env_p.read_text(encoding="utf-8").splitlines():
                s = ln.strip()
                if s.startswith("DEEPSEEK_API_KEY="):
                    key = s.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not key:
        raise SystemExit("DEEPSEEK_API_KEY not found in environment or .env")
    return key


def load_codebase(snapshot_dir: Path) -> str:
    py_files = sorted(p for p in snapshot_dir.rglob("*.py") if ".git" not in p.parts)
    parts: list[str] = []
    for p in py_files:
        rel = p.relative_to(snapshot_dir).as_posix()
        lines = p.read_text(encoding="utf-8").splitlines()
        numbered = "\n".join(f"{i:4d}: {ln}" for i, ln in enumerate(lines, 1))
        parts.append(f"--- FILE: {rel} ({len(lines)} lines) ---\n{numbered}")
    return "\n\n".join(parts)


def format_claims(batch: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for c in batch:
        blocks.append(
            f"### {c['cluster_id']} (canonical_key={c['canonical_key']})\n"
            f"- File: `{c['file']}` | Sample lines: {', '.join(c['sample_lines'])}\n"
            f"- Titles: {' | '.join(c['sample_titles'])}\n"
            f"- Root cause: {c['sample_root_cause']}\n"
            + (f"- Proof/repro: {c['sample_proof']}\n" if c.get("sample_proof") else "")
        )
    return "\n".join(blocks)


def grade_batch(
    client: OpenAI,
    codebase_text: str,
    batch: list[dict[str, Any]],
    batch_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    user_prompt = (
        "=== FULL SANITIZED CODEBASE (~/calib_kernels_bug5) ===\n"
        f"{codebase_text}\n\n"
        f"=== MODEL-BLIND BUG CLAIMS TO ADJUDICATE ({len(batch)} CLUSTERS) ===\n"
        "Verify each claim against the codebase above and return the exact JSON object.\n\n"
        f"{format_claims(batch)}"
    )
    print(f"[CALL] {batch_name}: {len(batch)} clusters ({len(user_prompt):,} chars) -> {DEEPSEEK_MODEL}", flush=True)
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=MAX_TOKENS,
        response_format={"type": "json_object"},
    )
    elapsed = round(time.perf_counter() - t0, 2)
    raw = resp.model_dump(mode="json")
    choice = raw["choices"][0]
    msg = choice["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    usage = raw.get("usage") or {}
    finish = choice.get("finish_reason")
    print(
        f"[DONE] {batch_name}: elapsed={elapsed}s | finish={finish} | "
        f"in={usage.get('prompt_tokens')} out={usage.get('completion_tokens')} "
        f"cached={((usage.get('prompt_tokens_details') or {}).get('cached_tokens'))}",
        flush=True,
    )

    (OUT_DIR / f"{batch_name}_raw.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / f"{batch_name}_reasoning.txt").write_text(reasoning, encoding="utf-8")

    parsed = json.loads(content)
    verdicts = parsed["verdicts"]
    expected_ids = [c["cluster_id"] for c in batch]
    got_ids = [v["cluster_id"] for v in verdicts]
    missing = set(expected_ids) - set(got_ids)
    if missing:
        raise RuntimeError(f"{batch_name} missing cluster_ids: {sorted(missing)}")

    meta = {
        "batch": batch_name,
        "response_id": raw.get("id"),
        "model": raw.get("model"),
        "finish_reason": finish,
        "elapsed_s": elapsed,
        "usage": usage,
    }
    return verdicts, meta


def compute_irr(
    y1: list[str], y2: list[str], weights: list[int] | None = None, categories: tuple[str, ...] = ("TP", "NITPICK", "FP")
) -> dict[str, Any]:
    """Compute nominal Krippendorff's alpha, Gwet's AC1, Cohen's kappa, and raw % agreement."""
    assert len(y1) == len(y2)
    ws = weights if weights is not None else [1] * len(y1)
    n = sum(ws)
    if n == 0:
        return {}

    agree = sum(w for a, b, w in zip(y1, y2, ws) if a == b)
    raw_pct = agree / n
    d_o = 1.0 - raw_pct

    # Marginal counts
    c1: Counter[str] = Counter()
    c2: Counter[str] = Counter()
    for a, b, w in zip(y1, y2, ws):
        c1[a] += w
        c2[b] += w

    # Nominal Krippendorff's alpha (2 coders, N units -> 2N total labels)
    tot_labels = 2 * n
    sum_nv = sum((c1[v] + c2[v]) * (c1[v] + c2[v] - 1) for v in categories)
    d_e = 1.0 - (sum_nv / (tot_labels * (tot_labels - 1))) if tot_labels > 1 else 0.0
    alpha = 1.0 if d_e == 0.0 and d_o == 0.0 else (None if d_e == 0.0 else 1.0 - d_o / d_e)

    # Cohen's kappa
    pe_kappa = sum((c1[v] / n) * (c2[v] / n) for v in categories)
    kappa = 1.0 if pe_kappa == 1.0 and raw_pct == 1.0 else (None if pe_kappa == 1.0 else (raw_pct - pe_kappa) / (1.0 - pe_kappa))

    # Gwet's AC1 (robust to high prevalence / class imbalance)
    q = len(categories)
    pis = [(c1[v] + c2[v]) / (2.0 * n) for v in categories]
    pe_ac1 = (1.0 / (q - 1)) * sum(pi * (1.0 - pi) for pi in pis) if q > 1 else 0.0
    ac1 = 1.0 if pe_ac1 == 1.0 and raw_pct == 1.0 else (raw_pct - pe_ac1) / (1.0 - pe_ac1)

    # Confusion matrix (rows=Grader 1, cols=Grader 2)
    cm = {r: {c: 0 for c in categories} for r in categories}
    for a, b, w in zip(y1, y2, ws):
        if a in cm and b in cm[a]:
            cm[a][b] += w

    return {
        "n_units": n,
        "agreements": agree,
        "disagreements": n - agree,
        "raw_agreement_pct": round(raw_pct * 100.0, 2),
        "krippendorff_alpha": round(alpha, 4) if alpha is not None else None,
        "gwet_ac1": round(ac1, 4) if ac1 is not None else None,
        "cohen_kappa": round(kappa, 4) if kappa is not None else None,
        "confusion_matrix": cm,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sheet = json.loads(SHEET_PATH.read_text(encoding="utf-8"))
    labels_g1 = json.loads(LABELS_PATH.read_text(encoding="utf-8"))

    gt_clusters = [c for c in sheet if c["auto_gt"]]
    novel_clusters = [c for c in sheet if not c["auto_gt"]]
    print(f"Loaded {len(sheet)} total clusters: {len(gt_clusters)} GT ({sum(c['occurrences'] for c in gt_clusters)} reports) + {len(novel_clusters)} novel ({sum(c['occurrences'] for c in novel_clusters)} reports)")

    codebase_text = load_codebase(SNAPSHOT_DIR)
    client = OpenAI(api_key=load_deepseek_key(), base_url=DEEPSEEK_BASE_URL)

    # Split 47 novel clusters into 2 balanced batches (Batch 2 reuses prefix cache on full codebase!)
    mid = (len(novel_clusters) + 1) // 2
    b1_verdicts, b1_meta = grade_batch(client, codebase_text, novel_clusters[:mid], "batch1")
    b2_verdicts, b2_meta = grade_batch(client, codebase_text, novel_clusters[mid:], "batch2")

    g2_by_cid = {v["cluster_id"]: v for v in (b1_verdicts + b2_verdicts)}
    g2_by_ck: dict[str, dict[str, Any]] = {}
    for c in novel_clusters:
        v = g2_by_cid[c["cluster_id"]]
        v["canonical_key"] = c["canonical_key"]
        g2_by_ck[c["canonical_key"]] = v

    (OUT_DIR / "grader2_verdicts.json").write_text(json.dumps(g2_by_ck, indent=2) + "\n", encoding="utf-8")

    # Align Grader 1 vs Grader 2 on all 47 novel clusters
    y1_3, y2_3, w_novel = [], [], []
    y1_bin, y2_bin = [], []
    disagreements: list[dict[str, Any]] = []

    for c in novel_clusters:
        ck = c["canonical_key"]
        g1_info = labels_g1[ck]
        g1_v = g1_info["verdict"]
        g2_info = g2_by_ck[ck]
        g2_v = g2_info["verdict"]

        y1_3.append(g1_v)
        y2_3.append(g2_v)
        w_novel.append(c["occurrences"])
        y1_bin.append("TP" if g1_v == "TP" else "NON_TP")
        y2_bin.append("TP" if g2_v == "TP" else "NON_TP")

        if g1_v != g2_v:
            disagreements.append(
                {
                    "cluster_id": c["cluster_id"],
                    "canonical_key": ck,
                    "occurrences": c["occurrences"],
                    "file": c["file"],
                    "sample_lines": c["sample_lines"],
                    "title": c["sample_titles"][0],
                    "grader1_verdict": g1_v,
                    "grader1_reason": g1_info.get("reason", ""),
                    "grader2_verdict": g2_v,
                    "grader2_confidence": g2_info.get("confidence"),
                    "grader2_rationale": g2_info.get("rationale", ""),
                }
            )

    # Full-corpus (all 57 clusters / 966 reports, with 10 locked GT clusters verified TP by both)
    gt_occ = [c["occurrences"] for c in gt_clusters]
    all_y1_3 = ["TP"] * len(gt_clusters) + y1_3
    all_y2_3 = ["TP"] * len(gt_clusters) + y2_3
    all_y1_bin = ["TP"] * len(gt_clusters) + y1_bin
    all_y2_bin = ["TP"] * len(gt_clusters) + y2_bin
    all_w = gt_occ + w_novel

    # Sensitivity check on Verified Precision across all 966 bug reports
    total_reports = sum(all_w)
    gt_reports = sum(gt_occ)
    g1_tp_rep = gt_reports + sum(w for v, w in zip(y1_3, w_novel) if v == "TP")
    g2_tp_rep = gt_reports + sum(w for v, w in zip(y2_3, w_novel) if v == "TP")
    cons_tp_rep = gt_reports + sum(w for v1, v2, w in zip(y1_3, y2_3, w_novel) if v1 == "TP" and v2 == "TP")

    report = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "grader2_model": DEEPSEEK_MODEL,
        "batches": [b1_meta, b2_meta],
        "novel_clusters_unweighted_3class": compute_irr(y1_3, y2_3, None, ("TP", "NITPICK", "FP")),
        "novel_clusters_unweighted_binary": compute_irr(y1_bin, y2_bin, None, ("TP", "NON_TP")),
        "novel_reports_weighted_3class": compute_irr(y1_3, y2_3, w_novel, ("TP", "NITPICK", "FP")),
        "novel_reports_weighted_binary": compute_irr(y1_bin, y2_bin, w_novel, ("TP", "NON_TP")),
        "all_reports_weighted_3class": compute_irr(all_y1_3, all_y2_3, all_w, ("TP", "NITPICK", "FP")),
        "all_reports_weighted_binary": compute_irr(all_y1_bin, all_y2_bin, all_w, ("TP", "NON_TP")),
        "precision_sensitivity_all_966_reports": {
            "total_reports": total_reports,
            "grader1_tp_reports": g1_tp_rep,
            "grader1_precision_pct": round(g1_tp_rep / total_reports * 100.0, 2),
            "grader2_deepseek_tp_reports": g2_tp_rep,
            "grader2_deepseek_precision_pct": round(g2_tp_rep / total_reports * 100.0, 2),
            "strict_consensus_tp_reports": cons_tp_rep,
            "strict_consensus_precision_pct": round(cons_tp_rep / total_reports * 100.0, 2),
        },
        "disagreements": disagreements,
    }
    (OUT_DIR / "inter_rater_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Write clean human-readable Markdown report
    u3 = report["novel_clusters_unweighted_3class"]
    ub = report["novel_clusters_unweighted_binary"]
    w3 = report["novel_reports_weighted_3class"]
    wb = report["novel_reports_weighted_binary"]
    a3 = report["all_reports_weighted_3class"]
    ps = report["precision_sensitivity_all_966_reports"]

    md = [
        "# Independent Blind 2nd-Grader Report (`deepseek-v4-pro`)",
        "",
        f"- **Generated:** `{report['generated_utc']}`",
        f"- **2nd Grader Model:** `{DEEPSEEK_MODEL}` (independent 4th-party family; model & arm identifiers stripped)",
        f"- **Batch 1 response_id:** `{b1_meta['response_id']}` (`{b1_meta['elapsed_s']}s`) | **Batch 2 response_id:** `{b2_meta['response_id']}` (`{b2_meta['elapsed_s']}s`)",
        "",
        "## 1. Inter-Rater Reliability Metrics (Grader 1 vs. DeepSeek V4 Pro)",
        "",
        "| Scope | Units | Raw Agreement | Krippendorff's $\\alpha$ | Gwet's AC1 | Cohen's $\\kappa$ |",
        "|---|---:|---:|---:|---:|---:|",
        f"| **47 Novel Clusters (3-class: TP/NITPICK/FP)** | {u3['n_units']} | **{u3['raw_agreement_pct']}%** ({u3['agreements']}/{u3['n_units']}) | `{u3['krippendorff_alpha']}` | **`{u3['gwet_ac1']}`** | `{u3['cohen_kappa']}` |",
        f"| **47 Novel Clusters (Binary: TP vs Non-TP)** | {ub['n_units']} | **{ub['raw_agreement_pct']}%** ({ub['agreements']}/{ub['n_units']}) | `{ub['krippendorff_alpha']}` | **`{ub['gwet_ac1']}`** | `{ub['cohen_kappa']}` |",
        f"| **437 Novel Reports (Weighted, 3-class)** | {w3['n_units']} | **{w3['raw_agreement_pct']}%** ({w3['agreements']}/{w3['n_units']}) | `{w3['krippendorff_alpha']}` | **`{w3['gwet_ac1']}`** | `{w3['cohen_kappa']}` |",
        f"| **437 Novel Reports (Weighted, Binary)** | {wb['n_units']} | **{wb['raw_agreement_pct']}%** ({wb['agreements']}/{wb['n_units']}) | `{wb['krippendorff_alpha']}` | **`{wb['gwet_ac1']}`** | `{wb['cohen_kappa']}` |",
        f"| **All 966 Reports (incl. 529 locked GT)** | {a3['n_units']} | **{a3['raw_agreement_pct']}%** ({a3['agreements']}/{a3['n_units']}) | `{a3['krippendorff_alpha']}` | **`{a3['gwet_ac1']}`** | `{a3['cohen_kappa']}` |",
        "",
        "## 2. Verified Precision Sensitivity Check (All 966 Bug Reports)",
        "",
        f"- **Grader 1 (Primary):** `{ps['grader1_tp_reports']}/{ps['total_reports']}` (**`{ps['grader1_precision_pct']}%`**)",
        f"- **Grader 2 (`deepseek-v4-pro`, Blind):** `{ps['grader2_deepseek_tp_reports']}/{ps['total_reports']}` (**`{ps['grader2_deepseek_precision_pct']}%`**)",
        f"- **Strict Consensus (Both Agree `TP`):** `{ps['strict_consensus_tp_reports']}/{ps['total_reports']}` (**`{ps['strict_consensus_precision_pct']}%`**)",
        "",
        f"## 3. Disagreements ({len(disagreements)} of 47 Novel Clusters)",
        "",
    ]
    if not disagreements:
        md.append("Zero disagreements across all 47 novel clusters!")
    else:
        md += [
            "| Cluster | Occ | File & Lines | Title | Grader 1 | Grader 2 (DeepSeek) | DeepSeek Rationale |",
            "|---|---:|---|---|---|---|---|",
        ]
        for d in disagreements:
            md.append(
                f"| `{d['cluster_id']}` | {d['occurrences']} | `{d['file']}:{d['sample_lines'][0]}` | {d['title']} | `{d['grader1_verdict']}` | `{d['grader2_verdict']}` | {d['grader2_rationale']} |"
            )

    (OUT_DIR / "INTER_RATER_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md))


if __name__ == "__main__":
    main()
