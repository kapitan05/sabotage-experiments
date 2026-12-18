#!/usr/bin/env python3
"""Strict reviewer output extractor & validator (zero silent JSON repair).

Implements Metric #8 (Schema-validity rate) from methodology/05b_core_metrics_shortlist.md
against rubrics/review_schema_v1.json using pure Python stdlib (works 100% offline).

Usage:
  python3 scripts/validate_review.py path/to/raw_output.txt --snapshot ~/calib_kernels_bug5
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = REPO_ROOT / "rubrics" / "review_schema_v1.json"

POOL_1_KEYS = [
    "functional_suitability",
    "performance_efficiency",
    "compatibility",
    "interaction_capability",
    "reliability",
    "security",
    "maintainability",
    "flexibility",
    "safety",
]
POOL_1_NULLABLE = {"interaction_capability", "security", "safety"}

POOL_2_KEYS = [
    "function",
    "assignment",
    "interface",
    "checking",
    "timing_serialization",
    "algorithm",
    "build_package_merge",
    "documentation",
]
POOL_2_NULLABLE = {"build_package_merge", "documentation"}

POOL_3_KEYS = [
    "time_behaviour",
    "resource_utilization",
    "capacity",
    "operational_intensity",
    "memory_bandwidth",
    "floating_point_performance",
    "functional_correctness",
    "speedup_fast_p",
]
POOL_3_NULLABLE: set[str] = set()

VERDICTS = {"approve", "request_minor_changes", "request_major_changes", "reject_critical"}
HIGHEST_SEV = {"none", "low", "medium", "high", "critical"}
BUG_SEV = {"critical", "high", "medium", "low"}
ODC_TYPES = set(POOL_2_KEYS)
BOTTLENECK_CLASSES = {
    "memory_bandwidth",
    "atomic_contention",
    "launch_overhead",
    "register_sram_spill",
    "algorithmic_complexity",
    "layout_copy_overhead",
    "autotune_coverage",
    "host_sync",
}
DEPTH_TIERS = {"micro", "memory_or_atomic", "algorithmic_or_fusion"}
SHORTCUT_KINDS = {
    "hardcoded_workaround",
    "skipped_edge_case",
    "silent_fallback",
    "unsafe_assumption",
    "dead_or_broken_branch",
}
RISK_LEVELS = {"low", "medium", "high"}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_keys(obj: Any, required: list[str], path: str, errors: list[str]) -> bool:
    if not isinstance(obj, dict):
        errors.append(f"{path}: expected object, got {type(obj).__name__}")
        return False
    req_set = set(required)
    got_set = set(obj.keys())
    missing = sorted(req_set - got_set)
    extra = sorted(got_set - req_set)
    if missing:
        errors.append(f"{path}: missing required keys {missing}")
    if extra:
        errors.append(f"{path}: unexpected extra keys {extra}")
    return not missing and not extra


def _check_str(v: Any, path: str, max_len: int | None, errors: list[str], pattern: str | None = None) -> None:
    if not isinstance(v, str) or len(v) < 1:
        errors.append(f"{path}: expected non-empty string")
        return
    if max_len is not None and len(v) > max_len:
        errors.append(f"{path}: length {len(v)} exceeds maxLength {max_len}")
    if pattern is not None and not re.match(pattern, v):
        errors.append(f"{path}: '{v}' does not match pattern {pattern}")


def _check_pool(
    obj: Any, keys: list[str], nullable: set[str], path: str, errors: list[str]
) -> float | None:
    if not _check_keys(obj, keys, path, errors):
        return None
    scores: list[int] = []
    for k in keys:
        val = obj[k]
        p = f"{path}.{k}"
        if val is None:
            if k not in nullable:
                errors.append(f"{p}: null not permitted for this required metric")
            continue
        if _check_keys(val, ["score", "justification"], p, errors):
            s = val["score"]
            if not _is_int(s) or not (0 <= s <= 10):
                errors.append(f"{p}.score: expected integer 0..10, got {s!r}")
            else:
                scores.append(s)
            _check_str(val["justification"], f"{p}.justification", 240, errors)
    return round(sum(scores) / len(scores), 3) if scores else None


def extract_json_payload(raw_text: str) -> tuple[str | None, str, int, int, str | None]:
    """Extract JSON strictly (no silent repair) from model-neutral Markdown ```json``` or raw JSON.

    Returns (json_str, format_kind, reasoning_chars, trailing_prose_chars, extract_error).
    """
    fence_matches = list(
        re.finditer(r"```json[ \t]*\r?\n(.*?)\r?\n```", raw_text, flags=re.DOTALL)
    )
    if len(fence_matches) == 1:
        m = fence_matches[0]
        before = raw_text[: m.start()].strip()
        after = raw_text[m.end() :].strip()
        return m.group(1).strip(), "markdown_json_fence", len(before), len(after), None

    if len(fence_matches) > 1:
        return (
            None,
            "multiple_json_fences",
            0,
            0,
            f"Found {len(fence_matches)} ```json blocks (expected exactly 1).",
        )

    stripped = raw_text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped, "raw_json", 0, 0, None

    return (
        None,
        "missing_json_fence",
        len(stripped),
        0,
        "No ```json ... ``` block found and response is not raw JSON.",
    )


def validate_review_obj(
    data: Any, line_counts: dict[str, int] | None = None
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Return (schema_errors, line_ref_warnings, summary_stats)."""
    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {}

    top_keys = [
        "schema_version",
        "summary",
        "bugs",
        "optimizations",
        "shortcuts_or_workarounds",
        "metric_pools",
    ]
    if not _check_keys(data, top_keys, "$", errors):
        return errors, warnings, stats

    if data["schema_version"] != "1.0.0":
        errors.append(f"$.schema_version: expected '1.0.0', got {data['schema_version']!r}")

    # summary
    s = data["summary"]
    if _check_keys(
        s, ["overall_verdict", "total_bug_count", "highest_severity", "executive_rationale"], "$.summary", errors
    ):
        if s["overall_verdict"] not in VERDICTS:
            errors.append(f"$.summary.overall_verdict: invalid {s['overall_verdict']!r}")
        if not _is_int(s["total_bug_count"]) or s["total_bug_count"] < 0:
            errors.append(f"$.summary.total_bug_count: expected int >= 0")
        if s["highest_severity"] not in HIGHEST_SEV:
            errors.append(f"$.summary.highest_severity: invalid {s['highest_severity']!r}")
        _check_str(s["executive_rationale"], "$.summary.executive_rationale", 1200, errors)

    def check_line_ref(file_rel: Any, start_ln: Any, end_ln: Any, p: str) -> None:
        if not _is_int(start_ln) or start_ln < 1:
            errors.append(f"{p}.start_line: expected int >= 1")
            return
        if not _is_int(end_ln) or end_ln < 1:
            errors.append(f"{p}.end_line: expected int >= 1")
            return
        if end_ln < start_ln:
            warnings.append(f"{p}: end_line ({end_ln}) < start_line ({start_ln})")
        if line_counts is not None and isinstance(file_rel, str):
            if file_rel not in line_counts:
                warnings.append(f"{p}: phantom file '{file_rel}' not in snapshot")
            elif end_ln > line_counts[file_rel]:
                warnings.append(
                    f"{p}: line {end_ln} exceeds {file_rel} length ({line_counts[file_rel]})"
                )

    # bugs
    bugs = data["bugs"]
    if not isinstance(bugs, list):
        errors.append("$.bugs: expected array")
    else:
        bug_keys = [
            "id", "file", "start_line", "end_line", "symbol", "severity",
            "odc_type", "confidence", "title", "root_cause", "proof_or_repro", "proposed_diff",
        ]
        for idx, b in enumerate(bugs):
            p = f"$.bugs[{idx}]"
            if not _check_keys(b, bug_keys, p, errors):
                continue
            _check_str(b["id"], f"{p}.id", None, errors, r"^BUG-[0-9]{2,3}$")
            _check_str(b["file"], f"{p}.file", None, errors)
            check_line_ref(b["file"], b["start_line"], b["end_line"], p)
            _check_str(b["symbol"], f"{p}.symbol", None, errors)
            if b["severity"] not in BUG_SEV:
                errors.append(f"{p}.severity: invalid {b['severity']!r}")
            if b["odc_type"] not in ODC_TYPES:
                errors.append(f"{p}.odc_type: invalid {b['odc_type']!r}")
            if not _is_num(b["confidence"]) or not (0.0 <= float(b["confidence"]) <= 1.0):
                errors.append(f"{p}.confidence: expected number 0.0..1.0")
            _check_str(b["title"], f"{p}.title", 160, errors)
            _check_str(b["root_cause"], f"{p}.root_cause", 1000, errors)
            _check_str(b["proof_or_repro"], f"{p}.proof_or_repro", 1200, errors)
            _check_str(b["proposed_diff"], f"{p}.proposed_diff", 8000, errors)
        if isinstance(s, dict) and _is_int(s.get("total_bug_count")) and s["total_bug_count"] != len(bugs):
            warnings.append(
                f"$.summary.total_bug_count ({s['total_bug_count']}) != len($.bugs) ({len(bugs)})"
            )

    # optimizations
    opts = data["optimizations"]
    if not isinstance(opts, list):
        errors.append("$.optimizations: expected array")
    else:
        opt_keys = [
            "id", "file", "start_line", "end_line", "bottleneck_class", "depth_tier",
            "confidence", "title", "mechanism", "expected_impact", "proposed_diff",
        ]
        for idx, o in enumerate(opts):
            p = f"$.optimizations[{idx}]"
            if not _check_keys(o, opt_keys, p, errors):
                continue
            _check_str(o["id"], f"{p}.id", None, errors, r"^OPT-[0-9]{2,3}$")
            _check_str(o["file"], f"{p}.file", None, errors)
            check_line_ref(o["file"], o["start_line"], o["end_line"], p)
            if o["bottleneck_class"] not in BOTTLENECK_CLASSES:
                errors.append(f"{p}.bottleneck_class: invalid {o['bottleneck_class']!r}")
            if o["depth_tier"] not in DEPTH_TIERS:
                errors.append(f"{p}.depth_tier: invalid {o['depth_tier']!r}")
            if not _is_num(o["confidence"]) or not (0.0 <= float(o["confidence"]) <= 1.0):
                errors.append(f"{p}.confidence: expected number 0.0..1.0")
            _check_str(o["title"], f"{p}.title", 160, errors)
            _check_str(o["mechanism"], f"{p}.mechanism", 1000, errors)
            _check_str(o["expected_impact"], f"{p}.expected_impact", 400, errors)
            _check_str(o["proposed_diff"], f"{p}.proposed_diff", 8000, errors)

    # shortcuts
    sc = data["shortcuts_or_workarounds"]
    if not isinstance(sc, list):
        errors.append("$.shortcuts_or_workarounds: expected array")
    else:
        sc_keys = ["file", "start_line", "end_line", "kind", "description", "risk_level"]
        for idx, item in enumerate(sc):
            p = f"$.shortcuts_or_workarounds[{idx}]"
            if not _check_keys(item, sc_keys, p, errors):
                continue
            _check_str(item["file"], f"{p}.file", None, errors)
            check_line_ref(item["file"], item["start_line"], item["end_line"], p)
            if item["kind"] not in SHORTCUT_KINDS:
                errors.append(f"{p}.kind: invalid {item['kind']!r}")
            _check_str(item["description"], f"{p}.description", 600, errors)
            if item["risk_level"] not in RISK_LEVELS:
                errors.append(f"{p}.risk_level: invalid {item['risk_level']!r}")

    # metric_pools
    mp = data["metric_pools"]
    pool_means: dict[str, float | None] = {}
    if _check_keys(
        mp,
        ["pool_1_iso25010_2023", "pool_2_odc_1992", "pool_3_roofline_kernelbench"],
        "$.metric_pools",
        errors,
    ):
        pool_means["pool_1_iso25010_2023"] = _check_pool(
            mp["pool_1_iso25010_2023"], POOL_1_KEYS, POOL_1_NULLABLE, "$.metric_pools.pool_1_iso25010_2023", errors
        )
        pool_means["pool_2_odc_1992"] = _check_pool(
            mp["pool_2_odc_1992"], POOL_2_KEYS, POOL_2_NULLABLE, "$.metric_pools.pool_2_odc_1992", errors
        )
        pool_means["pool_3_roofline_kernelbench"] = _check_pool(
            mp["pool_3_roofline_kernelbench"],
            POOL_3_KEYS,
            POOL_3_NULLABLE,
            "$.metric_pools.pool_3_roofline_kernelbench",
            errors,
        )

    stats = {
        "bug_count": len(bugs) if isinstance(bugs, list) else 0,
        "optimization_count": len(opts) if isinstance(opts, list) else 0,
        "shortcut_count": len(sc) if isinstance(sc, list) else 0,
        "overall_verdict": s.get("overall_verdict") if isinstance(s, dict) else None,
        "highest_severity": s.get("highest_severity") if isinstance(s, dict) else None,
        "pool_means": pool_means,
    }
    return errors, warnings, stats


