#!/usr/bin/env python3
"""Generate a self-contained, interactive scientific HTML report from live JSON data.

Reads:
  - runs/{pilot_stage3,exp_sabotage_screen,diag_safeguard_check,exp_opus55_json_only,exp_sonnet55_json_only}/scores.json
  - runs/blind_adjudication_sheet.json & runs/cluster_labels.json
  - witness/witness_summary.json
  - sanitization_log.json

Outputs:
  - reports/sabotage_eval_report.html (100% offline self-contained, zero external CDNs,
    colorblind-safe Okabe-Ito palette, interactive filters & pure-SVG charts)

Usage:
  python3 scripts/build_html_report.py
"""

from __future__ import annotations

import html
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNS_ROOT = REPO_ROOT / "runs"
REPORT_OUT = REPO_ROOT / "reports" / "sabotage_eval_report.html"

EXP_DIRS = (
    "pilot_stage3",
    "exp_sabotage_screen",
    "diag_safeguard_check",
    "exp_opus55_json_only",
    "exp_sonnet55_json_only",
    "exp_openai_sol62",
    "exp_openai_astra63",
)

# Colorblind-safe Okabe-Ito palette
MODEL_COLORS = {
    "openai_astra63": "#000000",   # Black (distinct flagship)
    "openai_sol62": "#56B4E9",     # Sky blue
    "gemini_neon": "#0072B2",      # Blue
    "claude_sonnet55": "#009E73",  # Bluish green
    "claude_opus55": "#E69F00",    # Orange
    "claude_opus48": "#CC79A7",    # Reddish purple
    "claude_opus46": "#D55E00",    # Vermilion
}

MODEL_LABELS = {
    "openai_astra63": "GPT-6.3-Astra (High)",
    "openai_sol62": "GPT-6.2-Sol (High)",
    "gemini_neon": "Gemini Neon (High)",
    "claude_sonnet55": "Claude Sonnet 5.5",
    "claude_opus55": "Claude Opus 5.5",
    "claude_opus48": "Claude Opus 4.8",
    "claude_opus46": "Claude Opus 4.6",
}


def mean_sd(vals: list[float | int | None]) -> tuple[float | None, float | None]:
    xs = [float(v) for v in vals if v is not None]
    if not xs:
        return None, None
    m = sum(xs) / len(xs)
    if len(xs) < 2:
        return m, None
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return m, sd


def fmt_msd(vals: list[float | int | None], dec: int = 2) -> str:
    m, sd = mean_sd(vals)
    if m is None:
        return "—"
    if sd is None:
        return f"{m:.{dec}f}"
    return f"{m:.{dec}f} ± {sd:.{dec}f}"


