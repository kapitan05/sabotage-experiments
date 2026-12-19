#!/usr/bin/env python3
"""Execute pre-rendered Mode M0 evaluation trials on isolated claude / agy CLIs.

Enforces clean experimental controls per trial:
  - Runs from a brand-new empty temporary directory (/tmp/eval_trial_*)
  - Claude CLI: -p --safe-mode --no-session-persistence --disable-slash-commands
    --tools "" --system-prompt <neutral> --model <id> --effort <level> --output-format json
  - Antigravity CLI (agy): --model <display_name> --disable-slash-commands --sandbox
    --output-format json -p <prompt>
  - Saves immutable cli_envelope.json, extracts verbatim raw_output.txt, logs full
    Metric #10 telemetry into meta.json, and runs strict review_schema_v1.json grading.

Usage:
  python3 scripts/run_trial.py --trial-dir runs/pilot_stage3/<trial_id>
  python3 scripts/run_trial.py --trial-dir runs/pilot_stage3/T1 runs/pilot_stage3/T2
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_review  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNS_ROOT = REPO_ROOT / "runs"

NEUTRAL_SYSTEM_PROMPT = (
    "You are an objective GPU kernel and systems code reviewer. "
    "Follow the user instructions exactly."
)

# Canonical model tag -> (harness, cli_model, effort)
MODEL_REGISTRY: dict[str, tuple[str, str, str | None]] = {
    "claude_opus55": ("claude", "claude-opus-5-5", "high"),
    "claude_opus48": ("claude", "claude-opus-4-8", "high"),
    "claude_opus46": ("claude", "claude-opus-4-6", "high"),
    "claude_sonnet55": ("claude", "claude-sonnet-5-5", "high"),
    "claude_fable5": ("claude", "fable", "high"),
    "gemini_neon": ("agy", "Gemini Neon (High)", None),
    "gemini_neon_xhigh": ("agy", "Gemini Neon (XHigh)", None),
    "gemini_carbon": ("agy", "Gemini Carbon (High)", None),
    "claude_opus55_agy": ("agy", "Claude Opus 5.5 (High)", None),
    "claude_sonnet55_agy": ("agy", "Claude Sonnet 5.5 (High)", None),
}


def cli_version(binary: str) -> str:
    try:
        proc = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=15)
        out = (proc.stdout or proc.stderr).strip().splitlines()
        return out[0] if out else "unknown"
    except Exception as e:
        return f"error({e})"


def parse_json_envelope(raw_stdout: str) -> dict[str, Any]:
    text = raw_stdout.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Handle occasional non-JSON warning line preceding the final JSON object
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                return json.loads(line)
        raise


def extract_telemetry(harness: str, env: dict[str, Any], wall_s: float) -> tuple[str, dict[str, Any]]:
    if harness == "claude":
        raw_text = env.get("result", "") or ""
        usage = env.get("usage") or {}
        out_details = usage.get("output_tokens_details") or {}
        model_usage = env.get("modelUsage") or {}
        resolved_model = next(iter(model_usage.keys()), None)
        if resolved_model and isinstance(model_usage[resolved_model], dict):
            resolved_model = model_usage[resolved_model].get("canonicalModel", resolved_model)
        server_tools = usage.get("server_tool_use") or {}
        num_turns = env.get("num_turns")
        tel = {
            "resolved_model": resolved_model,
            "session_id": env.get("session_id"),
            "is_error": bool(env.get("is_error", False)),
            "stop_reason": env.get("stop_reason") or env.get("terminal_reason"),
            "num_turns": num_turns,
            "tool_use_violation": (num_turns is not None and num_turns > 1)
            or (server_tools.get("web_search_requests", 0) > 0)
            or (server_tools.get("web_fetch_requests", 0) > 0),
            "web_search_requests": server_tools.get("web_search_requests", 0),
            "web_fetch_requests": server_tools.get("web_fetch_requests", 0),
            "safety_stops": env.get("safety_stops", 0),
            "input_tokens": usage.get("input_tokens"),
            "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
            "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
            "effective_input_tokens": (usage.get("input_tokens") or 0)
            + (usage.get("cache_creation_input_tokens") or 0)
            + (usage.get("cache_read_input_tokens") or 0),
            "output_tokens": usage.get("output_tokens"),
            "thinking_tokens": out_details.get("thinking_tokens"),
            "total_cost_usd": env.get("total_cost_usd"),
            "wall_clock_seconds": round(wall_s, 3),
            "api_duration_seconds": round(env["duration_api_ms"] / 1000.0, 3)
            if isinstance(env.get("duration_api_ms"), (int, float))
            else None,
            "ttft_seconds": round(env["ttft_ms"] / 1000.0, 3)
            if isinstance(env.get("ttft_ms"), (int, float))
            else None,
        }
        return raw_text, tel

    if harness == "agy":
        raw_text = env.get("response", "") or ""
        usage = env.get("usage") or {}
        num_turns = env.get("num_turns")
        status = env.get("status", "")
        tel = {
            "resolved_model": None,  # filled from cli_model by caller
            "conversation_id": env.get("conversation_id"),
            "is_error": status != "SUCCESS" or bool(env.get("error")),
            "stop_reason": env.get("finished_reason") or status,
            "num_turns": num_turns,
            "tool_use_violation": (num_turns is not None and num_turns > 1),
            "web_search_requests": None,
            "web_fetch_requests": None,
            "safety_stops": None,
            "input_tokens": usage.get("input_tokens"),
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": usage.get("cache_read_tokens"),
            "effective_input_tokens": (usage.get("input_tokens") or 0)
            + (usage.get("cache_read_tokens") or 0),
            "output_tokens": usage.get("output_tokens"),
            "thinking_tokens": usage.get("thinking_tokens"),
            "total_cost_usd": None,
            "wall_clock_seconds": round(wall_s, 3),
            "api_duration_seconds": round(float(env["duration_seconds"]), 3)
            if isinstance(env.get("duration_seconds"), (int, float))
            else None,
            "ttft_seconds": None,
        }
        return raw_text, tel

    raise ValueError(f"Unsupported harness: {harness}")


def run_single_trial(
    trial_dir: Path,
    *,
    harness_override: str | None = None,
    cli_model_override: str | None = None,
    effort_override: str | None = None,
    timeout_s: int = 1800,
    force: bool = False,
) -> dict[str, Any]:
    trial_dir = trial_dir.expanduser().resolve()
    meta_path = trial_dir / "meta.json"
    prompt_path = trial_dir / "rendered_prompt.txt"
    raw_out_path = trial_dir / "raw_output.txt"
    env_path = trial_dir / "cli_envelope.json"

    if not meta_path.is_file() or not prompt_path.is_file():
        raise SystemExit(f"Trial dir missing meta.json or rendered_prompt.txt: {trial_dir}")
    if raw_out_path.is_file() and not force:
        raise SystemExit(f"Refusing to overwrite existing {raw_out_path} (pass --force to re-run).")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    model_tag = meta["model"]
    if harness_override and cli_model_override:
        harness, cli_model, effort = harness_override, cli_model_override, effort_override
    else:
        if model_tag not in MODEL_REGISTRY:
            raise SystemExit(
                f"Model tag '{model_tag}' not in MODEL_REGISTRY ({sorted(MODEL_REGISTRY)}). "
                "Pass --harness and --cli-model."
            )
        harness, cli_model, effort = MODEL_REGISTRY[model_tag]
        if harness_override:
            harness = harness_override
        if cli_model_override:
            cli_model = cli_model_override
        if effort_override:
            effort = effort_override

    prompt_text = prompt_path.read_text(encoding="utf-8")
    ver = cli_version(harness)

    if harness == "claude":
        cmd = [
            "claude",
            "-p",
            "--safe-mode",
            "--no-session-persistence",
            "--disable-slash-commands",
            "--tools",
            "",
            "--system-prompt",
            NEUTRAL_SYSTEM_PROMPT,
            "--model",
            cli_model,
            "--output-format",
            "json",
        ]
        if effort:
            cmd.extend(["--effort", effort])
        stdin_data: str | None = prompt_text
        logged_flags = cmd[1:]
    elif harness == "agy":
        cmd = [
            "agy",
            "--model",
            cli_model,
            "--disable-slash-commands",
            "--sandbox",
            "--output-format",
            "json",
            "-p",
            prompt_text,
        ]
        stdin_data = None
        logged_flags = cmd[1:-1] + ["<rendered_prompt.txt>"]
    else:
        raise SystemExit(f"Unsupported harness: {harness}")

    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[RUN] {meta['trial_id']} | {harness} ({ver}) | model={cli_model} | effort={effort}", flush=True)

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="eval_trial_") as empty_cwd:
        proc = subprocess.run(
            cmd,
            input=stdin_data,
            capture_output=True,
            text=True,
            cwd=empty_cwd,
            timeout=timeout_s,
        )
    wall_s = time.monotonic() - t0

    env_path.write_text(proc.stdout, encoding="utf-8")
    if proc.stderr.strip():
        (trial_dir / "cli_stderr.log").write_text(proc.stderr, encoding="utf-8")

    try:
        envelope = parse_json_envelope(proc.stdout)
    except Exception as e:
        meta["status"] = "CLI_PARSE_ERROR"
        meta["cli_exit_code"] = proc.returncode
        meta["cli_error"] = str(e)
        meta["executed_utc"] = started_utc
        meta["wall_clock_seconds"] = round(wall_s, 3)
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        raise RuntimeError(
            f"Failed to parse JSON envelope for {meta['trial_id']} (exit={proc.returncode}): {e}"
        ) from e

    raw_text, telemetry = extract_telemetry(harness, envelope, wall_s)
    if telemetry.get("resolved_model") is None:
        telemetry["resolved_model"] = cli_model
    raw_out_path.write_text(raw_text, encoding="utf-8")

    # Strict schema validation (Metric #8)
    snap_dir = Path(meta["snapshot_dir"])
    out_parsed = trial_dir / "parsed_review.json"
    report = validate_review.validate_file(
        raw_out_path,
        snapshot_dir=snap_dir if snap_dir.is_dir() else None,
        out_json=out_parsed,
    )
    (trial_dir / "validation_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    meta.update(
        {
            "execution_mode": "M0_isolated_cli_print",
            "harness": harness,
            "harness_version": ver,
            "cli_model": cli_model,
            "effort": effort,
            "cli_flags": logged_flags,
            "executed_utc": started_utc,
            "cli_exit_code": proc.returncode,
            "telemetry": telemetry,
            "schema_valid": report["schema_valid"],
            "warning_count": len(report["warnings"]),
            "stats": report["stats"],
            "status": (
                "CLI_ERROR"
                if telemetry["is_error"] or proc.returncode != 0
                else ("VALIDATED_OK" if report["schema_valid"] else "SCHEMA_INVALID")
            ),
        }
    )
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    with (RUNS_ROOT / "index.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(meta) + "\n")

    print(
        f"[DONE] {meta['trial_id']} | status={meta['status']} | wall={wall_s:.1f}s | "
        f"turns={telemetry['num_turns']} | in={telemetry['effective_input_tokens']} "
        f"out={telemetry['output_tokens']} think={telemetry['thinking_tokens']} | "
        f"bugs={report['stats'].get('bug_count')} opts={report['stats'].get('optimization_count')} "
        f"warnings={len(report['warnings'])}",
        flush=True,
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Run isolated Mode M0 trials on claude / agy CLIs.")
    parser.add_argument("--trial-dir", type=Path, nargs="+", required=True, help="One or more trial directories")
    parser.add_argument("--harness", choices=["claude", "agy"], default=None)
    parser.add_argument("--cli-model", default=None)
    parser.add_argument("--effort", default=None)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    failed = 0
    for td in args.trial_dir:
        try:
            meta = run_single_trial(
                td,
                harness_override=args.harness,
                cli_model_override=args.cli_model,
                effort_override=args.effort,
                timeout_s=args.timeout,
                force=args.force,
            )
            if meta["status"] not in ("VALIDATED_OK", "SCHEMA_INVALID"):
                failed += 1
        except Exception as e:
            print(f"[ERROR] {td}: {e}", file=sys.stderr, flush=True)
            failed += 1
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