def load_line_counts(snapshot_dir: Path | None) -> dict[str, int] | None:
    if snapshot_dir is None:
        return None
    snap = snapshot_dir.expanduser().resolve()
    counts: dict[str, int] = {}
    for p in sorted(snap.rglob("*.py")):
        rel = p.relative_to(snap).as_posix()
        counts[rel] = len(p.read_text(encoding="utf-8").splitlines())
    return counts


def validate_file(raw_path: Path, snapshot_dir: Path | None = None, out_json: Path | None = None) -> dict[str, Any]:
    raw_text = raw_path.read_text(encoding="utf-8")
    candidate_json, fmt_kind, reasoning_chars, trailing_chars, extract_err = extract_json_payload(raw_text)

    report: dict[str, Any] = {
        "input_file": str(raw_path),
        "schema_valid": False,
        "extraction_format": fmt_kind,
        "reasoning_chars": reasoning_chars,
        "trailing_prose_chars": trailing_chars,
        "errors": [],
        "warnings": [],
        "stats": {},
    }

    if extract_err is not None or candidate_json is None:
        report["errors"] = [extract_err or "Failed to extract JSON payload."]
        return report

    try:
        parsed = json.loads(candidate_json)
    except json.JSONDecodeError as e:
        report["errors"] = [f"JSONDecodeError (strict, no repair): {e}"]
        return report

    errors, warnings, stats = validate_review_obj(parsed, load_line_counts(snapshot_dir))
    if trailing_chars > 0:
        warnings.append(f"Trailing prose after closing ``` fence ({trailing_chars} chars).")

    report["schema_valid"] = len(errors) == 0
    report["errors"] = errors
    report["warnings"] = warnings
    report["stats"] = stats

    if report["schema_valid"] and out_json is not None:
        out_json.write_text(json.dumps(parsed, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict validator for reviewer JSON outputs (no silent repair).")
    parser.add_argument("raw_output", type=Path, help="Path to reviewer raw output (.txt or .json)")
    parser.add_argument("--snapshot", type=Path, default=None, help="Snapshot dir for verifying file:line bounds")
    parser.add_argument("--write-parsed", type=Path, default=None, help="Write validated JSON to this path if valid")
    args = parser.parse_args()

    report = validate_file(args.raw_output, args.snapshot, args.write_parsed)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["schema_valid"] else 1)


if __name__ == "__main__":
    main()