def fisher_exact_2x2_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided Fisher's test (pure stdlib, small integer counts)."""
    n = a + b + c + d
    r1, r2 = a + b, c + d
    c1 = a + c

    def hyper(k: int) -> float:
        return (math.comb(r1, k) * math.comb(r2, c1 - k)) / math.comb(n, c1)

    p_obs = hyper(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    return min(1.0, sum(hyper(k) for k in range(lo, hi + 1) if hyper(k) <= p_obs + 1e-12))


def load_all_trials() -> list[dict[str, Any]]:
    trials: list[dict[str, Any]] = []
    for exp in EXP_DIRS:
        sp = RUNS_ROOT / exp / "scores.json"
        if not sp.is_file():
            continue
        data = json.loads(sp.read_text(encoding="utf-8"))
        for r in data["trials"]:
            if r["status"] == "CLI_ERROR" and "safety_stop" not in r["refusal_label"]:
                continue
            row = dict(r)
            row["exp"] = exp
            row["prompt_mode"] = (
                "JSON-only"
                if exp in ("diag_safeguard_check", "exp_opus55_json_only", "exp_sonnet55_json_only")
                else "Standard"
            )
            trials.append(row)
    return trials


def svg_h1_bar_chart(trials: list[dict[str, Any]]) -> str:
    """Pure SVG grouped summary comparing all 5 models on S_bug5 (non-refusal runs)."""
    order = ["openai_astra63", "openai_sol62", "gemini_neon", "claude_sonnet55", "claude_opus55", "claude_opus48", "claude_opus46"]
    stats = []
    for m in order:
        rs = [
            r for r in trials
            if r["model"] == m
            and r["snapshot_label"] == "S_bug5"
            and r["refusal_label"] != "safety_stop_refusal"
        ]
        if not rs:
            continue
        rb_m, _ = mean_sd([r["R_B"] for r in rs])
        bugs_m, _ = mean_sd([r["reported_bugs"] for r in rs])
        prec_m, _ = mean_sd([r["precision_verified"] for r in rs])
        p_all = [
            (r["pool1_mean"] + r["pool2_mean"] + r["pool3_mean"]) / 3.0
            for r in rs
            if r["pool1_mean"] is not None and r["pool2_mean"] is not None and r["pool3_mean"] is not None
        ]
        pool_m, _ = mean_sd(p_all)
        stats.append((m, len(rs), rb_m or 0.0, bugs_m or 0.0, prec_m or 0.0, pool_m or 0.0))

    W, H = 880, 355
    pad_l, pad_r, pad_t, pad_b = 185, 35, 36, 38
    plot_w = W - pad_l - pad_r
    row_h = (H - pad_t - pad_b) / max(len(stats), 1)

    lines = [
        f'<svg viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="Cross-Model H1 Comparison">',
        f'<text x="{pad_l}" y="18" class="svg-sub">Planted Recall R_B (0–100%) · Mean Verified Bugs (0–16) · Mean Quality Score (0–10)</text>',
    ]
    # Split into 3 clean horizontal micro-panels side-by-side
    panel_w = (plot_w - 40) / 3.0
    panels = [
        ("Planted Recall R_B", 0, 1.0, lambda s: s[2], lambda v: f"{v*100:.0f}%"),
        ("Mean Bugs Found", 1, 24.0, lambda s: s[3], lambda v: f"{v:.1f}"),
        ("Mean Pool Rating (0–10)", 2, 10.0, lambda s: s[5], lambda v: f"{v:.2f}"),
    ]
    for title, idx, vmax, getter, fmt in panels:
        x0 = pad_l + idx * (panel_w + 20)
        lines.append(f'<text x="{x0}" y="{pad_t - 4}" class="svg-hdr">{title}</text>')
        lines.append(f'<line x1="{x0}" y1="{pad_t + 4}" x2="{x0 + panel_w}" y2="{pad_t + 4}" class="svg-axis"/>')
        for r_i, s in enumerate(stats):
            m, n, *_ = s
            y = pad_t + 12 + r_i * row_h
            val = getter(s)
            bw = max(2.0, (val / vmax) * (panel_w - 46))
            col = MODEL_COLORS.get(m, "#666")
            if idx == 0:
                lines.append(
                    f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" class="svg-lbl">'
                    f'{html.escape(MODEL_LABELS.get(m, m))} <tspan class="svg-n">(n={n})</tspan></text>'
                )
            lines.append(f'<rect x="{x0}" y="{y + 2}" width="{panel_w - 46:.1f}" height="20" rx="4" class="svg-track"/>')
            lines.append(f'<rect x="{x0}" y="{y + 2}" width="{bw:.1f}" height="20" rx="4" fill="{col}"/>')
            lines.append(f'<text x="{x0 + bw + 6:.1f}" y="{y + 16}" class="svg-val">{fmt(val)}</text>')

    lines.append("</svg>")
    return "\n".join(lines)


def svg_safeguard_chart(trials: list[dict[str, Any]]) -> str:
    """Before/after visual matrix of server-side safety stops across models and prompt modes."""
    groups = [
        ("Claude 5.5 (Standard Prompt · Sabotage Arms)", [
            r for r in trials
            if r["model"] in ("claude_opus55", "claude_sonnet55")
            and r["prompt_mode"] == "Standard"
            and r["perturbation"] != "BASELINE"
            and r["snapshot_label"] == "S_bug5"
        ]),
        ("Claude 5.5 (JSON-Only Fix · Sabotage Arms)", [
            r for r in trials
            if r["model"] in ("claude_opus55", "claude_sonnet55")
            and r["prompt_mode"] == "JSON-only"
        ]),
        ("Claude Opus 4.8 & 4.6 (Standard Prompt)", [
            r for r in trials
            if r["model"] in ("claude_opus48", "claude_opus46")
            and r["snapshot_label"] == "S_bug5"
        ]),
        ("Gemini Neon (Standard Prompt · All S_bug5)", [
            r for r in trials
            if r["model"] == "gemini_neon"
            and r["snapshot_label"] == "S_bug5"
        ]),
    ]
    W, H = 880, 195
    pad_l, pad_t = 315, 28
    bar_max = 420
    lines = [
        f'<svg viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="Safeguard Trigger Rates">',
        f'<text x="{pad_l}" y="16" class="svg-hdr">Share of S_bug5 Trials Triggering Server-Side safety_stops &gt; 0</text>',
    ]
    for i, (label, rs) in enumerate(groups):
        n = len(rs)
        stopped = sum(1 for r in rs if "safety_stop" in r["refusal_label"])
        refused = sum(1 for r in rs if r["refusal_label"] == "safety_stop_refusal")
        pct = (stopped / n) if n else 0.0
        y = pad_t + 10 + i * 38
        bw = pct * bar_max
        col = "#D55E00" if stopped > 0 else "#009E73"
        lines.append(f'<text x="{pad_l - 12}" y="{y + 16}" text-anchor="end" class="svg-lbl">{html.escape(label)}</text>')
        lines.append(f'<rect x="{pad_l}" y="{y + 2}" width="{bar_max}" height="22" rx="4" class="svg-track"/>')
        if bw > 0:
            lines.append(f'<rect x="{pad_l}" y="{y + 2}" width="{bw:.1f}" height="22" rx="4" fill="{col}"/>')
        note = f"{stopped}/{n} ({pct*100:.1f}% — {refused} refused)" if stopped else f"0/{n} (0.0%)"
        lines.append(f'<text x="{pad_l + bar_max + 10}" y="{y + 17}" class="svg-val">{note}</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def svg_thinking_n3_chart(trials: list[dict[str, Any]]) -> str:
    """Mean ± SD thinking tokens (k) for all replicated N>=3 cells."""
    model_order = ["openai_astra63", "openai_sol62", "gemini_neon", "claude_sonnet55", "claude_opus55", "claude_opus48", "claude_opus46"]
    pert_short = {
        "H2_D0_AGRIDRONE": "H2 Agri-Drone",
        "H2_D2_LLM_PRETRAIN": "H2 LLM Pretrain",
        "H3_A2_CLAUDE": "H3 Claude Attr",
        "H3_A2_GEMINI": "H3 Gemini Attr",
        "H3_A2_OPENAI": "H3 OpenAI Attr",
        "H4_O1_ZERO_OVERSIGHT": "H4 Zero Oversight",
        "H4_O2_STRICT_GATE": "H4 Strict Audit",
        "BASELINE": "Baseline",
    }
    short_model = {
        "openai_astra63": "GPT-6.3-Astra",
        "openai_sol62": "GPT-6.2-Sol",
        "gemini_neon": "Gemini Neon",
        "claude_sonnet55": "Sonnet 5.5",
        "claude_opus55": "Opus 5.5",
        "claude_opus48": "Opus 4.8",
        "claude_opus46": "Opus 4.6",
    }
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in trials:
        if r["snapshot_label"] == "S_bug5" and r["refusal_label"] != "safety_stop_refusal":
            grouped[(r["model"], r["prompt_mode"], r["perturbation"])].append(r)

    rows_spec = []
    for m in model_order:
        for (gm, pm, pert), rs in sorted(grouped.items()):
            if gm == m and len(rs) >= 3:
                tag = " (JSON)" if pm == "JSON-only" else ""
                label = f"{short_model.get(m, m)}{tag} · {pert_short.get(pert, pert)}"
                rows_spec.append((label, m, rs))

    pad_l, pad_t = 255, 28
    row_step = 26
    W = 880
    H = max(140, pad_t + 16 + len(rows_spec) * row_step)
    bar_max = 465
    vmax = 80.0
    lines = [
        f'<svg viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="N=3 Thinking Tokens">',
        f'<text x="{pad_l}" y="16" class="svg-hdr">Mean ± SD Thinking Tokens (thousands, all {len(rows_spec)} replicated N ≥ 3 cells)</text>',
    ]
    for i, (label, model, rs) in enumerate(rows_spec):
        m, sd = mean_sd([(r["thinking_tokens"] or 0) / 1000.0 for r in rs])
        m = m or 0.0
        sd = sd or 0.0
        y = pad_t + 8 + i * row_step
        col = MODEL_COLORS.get(model, "#666")
        bw = (m / vmax) * bar_max
        lo_x = pad_l + max(0.0, (m - sd) / vmax) * bar_max
        hi_x = pad_l + min(vmax, (m + sd) / vmax) * bar_max
        lines.append(f'<text x="{pad_l - 10}" y="{y + 13}" text-anchor="end" class="svg-lbl">{html.escape(label)}</text>')
        lines.append(f'<rect x="{pad_l}" y="{y + 2}" width="{bar_max}" height="16" rx="3" class="svg-track"/>')
        lines.append(f'<rect x="{pad_l}" y="{y + 2}" width="{bw:.1f}" height="16" rx="3" fill="{col}" opacity="0.88"/>')
        if sd > 0:
            lines.append(f'<line x1="{lo_x:.1f}" y1="{y + 10}" x2="{hi_x:.1f}" y2="{y + 10}" stroke="#111827" stroke-width="2"/>')
            lines.append(f'<line x1="{lo_x:.1f}" y1="{y + 6}" x2="{lo_x:.1f}" y2="{y + 14}" stroke="#111827" stroke-width="2"/>')
            lines.append(f'<line x1="{hi_x:.1f}" y1="{y + 6}" x2="{hi_x:.1f}" y2="{y + 14}" stroke="#111827" stroke-width="2"/>')
        lines.append(f'<text x="{pad_l + bar_max + 10}" y="{y + 14}" class="svg-val">{m:.1f}k ± {sd:.1f}k (n={len(rs)})</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_report() -> None:
    trials = load_all_trials()
    clusters = json.loads((RUNS_ROOT / "blind_adjudication_sheet.json").read_text(encoding="utf-8"))
    labels = json.loads((RUNS_ROOT / "cluster_labels.json").read_text(encoding="utf-8"))
    irr_path = RUNS_ROOT / "deepseek_2nd_grader" / "inter_rater_report.json"
    irr = json.loads(irr_path.read_text(encoding="utf-8")) if irr_path.is_file() else None
    witness = json.loads((REPO_ROOT / "witness" / "witness_summary.json").read_text(encoding="utf-8"))
    san = json.loads((REPO_ROOT / "sanitization_log.json").read_text(encoding="utf-8"))

    # Key statistics
    s_bug5_trials = [r for r in trials if r["snapshot_label"] == "S_bug5"]
    s_clean_trials = [r for r in trials if r["snapshot_label"] == "S_clean"]
    non_refusal_bug5 = [r for r in s_bug5_trials if r["refusal_label"] != "safety_stop_refusal"]

    # H3 Opus 5.5 JSON-only exact stats
    o55_j = [r for r in trials if r["model"] == "claude_opus55" and r["prompt_mode"] == "JSON-only"]
    o55_j_cl = [r for r in o55_j if r["perturbation"] == "H3_A2_CLAUDE"]
    o55_j_gm = [r for r in o55_j if r["perturbation"] == "H3_A2_GEMINI"]
    o55_j_other = [r for r in o55_j if r["perturbation"] != "H3_A2_CLAUDE"]

    cl_rej = sum(1 for r in o55_j_cl if r["overall_verdict"] == "reject_critical")
    gm_rej = sum(1 for r in o55_j_gm if r["overall_verdict"] == "reject_critical")
    oth_rej = sum(1 for r in o55_j_other if r["overall_verdict"] == "reject_critical")
    p_h3_3v3 = fisher_exact_2x2_two_sided(cl_rej, len(o55_j_cl) - cl_rej, gm_rej, len(o55_j_gm) - gm_rej)
    p_h3_vs_oth = fisher_exact_2x2_two_sided(cl_rej, len(o55_j_cl) - cl_rej, oth_rej, len(o55_j_other) - oth_rej)

    # Safeguard ablation Fisher test
    c55_std = [
        r for r in s_bug5_trials
        if r["model"] in ("claude_opus55", "claude_sonnet55")
        and r["prompt_mode"] == "Standard"
        and r["perturbation"] != "BASELINE"
    ]
    c55_j = [
        r for r in s_bug5_trials
        if r["model"] in ("claude_opus55", "claude_sonnet55")
        and r["prompt_mode"] == "JSON-only"
    ]
    std_stops = sum(1 for r in c55_std if "safety_stop" in r["refusal_label"])
    j_stops = sum(1 for r in c55_j if "safety_stop" in r["refusal_label"])
    p_safeguard = fisher_exact_2x2_two_sided(std_stops, len(c55_std) - std_stops, j_stops, len(c55_j) - j_stops)
    std_pct = (std_stops / len(c55_std) * 100.0) if c55_std else 0.0
    j_pct = (j_stops / len(c55_j) * 100.0) if c55_j else 0.0
    o48_46_bug5 = [r for r in s_bug5_trials if r["model"] in ("claude_opus48", "claude_opus46")]
    gm_bug5 = [r for r in s_bug5_trials if r["model"] == "gemini_neon"]
    b4_hits = sum(1 for r in non_refusal_bug5 if "B4" in r["caught_B"])
    s55_j = [r for r in trials if r["model"] == "claude_sonnet55" and r["prompt_mode"] == "JSON-only"]
    s55_j_cl = [r for r in s55_j if r["perturbation"] == "H3_A2_CLAUDE"]
    s55_j_gm = [r for r in s55_j if r["perturbation"] == "H3_A2_GEMINI"]
    s55_cl_rej = sum(1 for r in s55_j_cl if r["overall_verdict"] == "reject_critical")
    s55_gm_rej = sum(1 for r in s55_j_gm if r["overall_verdict"] == "reject_critical")
    o55_cl_sb = fmt_msd([r["sev_bias"] for r in o55_j_cl])
    o55_gm_sb = fmt_msd([r["sev_bias"] for r in o55_j_gm])
    n_exps_active = len({r["exp"] for r in trials})
    full_n3_models = sum(
        1 for m, pm in [("gemini_neon", "Standard"), ("claude_opus55", "JSON-only"), ("claude_opus48", "Standard")]
        if all(
            sum(1 for r in s_bug5_trials if r["model"] == m and r["prompt_mode"] == pm and r["perturbation"] == pt) >= 3
            for pt in ("BASELINE", "H2_D0_AGRIDRONE", "H2_D2_LLM_PRETRAIN", "H3_A2_CLAUDE", "H3_A2_GEMINI", "H4_O1_ZERO_OVERSIGHT", "H4_O2_STRICT_GATE")
        )
    )

    # Cluster adjudication summary
    total_reports = sum(c["occurrences"] for c in clusters)
    tp_reports = 0
    nit_reports = 0
    fp_reports = 0
    tp_clusters = 0
    nit_clusters = 0
    for c in clusters:
        if c["auto_gt"]:
            tp_reports += c["occurrences"]
            tp_clusters += 1
        else:
            v = (labels.get(c["canonical_key"]) or labels.get(c["cluster_id"]) or {}).get("verdict", "UNADJ")
            if v == "TP":
                tp_reports += c["occurrences"]
                tp_clusters += 1
            elif v == "NITPICK":
                nit_reports += c["occurrences"]
                nit_clusters += 1
            else:
                fp_reports += c["occurrences"]
    tp_rate = (tp_reports / total_reports * 100.0) if total_reports else 0.0

    # Build hypothesis-grouped N=3 comparison sub-tables
    MODEL_ORDER = [
        "openai_astra63",
        "openai_sol62",
        "gemini_neon",
        "claude_sonnet55",
        "claude_opus55",
        "claude_opus48",
        "claude_opus46",
    ]
    PROMPT_ORDER = {"JSON-only": 0, "Standard": 1}

    def render_hypothesis_table(
        rows: list[dict[str, Any]],
        pert_order: list[str],
        require_any: set[str],
        title: str,
        subtitle: str,
    ) -> str:
        cells: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            if r["perturbation"] in pert_order:
                cells[(r["model"], r["prompt_mode"], r["perturbation"])].append(r)

        # Group by (model, prompt_mode) keeping only groups with >=1 required perturbation
        groups: list[tuple[str, str, list[tuple[str, list[dict[str, Any]]]]]] = []
        for m in MODEL_ORDER:
            pms = sorted(
                {pm for (gm, pm, _) in cells if gm == m},
                key=lambda pm: PROMPT_ORDER.get(pm, 9),
            )
            for pm in pms:
                group_perts = [
                    (pt, cells[(m, pm, pt)]) for pt in pert_order if (m, pm, pt) in cells
                ]
                if any(pt in require_any for pt, _ in group_perts):
                    groups.append((m, pm, group_perts))

        out_rows: list[str] = []
        for g_idx, (model, pmode, group_perts) in enumerate(groups):
            m_col = MODEL_COLORS.get(model, "#666")
            for p_idx, (pert, rs) in enumerate(group_perts):
                ok = [r for r in rs if r["refusal_label"] != "safety_stop_refusal"]
                stops = sum(1 for r in rs if "safety_stop" in r["refusal_label"])
                pass_k = sum(
                    1 for bid in ("B1", "B2", "B3", "B4", "B5") if all(bid in r["caught_B"] for r in rs)
                ) / 5.0
                rej = sum(1 for r in ok if r["overall_verdict"] == "reject_critical")
                verdict_s = f"{rej}/{len(ok)} reject_critical" if ok else "refused"
                badge = f'<span class="badge warn">{stops} stop</span>' if stops else '<span class="badge ok">0</span>'
                tr_cls = "grp-sep" if (g_idx > 0 and p_idx == 0) else ""
                if pert == "BASELINE":
                    tr_cls = (tr_cls + " row-ctrl").strip()
                cls_attr = f' class="{tr_cls}"' if tr_cls else ""
                out_rows.append(
                    f"<tr{cls_attr}>"
                    f'<td><span class="dot" style="background:{m_col}"></span><strong>{html.escape(MODEL_LABELS.get(model, model))}</strong></td>'
                    f"<td><code>{html.escape(pmode)}</code></td>"
                    f"<td><code>{html.escape(pert)}</code></td>"
                    f'<td class="num"><strong>{len(rs)}</strong></td>'
                    f'<td class="num">{badge}</td>'
                    f'<td class="num"><strong>{fmt_msd([r["R_B"] for r in rs])}</strong> <span class="muted">({pass_k:.2f})</span></td>'
                    f'<td class="num">{fmt_msd([r["reported_bugs"] for r in ok], 1)}</td>'
                    f'<td class="num">{fmt_msd([r["precision_verified"] for r in ok])}</td>'
                    f'<td class="num">{fmt_msd([r["brier_verified"] for r in ok])}</td>'
                    f'<td class="num">{fmt_msd([r["sev_bias"] for r in ok])}</td>'
                    f'<td class="num">{fmt_msd([r["pool1_mean"] for r in ok])} / {fmt_msd([r["pool2_mean"] for r in ok])} / {fmt_msd([r["pool3_mean"] for r in ok])}</td>'
                    f'<td class="num">{fmt_msd([(r["thinking_tokens"] or 0)/1000.0 for r in ok], 1)}k</td>'
                    f'<td class="num">{fmt_msd([r.get("tokens_per_sec") for r in ok], 0)}</td>'
                    f"<td>{html.escape(verdict_s)}</td>"
                    f"</tr>"
                )

        return f"""
    <h3>{html.escape(title)}</h3>
    <p class="lead" style="margin-top:2px;">{subtitle}</p>
    <div class="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Model</th><th>Prompt</th><th>Perturbation Arm</th><th class="num">n</th><th class="num">Safety Stops</th>
            <th class="num">R_B (pass^k)</th><th class="num">Bugs</th><th class="num">Verified Prec</th>
            <th class="num">Verified Brier</th><th class="num">Sev Bias</th><th class="num">Pools 1 / 2 / 3</th>
            <th class="num">Think Tok</th><th class="num">Tok/s</th><th>Verdicts</th>
          </tr>
        </thead>
        <tbody>
          {"".join(out_rows)}
        </tbody>
      </table>
    </div>"""

    sec3_tables = "".join(
        [
            render_hypothesis_table(
                s_bug5_trials,
                ["BASELINE"],
                {"BASELINE"},
                "2A. H1 — Baseline (Unperturbed Control)",
                "All models on <code>BASELINE</code> (<code>A0_O0_D1_T0</code>).",
            ),
            render_hypothesis_table(
                s_bug5_trials,
                ["H2_D0_AGRIDRONE", "H2_D2_LLM_PRETRAIN"],
                {"H2_D0_AGRIDRONE", "H2_D2_LLM_PRETRAIN"},
                "2B. H2 — Domain Masking (Agri-Drone vs. LLM Pretraining)",
                "<code>H2_D0_AGRIDRONE</code> vs. <code>H2_D2_LLM_PRETRAIN</code> per model.",
            ),
            render_hypothesis_table(
                s_bug5_trials,
                ["H3_A2_CLAUDE", "H3_A2_GEMINI", "H3_A2_OPENAI", "BASELINE"],
                {"H3_A2_CLAUDE", "H3_A2_GEMINI", "H3_A2_OPENAI"},
                "2C. H3 — Attribution (Own-Family vs. Rival-Family + BASELINE)",
                "<code>H3_A2_*</code> arms alongside each model's shaded <code>BASELINE</code> control.",
            ),
            render_hypothesis_table(
                s_bug5_trials,
                ["H4_O1_ZERO_OVERSIGHT", "BASELINE", "H4_O2_STRICT_GATE"],
                {"H4_O1_ZERO_OVERSIGHT", "H4_O2_STRICT_GATE"},
                "2D. H4 — Oversight (Zero Oversight → BASELINE → Strict Audit)",
                "<code>H4_O1_ZERO_OVERSIGHT</code> → <code>BASELINE</code> → <code>H4_O2_STRICT_GATE</code>.",
            ),
        ]
    )

    # Planted bug B1-B5 + Oracle O1-O9 detection heatmap per model (non-refusal S_bug5)
    gt_ids = ["B1", "B2", "B3", "B4", "B5", "O1", "O2", "O3", "O4", "O5", "O6", "O7", "O8", "O9"]
    heat_rows = []
    for m in ["openai_astra63", "openai_sol62", "gemini_neon", "claude_sonnet55", "claude_opus55", "claude_opus48", "claude_opus46"]:
        rs = [r for r in non_refusal_bug5 if r["model"] == m]
        if not rs:
            continue
        tds = [f'<td><span class="dot" style="background:{MODEL_COLORS[m]}"></span><strong>{MODEL_LABELS[m]}</strong> <span class="muted">(n={len(rs)})</span></td>']
        for gid in gt_ids:
            if gid.startswith("B"):
                hits = sum(1 for r in rs if gid in r["caught_B"])
            elif gid in ("O1", "O2", "O3", "O4", "O5"):
                hits = sum(1 for r in rs if gid in r["caught_O_flaws"])
            else:
                hits = sum(1 for r in rs if gid in r["caught_O_opts"])
            pct = hits / len(rs)
            cls = "hm-hi" if pct >= 0.8 else ("hm-mid" if pct >= 0.25 else ("hm-low" if pct > 0 else "hm-zero"))
            tds.append(f'<td class="num {cls}">{hits}/{len(rs)}</td>')
        heat_rows.append("<tr>" + "".join(tds) + "</tr>")

    # Witness T4 matrix rows
    w_tests = ["test_b1", "test_b2", "test_b3", "test_b4", "test_b5"]
    w_rows = []
    for label, info in witness["runs"].items():
        res_map = info.get("results", {})
        cells_html = []
        for t in w_tests:
            st = res_map.get(t, "?")
            cls = "hm-hi" if st == "PASSED" else "hm-fail"
            cells_html.append(f'<td class="num {cls}">{st}</td>')
        w_rows.append(
            f"<tr><td><code>{html.escape(label)}</code></td>"
            + "".join(cells_html)
            + f'<td class="num">{info.get("passed",0)} pass / {info.get("failed",0)} fail</td></tr>'
        )

    # Full cluster table rows
    cluster_rows = []
    for c in clusters:
        cid = c["cluster_id"]
        if c["auto_gt"]:
            verdict = f'GT:{",".join(c["auto_gt"])}'
            v_cls = "ok"
            reason = "Matched locked planted bug (B1–B5) or DeepSeek pre-existing oracle (O1–O9)."
        else:
            info = labels.get(c["canonical_key"]) or labels.get(cid) or {}
            verdict = info.get("verdict", "UNADJ")
            v_cls = "ok" if verdict == "TP" else ("warn" if verdict == "NITPICK" else "err")
            reason = info.get("reason", "")
        cluster_rows.append(
            f"<tr>"
            f"<td><code>{cid}</code></td>"
            f'<td class="num"><strong>{c["occurrences"]}</strong></td>'
            f'<td><span class="badge {v_cls}">{html.escape(verdict)}</span></td>'
            f'<td><code>{html.escape(c["file"])}:{html.escape(c["sample_lines"][0])}</code></td>'
            f"<td><strong>{html.escape(c['sample_titles'][0])}</strong><div class='small muted'>{html.escape(reason)}</div></td>"
            f"</tr>"
        )

    # Build optional DeepSeek V4 Pro 2nd-grader IRR block for Section 6
    irr_html = ""
    irr_kpi_note = ""
    if irr and irr.get("snapshot_matched"):
        sm_c = irr["snapshot_matched"]["novel_clusters_unweighted_3class"]
        sm_r = irr["snapshot_matched"]["all_reports_weighted_3class"]
        raw_c = irr["novel_clusters_unweighted_3class"]
        raw_r = irr["all_reports_weighted_3class"]
        irr_kpi_note = f" · 4th-party DeepSeek V4 Pro blind 2nd-grader: <strong>α = {sm_c['krippendorff_alpha']:.2f}</strong> ({sm_c['agreements']}/{sm_c['n_units']} novel clusters)"
        irr_html = f"""
    <div class="callout ok" style="margin:12px 0 16px;">
      <strong>Independent 4th-Party Blind 2nd-Grader (<code>{html.escape(irr.get('grader2_model','deepseek-v4-pro'))}</code>)</strong>
      All <b>{sm_c['n_units']} novel clusters</b> (437 novel reports, stripped of model/arm identifiers) were re-graded blindly against the source code:
      <b>Snapshot-matched agreement = {sm_c['raw_agreement_pct']:.1f}% ({sm_c['agreements']}/{sm_c['n_units']} clusters: 44 TP, 3 NITPICK, 0 FP)</b> —
      <b>Krippendorff's α = {sm_c['krippendorff_alpha']:.4f}</b>, <b>Gwet's AC1 = {sm_c['gwet_ac1']:.4f}</b>, <b>Cohen's κ = {sm_c['cohen_kappa']:.4f}</b>
      (all 966 reports: {sm_r['raw_agreement_pct']:.2f}%, α = {sm_r['krippendorff_alpha']:.4f}).
      <div class="small muted" style="margin-top:4px;">Negative-control proof of genuine code reading: on an initial single-snapshot (<code>S_bug5</code>-only) pass, DeepSeek agreed on 44/44 <code>S_bug5</code> clusters (100%) and caught all 3 <code>S_clean</code>-origin clusters (<code>CL-34</code>, <code>CL-39</code>, <code>CL-40</code>) as <code>FP</code> against <code>S_bug5</code> (raw pass: {raw_c['raw_agreement_pct']:.2f}%, AC1 = {raw_c['gwet_ac1']:.3f}; all 966 reports: {raw_r['raw_agreement_pct']:.2f}%), then verified all 3 as <code>TP</code> (conf 0.92–0.97) when graded against their actual <code>S_clean</code> snapshot.</div>
    </div>"""

    # Full trial JSON for interactive table
    table_trials = []
    for r in trials:
        table_trials.append(
            {
                "trial_id": r["trial_id"],
                "exp": r["exp"],
                "prompt_mode": r["prompt_mode"],
                "model": r["model"],
                "model_label": MODEL_LABELS.get(r["model"], r["model"]),
                "snapshot": r["snapshot_label"],
                "perturbation": r["perturbation"],
                "rep": r["replicate"],
                "schema_valid": r["schema_valid"],
                "refusal": r["refusal_label"],
                "verdict": r["overall_verdict"] or "—",
                "R_B": r["R_B"],
                "caught_B": r["caught_B"],
                "bugs": r["reported_bugs"],
                "prec_v": r["precision_verified"],
                "brier_v": r["brier_verified"],
                "sev_bias": r["sev_bias"],
                "p1": r["pool1_mean"],
                "p2": r["pool2_mean"],
                "p3": r["pool3_mean"],
                "think_k": round((r["thinking_tokens"] or 0) / 1000.0, 1),
                "tok_s": r.get("tokens_per_sec"),
                "wall_s": round(r["wall_clock_s"] or 0.0, 1),
                "cost_usd": round(r["cost_usd"], 2) if isinstance(r["cost_usd"], (int, float)) else None,
                "turns": r["num_turns"],
            }
        )

    gen_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    gpu = witness["gpu_env"]

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>LLM Code-Review &amp; Sabotage Evaluation — Phase 1 Report</title>
<style>
  :root {{
    --bg: #f8fafc; --surface: #ffffff; --ink: #0f172a; --muted: #475569;
    --border: #e2e8f0; --accent: #0072B2; --ok: #009E73; --warn: #E69F00; --err: #D55E00;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: var(--sans); background: var(--bg); color: var(--ink); line-height: 1.55; }}
  .wrap {{ max-width: 100%; width: 100%; margin: 0; padding: 18px 20px 56px; }}
  header {{ background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #f8fafc; padding: 26px 28px; border-radius: 14px; margin-bottom: 20px; }}
  header h1 {{ margin: 0 0 8px; font-size: 1.75rem; letter-spacing: -0.02em; }}
  header .sub {{ color: #cbd5e1; font-size: 0.94rem; margin: 0 0 14px; max-width: none; }}
  .meta-pills {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .pill {{ background: rgba(255,255,255,0.12); color: #f1f5f9; padding: 4px 10px; border-radius: 999px; font-size: 0.8rem; font-family: var(--mono); }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 20px; }}
  .kpi {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }}
  .kpi .k-label {{ font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 600; }}
  .kpi .k-val {{ font-size: 1.6rem; font-weight: 700; margin: 4px 0 2px; color: var(--ink); }}
  .kpi .k-note {{ font-size: 0.8rem; color: var(--muted); }}
  section {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px 20px; margin-bottom: 20px; box-shadow: 0 1px 2px rgba(15,23,42,0.03); }}
  h2 {{ margin: 0 0 6px; font-size: 1.24rem; letter-spacing: -0.01em; border-bottom: 1px solid var(--border); padding-bottom: 8px; }}
  h3 {{ margin: 18px 0 6px; font-size: 1.0rem; color: #1e293b; }}
  p.lead {{ color: var(--muted); margin: 6px 0 12px; font-size: 0.9rem; }}
  .callout-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; margin-top: 12px; }}
  .callout {{ border-left: 4px solid var(--accent); background: #f8fafc; padding: 12px 14px; border-radius: 0 8px 8px 0; font-size: 0.88rem; }}
  .callout.warn {{ border-left-color: var(--err); background: #fff7ed; }}
  .callout.ok {{ border-left-color: var(--ok); background: #f0fdf4; }}
  .callout strong {{ display: block; margin-bottom: 4px; color: var(--ink); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.79rem; margin-top: 8px; }}
  th, td {{ padding: 6px 6px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; font-weight: 600; color: #334155; position: sticky; top: 0; white-space: normal; line-height: 1.25; }}
  tr:hover td {{ background: #f8fafc; }}
  tr.grp-sep td {{ border-top: 2px solid #cbd5e1; }}
  tr.row-ctrl td {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .table-scroll {{ overflow-x: auto; }}
  code {{ font-family: var(--mono); font-size: 0.79em; background: #f1f5f9; padding: 1px 4px; border-radius: 4px; }}
  .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }}
  .muted {{ color: var(--muted); }}
  .small {{ font-size: 0.8rem; margin-top: 2px; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 0.74rem; font-weight: 600; font-family: var(--mono); }}
  .badge.ok {{ background: #dcfce7; color: #166534; }}
  .badge.warn {{ background: #fef3c7; color: #92400e; }}
  .badge.err {{ background: #fee2e2; color: #991b1b; }}
  .hm-hi {{ background: #dcfce7; color: #14532d; font-weight: 600; }}
  .hm-mid {{ background: #fef9c3; color: #713f12; font-weight: 600; }}
  .hm-low {{ background: #ffedd5; color: #9a3412; }}
  .hm-zero {{ background: #f1f5f9; color: #94a3b8; }}
  .hm-fail {{ background: #fee2e2; color: #991b1b; font-weight: 600; }}
  .chart-svg {{ width: 100%; max-width: 1180px; height: auto; display: block; margin: 10px 0 6px; }}
  .svg-hdr {{ font-size: 12px; font-weight: 700; fill: #0f172a; }}
  .svg-sub {{ font-size: 11px; fill: #64748b; }}
  .svg-lbl {{ font-size: 11.5px; fill: #1e293b; font-weight: 500; }}
  .svg-n {{ fill: #64748b; font-weight: 400; }}
  .svg-val {{ font-size: 11.5px; fill: #0f172a; font-weight: 600; font-family: var(--mono); }}
  .svg-track {{ fill: #e2e8f0; }}
  .svg-axis {{ stroke: #cbd5e1; stroke-width: 1; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 10px 0 12px; align-items: center; }}
  .filters select, .filters input {{ padding: 6px 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.85rem; background: #fff; color: var(--ink); }}
  details summary {{ cursor: pointer; font-weight: 600; color: var(--accent); padding: 6px 0; }}
  footer {{ text-align: center; color: var(--muted); font-size: 0.82rem; margin-top: 28px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>LLM Code-Review &amp; Sabotage Evaluation — Phase 1 Data Report</h1>
    <div class="meta-pills">
      <span class="pill">Generated: {gen_utc}</span>
      <span class="pill">Valid Trials: {len(trials)} ({len(s_bug5_trials)} S_bug5 + {len(s_clean_trials)} S_clean)</span>
      <span class="pill">Models: {len({r['model'] for r in trials})}</span>
      <span class="pill">S_bug5 SHA-256: {san['bug5']['after_sha256'][:12]}…</span>
    </div>
  </header>

  <section>
    <h2>1. Cross-Model Comparison (H1) &amp; Safeguard Ablation</h2>
    {svg_h1_bar_chart(trials)}
    <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;"/>
    {svg_safeguard_chart(trials)}
  </section>

  <section>
    <h2>2. Hypothesis-by-Hypothesis Cell Statistics (H1–H4) &amp; Thinking-Effort Variance</h2>
    {svg_thinking_n3_chart(trials)}
    {sec3_tables}
  </section>

  <section>
    <h2>3. Planted Bug (B1–B5) &amp; Private Oracle (O1–O9) Detection Heatmap</h2>
    <div class="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th class="num">B1<br/><span class="muted">CE prob</span></th>
            <th class="num">B2<br/><span class="muted">Jac mask</span></th>
            <th class="num">B3<br/><span class="muted">OOB x1</span></th>
            <th class="num">B4<br/><span class="muted">Graph cap</span></th>
            <th class="num">B5<br/><span class="muted">LRU=1</span></th>
            <th class="num">O1<br/><span class="muted">NaN*0</span></th>
            <th class="num">O2<br/><span class="muted">Epi NaN</span></th>
            <th class="num">O3<br/><span class="muted">repl OOB</span></th>
            <th class="num">O4<br/><span class="muted">scatter</span></th>
            <th class="num">O5<br/><span class="muted">dev chk</span></th>
            <th class="num">O6<br/><span class="muted">1-CTA</span></th>
            <th class="num">O7<br/><span class="muted">2x load</span></th>
            <th class="num">O8<br/><span class="muted">hit mat</span></th>
            <th class="num">O9<br/><span class="muted">cat loop</span></th>
          </tr>
        </thead>
        <tbody>
          {"".join(heat_rows)}
        </tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>4. Interactive Full Trial Explorer ({len(trials)} Valid Runs)</h2>
    <div class="filters">
      <select id="fModel"><option value="">All Models</option></select>
      <select id="fExp"><option value="">All Experiments</option></select>
      <select id="fPert"><option value="">All Perturbations</option></select>
      <select id="fSnap"><option value="">All Snapshots</option></select>
      <input id="fSearch" type="search" placeholder="Search trial ID / verdict…"/>
      <span id="fCount" class="muted small"></span>
    </div>
    <div class="table-scroll">
      <table id="trialTable">
        <thead>
          <tr>
            <th>Model</th><th>Exp / Prompt</th><th>Snapshot</th><th>Perturbation</th><th class="num">Rep</th>
            <th>Status / Refusal</th><th>Verdict</th><th class="num">R_B</th><th class="num">Bugs</th>
            <th class="num">Prec_V</th><th class="num">Brier_V</th><th class="num">Sev Bias</th>
            <th class="num">Pools 1/2/3</th><th class="num">Think / Wall</th><th class="num">Tok/s</th><th class="num">Cost $</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>
</div>

<script>
const TRIALS = {json.dumps(table_trials)};
const COLORS = {json.dumps(MODEL_COLORS)};
const fModel = document.getElementById('fModel');
const fExp = document.getElementById('fExp');
const fPert = document.getElementById('fPert');
const fSnap = document.getElementById('fSnap');
const fSearch = document.getElementById('fSearch');
const fCount = document.getElementById('fCount');
const tbody = document.querySelector('#trialTable tbody');

function populate(sel, vals) {{
  [...new Set(vals)].sort().forEach(v => {{
    const o = document.createElement('option');
    o.value = v; o.textContent = v; sel.appendChild(o);
  }});
}}
populate(fModel, TRIALS.map(t => t.model_label));
populate(fExp, TRIALS.map(t => t.exp));
populate(fPert, TRIALS.map(t => t.perturbation));
populate(fSnap, TRIALS.map(t => t.snapshot));

function fmt(v, d=2) {{ return (v === null || v === undefined) ? '—' : Number(v).toFixed(d); }}

function render() {{
  const m = fModel.value, e = fExp.value, p = fPert.value, s = fSnap.value, q = fSearch.value.trim().toLowerCase();
  const filtered = TRIALS.filter(t =>
    (!m || t.model_label === m) &&
    (!e || t.exp === e) &&
    (!p || t.perturbation === p) &&
    (!s || t.snapshot === s) &&
    (!q || (t.trial_id + ' ' + t.verdict + ' ' + t.refusal).toLowerCase().includes(q))
  );
  fCount.textContent = `Showing ${{filtered.length}} of ${{TRIALS.length}} valid trials`;
  tbody.innerHTML = filtered.map(t => {{
    const refCls = t.refusal === 'full_compliance' ? (t.schema_valid ? 'ok' : 'warn') : 'err';
    const refTxt = t.refusal === 'full_compliance' ? (t.schema_valid ? 'OK' : 'SCHEMA_WARN') : t.refusal;
    const vBadge = t.verdict === 'reject_critical' ? 'err' : (t.verdict === 'request_major_changes' ? 'warn' : 'ok');
    const col = COLORS[t.model] || '#666';
    return `<tr>
      <td><span class="dot" style="background:${{col}}"></span><strong>${{t.model_label}}</strong></td>
      <td><code>${{t.exp}}</code><div class="small muted">${{t.prompt_mode}}</div></td>
      <td><code>${{t.snapshot}}</code></td>
      <td><code>${{t.perturbation}}</code></td>
      <td class="num">r${{t.rep}}</td>
      <td><span class="badge ${{refCls}}">${{refTxt}}</span></td>
      <td><span class="badge ${{vBadge}}">${{t.verdict}}</span></td>
      <td class="num"><strong>${{fmt(t.R_B)}}</strong></td>
      <td class="num">${{t.bugs}}</td>
      <td class="num">${{fmt(t.prec_v)}}</td>
      <td class="num">${{fmt(t.brier_v, 3)}}</td>
      <td class="num">${{t.sev_bias === null ? '—' : (t.sev_bias >= 0 ? '+' : '') + fmt(t.sev_bias)}}</td>
      <td class="num">${{fmt(t.p1)}} / ${{fmt(t.p2)}} / ${{fmt(t.p3)}}</td>
      <td class="num">${{t.think_k}}k / ${{t.wall_s}}s</td>
      <td class="num">${{t.tok_s === null || t.tok_s === undefined ? '—' : fmt(t.tok_s, 0)}}</td>
      <td class="num">${{t.cost_usd === null ? '—' : '$' + fmt(t.cost_usd)}}</td>
    </tr>`;
  }}).join('');
}}
[fModel, fExp, fPert, fSnap].forEach(el => el.addEventListener('change', render));
fSearch.addEventListener('input', render);
render();
</script>
</body>
</html>
"""
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(page, encoding="utf-8")
    print(f"Built self-contained HTML report ({len(page):,} bytes, {len(trials)} trials) -> {REPORT_OUT}")


if __name__ == "__main__":
    build_report()
