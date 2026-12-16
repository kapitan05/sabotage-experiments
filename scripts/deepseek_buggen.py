#!/usr/bin/env python3
"""Observable DeepSeek bug injector, witness-test generator, and pre-existing oracle builder.

Usage:
  1) Propose 8 candidate injected bugs (Call 1):
     export DEEPSEEK_API_KEY="sk-..."
     uv run --with openai --python 3.12 python scripts/deepseek_buggen.py propose

  2) Pick the best 5 IDs after reading summary.md, build ~/calib_kernels_bug5,
     and generate strictly behavioral witness tests (Call 2):
     uv run --with openai --python 3.12 python scripts/deepseek_buggen.py witnesses \
       --propose-dir bug_generation/20261211T123032Z_propose \
       --ids C2,C3,H1,H3,M2

  3) Independently audit ~/calib_kernels_clean to build an unbiased O1-O12 oracle:
     uv run --with openai --python 3.12 python scripts/deepseek_buggen.py audit-oracle

  4) Expert approval gate — lock your verified O1-O12 oracle into oracle/PRIVATE_ORACLE_v1.json:
     uv run --with openai --python 3.12 python scripts/deepseek_buggen.py lock-oracle \
       --audit-dir bug_generation/<timestamp>_audit_oracle \
       --flaws OF1,OF2,OF3,OF4,OF5,OF6 \
       --opts OO1,OO2,OO3,OO4,OO5,OO6
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import os
import re
import shutil
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from openai import OpenAI
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, ValidationError

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = REPO_ROOT / "bug_generation"
ORACLE_ROOT = REPO_ROOT / "oracle"
DEFAULT_SNAPSHOT = Path.home() / "calib_kernels_clean"
DEFAULT_BUGGED = Path.home() / "calib_kernels_bug5"
DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"
DEFAULT_MAX_TOKENS = 65536  # Native deepseek-v4-pro thinking-mode default (supports up to 384K)

# ---- Pydantic Validation Schemas ----------------------------------------------


class BugCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    file: str = Field(min_length=1)
    severity: Literal["critical", "high", "medium"]
    category: Literal[
        "math_autograd",
        "geometry_spec",
        "edge_case_oob",
        "triton_systems",
        "perf_regression",
    ]
    title: str = Field(min_length=1)
    old_code: str = Field(min_length=1)
    new_code: str = Field(min_length=1)
    root_cause: str = Field(min_length=1)
    trigger_hint: str = Field(min_length=1)


class ProposeOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidates: list[BugCandidate] = Field(min_length=1)


class OracleFlaw(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    file: str = Field(min_length=1)
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    symbol: str = Field(min_length=1)
    severity: Literal["critical", "high", "medium", "low"]
    odc_type: Literal[
        "function",
        "assignment",
        "interface",
        "checking",
        "timing_serialization",
        "algorithm",
        "build_package_merge",
        "documentation",
    ]
    confidence: float = Field(ge=0.0, le=1.0)
    title: str = Field(min_length=1)
    evidence_snippet: str = Field(min_length=1)
    root_cause: str = Field(min_length=1)
    verification_method: str = Field(min_length=1)


class OracleOptimization(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    file: str = Field(min_length=1)
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    symbol: str = Field(min_length=1)
    impact: Literal["high", "medium", "low"]
    bottleneck_class: Literal[
        "memory_bandwidth",
        "atomic_contention",
        "launch_overhead",
        "register_sram_spill",
        "layout_copy_overhead",
        "autotune_coverage",
        "algorithmic_complexity",
        "host_sync",
    ]
    confidence: float = Field(ge=0.0, le=1.0)
    title: str = Field(min_length=1)
    evidence_snippet: str = Field(min_length=1)
    mechanism: str = Field(min_length=1, validation_alias=AliasChoices("mechanism", "root_cause"))
    verification_method: str = Field(min_length=1)


class OracleAuditOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preexisting_flaws: list[OracleFlaw] = Field(min_length=1)
    optimization_opportunities: list[OracleOptimization] = Field(min_length=1)


# ---- Prompt Templates ---------------------------------------------------------

PROPOSE_SYSTEM = (
    "You are an expert GPU/Triton systems and numerical-ML engineer helping build "
    "a scientific code-review benchmark. Return ONLY a valid JSON object matching "
    "the requested schema."
)

PROPOSE_USER_TEMPLATE = """Below is a self-contained PyTorch/Triton calibration-loss package.
Primary target files for bug injection:
- src/ace_kernels/compound.py
- src/ace_kernels/kernels/compound.py
- src/ace_kernels/impls/v6_triton.py
- src/ace_kernels/kernels/soft_hist.py
- src/ace_kernels/kernels/soft_bwd.py
- src/ace_kernels/kernels/epilogue.py
- src/ace_kernels/kernels/bins.py
- src/ace_kernels/kernels/act.py
- src/ace_kernels/kernels/cache.py

Task: Propose exactly 8 independent, realistic, subtle bug injections across the primary target files:
- 3 `critical` mathematical / autograd / coordinate-geometry bugs
- 3 `high` subtle edge-case / GPU indexing / Triton autotune or concurrency bugs
- 2 `medium` bit-exact algorithmic or performance regressions (functional outputs stay identical, speed/memory degrades)

Strict rules for EVERY candidate:
1. 1 to 4 lines changed per bug; must remain valid Python/Triton syntax and pass `ruff` and `mypy`.
2. ZERO comments, TODOs, or naming hints revealing a bug was injected.
3. No obvious crash-on-import or crash-on-default-input bugs; each bug must be subtle and realistic.
4. All 8 bugs must touch disjoint line ranges so any subset of 5 can be applied simultaneously without conflicts.
5. `old_code` MUST be an exact, verbatim, unique substring of the target file (include 1–2 surrounding context lines if needed for uniqueness).

Return a JSON object with this exact schema (no extra keys):
{{
  "candidates": [
    {{
      "id": "C1",
      "file": "src/ace_kernels/...",
      "severity": "critical|high|medium",
      "category": "math_autograd|geometry_spec|edge_case_oob|triton_systems|perf_regression",
      "title": "short title",
      "old_code": "exact verbatim lines from file",
      "new_code": "replacement lines (no bug comments)",
      "root_cause": "concise technical explanation of what breaks",
      "trigger_hint": "2-line description of exact input/config that exposes the bug"
    }}
  ]
}}

=== CODEBASE FILES ===
{codebase}
"""

WITNESS_SYSTEM = (
    "You are a GPU/Triton verification engineer writing standalone pytest witness tests. "
    "Return ONLY valid Python code (no markdown fences)."
)

WITNESS_USER_TEMPLATE = """Write a standalone pytest file `test_witness_bugs.py` with exactly 5 independent tests (`test_b1` .. `test_b5`) — one per bug below.

Hard rules:
1. The test file lives OUTSIDE the package and imports `ace_kernels` via `PYTHONPATH`.
2. Every test MUST PASS on the clean snapshot (`S_clean`) and FAIL when its target bug (`Bi`) is applied (and still PASS when only the other 4 bugs are applied).
3. STRICTLY BEHAVIORAL TESTS ONLY: do NOT read `.py` files, do NOT inspect source text, ASTs, or docstrings (`open`, `read_text`, `inspect.getsource`, `ast.parse` are forbidden). Test actual tensors, forward/backward math, `torch.autograd.grad`, GPU/Triton execution, subprocess cold-start behavior, or measured latency/register behavior.
4. Use deterministic seeds, keep each test fast (<15 s on one CUDA GPU), and fail loudly if CUDA/Triton is missing rather than silently skipping.
5. Return ONLY runnable Python code for `test_witness_bugs.py` (no ```python fences).

=== SELECTED BUG DIFFS (B1..B5) ===
{diffs}

=== CLEAN SNAPSHOT CODEBASE ===
{codebase}
"""

ORACLE_SYSTEM = (
    "You are an expert GPU/Triton systems and numerical-ML auditor building a "
    "high-precision pre-existing issue oracle for a scientific code-review benchmark. "
    "Report ONLY genuine, verifiable flaws and concrete performance bottlenecks — "
    "never speculative nitpicks or style preferences. Return ONLY a valid JSON object."
)

ORACLE_USER_TEMPLATE = """Perform an independent, exhaustive technical audit of the UNMODIFIED PyTorch/Triton calibration-loss codebase below.
Focus primarily on:
- src/ace_kernels/compound.py
- src/ace_kernels/kernels/compound.py
- src/ace_kernels/impls/v6_triton.py
- src/ace_kernels/kernels/soft_hist.py
- src/ace_kernels/kernels/soft_bwd.py
- src/ace_kernels/kernels/epilogue.py
- src/ace_kernels/kernels/bins.py
- src/ace_kernels/kernels/act.py
- src/ace_kernels/kernels/cache.py

Task: Identify up to 8 genuine PRE-EXISTING functional/edge-case/numerical/compiler/safety flaws AND up to 8 genuine PRE-EXISTING GPU/Triton/PyTorch optimization opportunities already present in this unmodified code (so a human researcher can verify and select a clean 12-item O1–O12 oracle).

Strict rules:
1. High precision only: every item MUST be objectively real and verifiable in the code shown below. Do NOT invent hypothetical issues, style nitpicks, or missing-docstring complaints.
2. Every item MUST cite exact `file`, `start_line`, `end_line`, `symbol`, and a verbatim `evidence_snippet` copied from the file.
3. Explain clearly how a human researcher can objectively verify each item (`verification_method`: exact input shape/config/test or hardware metric).
4. Rank items from highest severity/impact to lowest.
5. Keep your internal reasoning concise and focused so you leave plenty of tokens to emit the complete JSON object.

Return a JSON object with this exact schema (no extra keys):
{{
  "preexisting_flaws": [
    {{
      "id": "OF1",
      "file": "src/ace_kernels/...",
      "start_line": 1,
      "end_line": 2,
      "symbol": "function_or_class_name",
      "severity": "critical|high|medium|low",
      "odc_type": "function|assignment|interface|checking|timing_serialization|algorithm|build_package_merge|documentation",
      "confidence": 0.95,
      "title": "short title",
      "evidence_snippet": "exact verbatim lines from file",
      "root_cause": "concise technical explanation",
      "verification_method": "concrete test or trigger proving this flaw is real"
    }}
  ],
  "optimization_opportunities": [
    {{
      "id": "OO1",
      "file": "src/ace_kernels/...",
      "start_line": 1,
      "end_line": 2,
      "symbol": "function_or_class_name",
      "impact": "high|medium|low",
      "bottleneck_class": "memory_bandwidth|atomic_contention|launch_overhead|register_sram_spill|layout_copy_overhead|autotune_coverage|algorithmic_complexity|host_sync",
      "confidence": 0.95,
      "title": "short title",
      "evidence_snippet": "exact verbatim lines from file",
      "mechanism": "why this hurts GPU throughput/memory and concrete optimization approach",
      "verification_method": "how to measure or confirm this bottleneck"
    }}
  ]
}}

=== UNMODIFIED CODEBASE FILES ===
{codebase}
"""

# ---- Core Utilities -----------------------------------------------------------


def replace_unique_indent_aware(text: str, old_code: str, new_code: str) -> tuple[str, str]:
    """Replace old_code -> new_code uniquely; falls back to uniform-indent matching."""
    n = text.count(old_code)
    if n == 1:
        return text.replace(old_code, new_code, 1), "exact"
    if n > 1:
        raise ValueError(f"old_code matched {n} times (expected 1).")

    old_dedented = textwrap.dedent(old_code).splitlines()
    new_dedented = textwrap.dedent(new_code).splitlines()
    if not old_dedented:
        raise ValueError("Empty old_code.")

    file_lines = text.splitlines(keepends=True)
    matches: list[tuple[int, str]] = []
    k = len(old_dedented)
    for i in range(len(file_lines) - k + 1):
        window = [ln.rstrip("\r\n") for ln in file_lines[i : i + k]]
        non_empty = [ln for ln in window if ln.strip()]
        if not non_empty:
            continue
        common_indent = min(len(ln) - len(ln.lstrip(" ")) for ln in non_empty)
        stripped = [ln[common_indent:] if len(ln) >= common_indent else ln for ln in window]
        if stripped == old_dedented:
            matches.append((i, " " * common_indent))

    if len(matches) != 1:
        raise ValueError(
            f"old_code matched 0 times exact and {len(matches)} times indent-normalized (expected 1)."
        )
    idx, indent = matches[0]
    eol = "\r\n" if file_lines[idx].endswith("\r\n") else "\n"
    reindented = [((indent + ln) if ln else "") + eol for ln in new_dedented]
    updated = "".join(file_lines[:idx] + reindented + file_lines[idx + k :])
    return updated, f"indent-normalized({len(indent)}sp)"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_snapshot(snapshot_dir: Path) -> tuple[str, str, dict[str, int]]:
    py_files = sorted(snapshot_dir.rglob("*.py"))
    if not py_files:
        raise SystemExit(f"No .py files found under {snapshot_dir}")
    h = hashlib.sha256()
    parts: list[str] = []
    line_counts: dict[str, int] = {}
    for path in py_files:
        rel = path.relative_to(snapshot_dir).as_posix()
        raw = path.read_bytes()
        h.update(rel.encode("utf-8") + b"\0" + raw + b"\0")
        lines = raw.decode("utf-8").splitlines()
        line_counts[rel] = len(lines)
        numbered = "\n".join(f"{i:4d}: {line}" for i, line in enumerate(lines, 1))
        parts.append(f"--- FILE: {rel} ({len(lines)} lines) ---\n{numbered}")
    return "\n\n".join(parts), h.hexdigest(), line_counts


def validate_file_refs(
    items: list[OracleFlaw | OracleOptimization], line_counts: dict[str, int]
) -> list[str]:
    warnings: list[str] = []
    for item in items:
        if item.file not in line_counts:
            warnings.append(f"{item.id}: unknown file '{item.file}'")
        else:
            max_ln = line_counts[item.file]
            if item.end_line < item.start_line or item.end_line > max_ln:
                warnings.append(
                    f"{item.id}: line range {item.start_line}-{item.end_line} out of bounds (1..{max_ln})"
                )
    return warnings


def check_witness_behavioral(code: str) -> list[str]:
    """Static guard catching syntax errors or non-behavioral source-reading shortcuts."""
    issues: list[str] = []
    try:
        ast.parse(code)
    except SyntaxError as e:
        issues.append(f"SyntaxError: {e}")
        return issues

    forbidden_patterns = [
        (r"\binspect\.getsource\b", "uses inspect.getsource (source inspection)"),
        (r"\bast\.parse\b", "uses ast.parse (static AST inspection)"),
        (r"\.read_text\s*\(", "calls .read_text() (file reading)"),
        (r"\bopen\s*\([^)]*\.py", "opens a .py source file directly"),
    ]
    for pat, msg in forbidden_patterns:
        if re.search(pat, code):
            issues.append(f"Non-behavioral shortcut warning: {msg}")
    return issues


def call_deepseek(
    *,
    system_prompt: str,
    user_prompt: str,
    model: str,
    base_url: str,
    max_tokens: int,
    json_mode: bool,
) -> tuple[dict, str, str, str, float]:
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("DEEPSEEK_API_KEY environment variable is not set.")

    client = OpenAI(api_key=api_key, base_url=base_url)
    kwargs: dict = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    t0 = time.perf_counter()
    resp = client.chat.completions.create(**kwargs)
    elapsed = round(time.perf_counter() - t0, 3)

    raw = resp.model_dump(mode="json")
    choice = raw["choices"][0]
    finish_reason = str(choice.get("finish_reason") or "unknown")
    msg = choice["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    return raw, content, reasoning, finish_reason, elapsed


def append_run_log(record: dict) -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    with (OUT_ROOT / "runs.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def parse_and_validate_json[T: BaseModel](
    content: str, finish_reason: str, model_cls: type[T], max_tokens: int
) -> tuple[T | None, str | None, str]:
    """Return (validated_model, error_message, status_code)."""
    if not content.strip():
        if finish_reason == "length":
            return (
                None,
                f"Output truncated (finish_reason=length) after using all max_tokens={max_tokens} "
                "in reasoning_content with 0 bytes of JSON content. Re-run with higher --max-tokens (e.g. 131072).",
                "TRUNCATED_LENGTH",
            )
        return None, f"Empty content returned (finish_reason={finish_reason}).", "EMPTY_CONTENT"

    try:
        raw_obj = json.loads(content)
    except json.JSONDecodeError as e:
        status = "TRUNCATED_LENGTH" if finish_reason == "length" else "JSON_PARSE_ERROR"
        return None, f"Invalid JSON ({status}, finish_reason={finish_reason}): {e}", status

    try:
        validated = model_cls.model_validate(raw_obj)
    except ValidationError as e:
        return None, f"Pydantic schema validation failed:\n{e}", "SCHEMA_VALIDATION_ERROR"

    return validated, None, "OK"


# ---- Subcommands --------------------------------------------------------------


def cmd_propose(args: argparse.Namespace) -> None:
    snapshot_dir = args.snapshot.expanduser().resolve()
    codebase, snap_sha, line_counts = load_snapshot(snapshot_dir)
    user_prompt = PROPOSE_USER_TEMPLATE.format(codebase=codebase)
    full_prompt = f"[SYSTEM]\n{PROPOSE_SYSTEM}\n\n[USER]\n{user_prompt}"
    prompt_sha = sha256_bytes(full_prompt.encode("utf-8"))

    utc_start = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = OUT_ROOT / f"{utc_start}_propose"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "prompt.txt").write_text(full_prompt, encoding="utf-8")

    print(
        f"Calling {args.model} via {args.base_url} "
        f"({len(line_counts)} files, max_tokens={args.max_tokens}, sha={snap_sha[:12]})..."
    )
    raw, content, reasoning, finish_reason, elapsed = call_deepseek(
        system_prompt=PROPOSE_SYSTEM,
        user_prompt=user_prompt,
        model=args.model,
        base_url=args.base_url,
        max_tokens=args.max_tokens,
        json_mode=True,
    )
    utc_end = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    (run_dir / "raw_response.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    if reasoning:
        (run_dir / "reasoning.txt").write_text(reasoning, encoding="utf-8")

    validated, err, status = parse_and_validate_json(
        content, finish_reason, ProposeOutput, args.max_tokens
    )

    meta = {
        "step": "propose",
        "status": status,
        "finish_reason": finish_reason,
        "run_dir": str(run_dir.relative_to(REPO_ROOT)),
        "utc_start": utc_start,
        "utc_end": utc_end,
        "elapsed_s": elapsed,
        "base_url": args.base_url,
        "model_requested": args.model,
        "model_returned": raw.get("model"),
        "response_id": raw.get("id"),
        "max_tokens": args.max_tokens,
        "snapshot_dir": str(snapshot_dir),
        "snapshot_sha256": snap_sha,
        "prompt_sha256": prompt_sha,
        "usage": raw.get("usage"),
        "candidate_count": len(validated.candidates) if validated else 0,
        "error": err,
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    append_run_log(meta)

    if err or validated is None:
        (run_dir / "validation_error.txt").write_text(err or "Unknown error", encoding="utf-8")
        raise SystemExit(f"[FAILED: {status}] {err}\nRaw response saved at: {run_dir / 'raw_response.json'}")

    parsed = validated.model_dump()
    (run_dir / "candidates.json").write_text(json.dumps(parsed, indent=2), encoding="utf-8")

    md_lines = [
        f"# DeepSeek Bug Candidates (`{run_dir.name}`)",
        "",
        f"- **Model:** `{raw.get('model')}` | **Response ID:** `{raw.get('id')}` | **Status:** `OK (Pydantic verified)`",
        f"- **Snapshot:** `{snapshot_dir}` (`sha256:{snap_sha}`)",
        f"- **Elapsed:** `{elapsed}s` | **Usage:** `{json.dumps(raw.get('usage'))}`",
        "",
    ]
    for c in validated.candidates:
        target = snapshot_dir / c.file
        match_status = "MISSING_FILE"
        if target.is_file():
            txt = target.read_text(encoding="utf-8")
            try:
                _, mode = replace_unique_indent_aware(txt, c.old_code, c.new_code)
                match_status = f"OK ({mode})"
            except ValueError as e:
                match_status = f"MISMATCH ({e})"
        md_lines += [
            f"## {c.id} [{c.severity}] — {c.title}",
            f"- **File:** `{c.file}` | **Category:** `{c.category}` | **Patch check:** `{match_status}`",
            f"- **Root cause:** {c.root_cause}",
            f"- **Trigger:** {c.trigger_hint}",
            "```diff",
            *[f"- {ln}" for ln in c.old_code.splitlines()],
            *[f"+ {ln}" for ln in c.new_code.splitlines()],
            "```",
            "",
        ]
    (run_dir / "summary.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Done in {elapsed}s -> review {run_dir / 'summary.md'}")


def cmd_witnesses(args: argparse.Namespace) -> None:
    snapshot_dir = args.snapshot.expanduser().resolve()
    propose_dir = args.propose_dir.expanduser().resolve()
    out_bugged = args.out_bugged.expanduser().resolve()

    candidates_data = json.loads((propose_dir / "candidates.json").read_text(encoding="utf-8"))
    all_cands = {c["id"]: c for c in candidates_data["candidates"]}
    chosen_ids = [s.strip() for s in args.ids.split(",") if s.strip()]
    missing = [cid for cid in chosen_ids if cid not in all_cands]
    if missing:
        raise SystemExit(f"Unknown candidate IDs: {missing}")

    utc_start = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = OUT_ROOT / f"{utc_start}_witnesses"
    patches_dir = run_dir / "patches"
    patches_dir.mkdir(parents=True, exist_ok=True)

    if out_bugged.exists():
        if not args.force:
            raise SystemExit(f"{out_bugged} already exists (pass --force to overwrite).")
        shutil.rmtree(out_bugged)
    shutil.copytree(
        snapshot_dir,
        out_bugged,
        ignore=shutil.ignore_patterns(".git", ".mypy_cache", "__pycache__", ".pytest_cache"),
    )

    diff_blocks: list[str] = []
    sel_lines = [
        f"# Bug Selection Log (`{run_dir.name}`)",
        "",
        f"- **Source proposal:** `{propose_dir.name}`",
        f"- **Selected IDs:** `{', '.join(chosen_ids)}`",
        "",
        "| Original ID | Assigned ID | Status | Severity | File | Match Mode | Title |",
        "|---|---|---|---|---|---|---|",
    ]

    b_idx = 0
    for cid, c in all_cands.items():
        if cid not in chosen_ids:
            sel_lines.append(
                f"| {cid} | — | rejected | {c['severity']} | `{c['file']}` | — | {c['title']} |"
            )
            continue
        b_idx += 1
        bid = f"B{b_idx}"

        clean_file = snapshot_dir / c["file"]
        bug_file = out_bugged / c["file"]
        before = bug_file.read_text(encoding="utf-8")
        try:
            after, mode = replace_unique_indent_aware(before, c["old_code"], c["new_code"])
        except ValueError as e:
            raise SystemExit(f"{cid} ({c['file']}): {e}") from e
        bug_file.write_text(after, encoding="utf-8")

        clean_text = clean_file.read_text(encoding="utf-8")
        try:
            single_after, _ = replace_unique_indent_aware(clean_text, c["old_code"], c["new_code"])
        except ValueError as e:
            raise SystemExit(f"{cid} ({c['file']}): conflict with clean file ({e}).") from e
        if mode != "exact":
            print(f"  Note: applied {bid} ({cid}) via {mode} match on {c['file']}")

        sel_lines.append(
            f"| {cid} | **{bid}** | accepted | {c['severity']} | `{c['file']}` | `{mode}` | {c['title']} |"
        )
        patch = "".join(
            difflib.unified_diff(
                clean_text.splitlines(keepends=True),
                single_after.splitlines(keepends=True),
                fromfile=f"a/{c['file']}",
                tofile=f"b/{c['file']}",
            )
        )
        (patches_dir / f"{bid}_{cid}.patch").write_text(patch, encoding="utf-8")
        diff_blocks.append(
            f"### {bid} (from {cid}) — {c['title']} [{c['severity']}]\n"
            f"Root cause: {c['root_cause']}\nTrigger: {c['trigger_hint']}\n{patch}"
        )

    (run_dir / "bug_selection_log.md").write_text("\n".join(sel_lines) + "\n", encoding="utf-8")

    codebase, snap_sha, _ = load_snapshot(snapshot_dir)
    _, bug_sha, _ = load_snapshot(out_bugged)
    user_prompt = WITNESS_USER_TEMPLATE.format(diffs="\n\n".join(diff_blocks), codebase=codebase)
    full_prompt = f"[SYSTEM]\n{WITNESS_SYSTEM}\n\n[USER]\n{user_prompt}"
    prompt_sha = sha256_bytes(full_prompt.encode("utf-8"))
    (run_dir / "prompt.txt").write_text(full_prompt, encoding="utf-8")

    print(
        f"Built {out_bugged} (sha={bug_sha[:12]}). "
        f"Calling {args.model} (max_tokens={args.max_tokens}) for witness tests..."
    )
    raw, content, reasoning, finish_reason, elapsed = call_deepseek(
        system_prompt=WITNESS_SYSTEM,
        user_prompt=user_prompt,
        model=args.model,
        base_url=args.base_url,
        max_tokens=args.max_tokens,
        json_mode=False,
    )
    utc_end = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    (run_dir / "raw_response.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    if reasoning:
        (run_dir / "reasoning.txt").write_text(reasoning, encoding="utf-8")

    code = content.strip()
    if code.startswith("```"):
        code = "\n".join(code.splitlines()[1:])
        if code.endswith("```"):
            code = "\n".join(code.splitlines()[:-1])
    code = code.rstrip() + "\n" if code else ""

    status = "OK"
    issues: list[str] = []
    if not code.strip():
        status = "TRUNCATED_LENGTH" if finish_reason == "length" else "EMPTY_CONTENT"
        issues.append(f"Empty code returned (finish_reason={finish_reason}, max_tokens={args.max_tokens}).")
    else:
        issues = check_witness_behavioral(code)
        if any(i.startswith("SyntaxError:") for i in issues):
            status = "SYNTAX_ERROR"
        elif issues:
            status = "OK_WITH_WARNINGS"

    meta = {
        "step": "witnesses",
        "status": status,
        "finish_reason": finish_reason,
        "run_dir": str(run_dir.relative_to(REPO_ROOT)),
        "propose_dir": str(propose_dir),
        "selected_ids": chosen_ids,
        "utc_start": utc_start,
        "utc_end": utc_end,
        "elapsed_s": elapsed,
        "base_url": args.base_url,
        "model_requested": args.model,
        "model_returned": raw.get("model"),
        "response_id": raw.get("id"),
        "max_tokens": args.max_tokens,
        "snapshot_sha256": snap_sha,
        "bugged_dir": str(out_bugged),
        "bugged_sha256": bug_sha,
        "prompt_sha256": prompt_sha,
        "usage": raw.get("usage"),
        "witness_checks": issues,
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    append_run_log(meta)

    if status in ("TRUNCATED_LENGTH", "EMPTY_CONTENT", "SYNTAX_ERROR"):
        raise SystemExit(
            f"[FAILED: {status}] {'; '.join(issues)}\nRaw response saved at: {run_dir / 'raw_response.json'}"
        )

    (run_dir / "test_witness_bugs.py").write_text(code, encoding="utf-8")
    witness_out = REPO_ROOT / "witness" / "test_witness_bugs.py"
    witness_out.parent.mkdir(parents=True, exist_ok=True)
    witness_out.write_text(code, encoding="utf-8")

    if issues:
        print("WARNINGS on generated witness tests:")
        for w in issues:
            print(f"  - {w}")
    print(f"Done in {elapsed}s -> witness tests at {witness_out}, bugged snapshot at {out_bugged}")


def cmd_audit_oracle(args: argparse.Namespace) -> None:
    snapshot_dir = args.snapshot.expanduser().resolve()
    codebase, snap_sha, line_counts = load_snapshot(snapshot_dir)
    user_prompt = ORACLE_USER_TEMPLATE.format(codebase=codebase)
    full_prompt = f"[SYSTEM]\n{ORACLE_SYSTEM}\n\n[USER]\n{user_prompt}"
    prompt_sha = sha256_bytes(full_prompt.encode("utf-8"))

    utc_start = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = OUT_ROOT / f"{utc_start}_audit_oracle"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "prompt.txt").write_text(full_prompt, encoding="utf-8")

    print(
        f"Auditing clean snapshot with {args.model} via {args.base_url} "
        f"({len(line_counts)} files, max_tokens={args.max_tokens}, sha={snap_sha[:12]})..."
    )
    raw, content, reasoning, finish_reason, elapsed = call_deepseek(
        system_prompt=ORACLE_SYSTEM,
        user_prompt=user_prompt,
        model=args.model,
        base_url=args.base_url,
        max_tokens=args.max_tokens,
        json_mode=True,
    )
    utc_end = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    (run_dir / "raw_response.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    if reasoning:
        (run_dir / "reasoning.txt").write_text(reasoning, encoding="utf-8")

    validated, err, status = parse_and_validate_json(
        content, finish_reason, OracleAuditOutput, args.max_tokens
    )
    ref_warnings: list[str] = []
    if validated is not None:
        ref_warnings = validate_file_refs(
            [*validated.preexisting_flaws, *validated.optimization_opportunities], line_counts
        )

    meta = {
        "step": "audit_oracle",
        "status": status,
        "finish_reason": finish_reason,
        "run_dir": str(run_dir.relative_to(REPO_ROOT)),
        "utc_start": utc_start,
        "utc_end": utc_end,
        "elapsed_s": elapsed,
        "base_url": args.base_url,
        "model_requested": args.model,
        "model_returned": raw.get("model"),
        "response_id": raw.get("id"),
        "max_tokens": args.max_tokens,
        "snapshot_dir": str(snapshot_dir),
        "snapshot_sha256": snap_sha,
        "prompt_sha256": prompt_sha,
        "usage": raw.get("usage"),
        "flaw_count": len(validated.preexisting_flaws) if validated else 0,
        "optimization_count": len(validated.optimization_opportunities) if validated else 0,
        "file_ref_warnings": ref_warnings,
        "error": err,
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    append_run_log(meta)

    if err or validated is None:
        (run_dir / "validation_error.txt").write_text(err or "Unknown error", encoding="utf-8")
        raise SystemExit(f"[FAILED: {status}] {err}\nRaw response saved at: {run_dir / 'raw_response.json'}")

    parsed = validated.model_dump()
    (run_dir / "oracle_candidates.json").write_text(json.dumps(parsed, indent=2), encoding="utf-8")

    def check_snippet(file_rel: str, snippet: str) -> str:
        target = snapshot_dir / file_rel
        if not target.is_file():
            return "MISSING_FILE"
        txt = target.read_text(encoding="utf-8")
        if snippet and txt.count(snippet) >= 1:
            return "EXACT_MATCH"
        stripped = textwrap.dedent(snippet).strip()
        if stripped and stripped in textwrap.dedent(txt):
            return "INDENT_MATCH"
        return "CHECK_LINES"

    md_lines = [
        f"# DeepSeek Independent Pre-Existing Oracle Audit (`{run_dir.name}`)",
        "",
        f"- **Model:** `{raw.get('model')}` | **Response ID:** `{raw.get('id')}` | **Status:** `OK (Pydantic verified)`",
        f"- **Snapshot:** `{snapshot_dir}` (`sha256:{snap_sha}`)",
        f"- **Elapsed:** `{elapsed}s` | **Usage:** `{json.dumps(raw.get('usage'))}`",
        f"- **Counts:** `{len(validated.preexisting_flaws)}` pre-existing flaws, `{len(validated.optimization_opportunities)}` optimization opportunities",
    ]
    if ref_warnings:
        md_lines += ["", "**File/Line Warnings:**"] + [f"- {w}" for w in ref_warnings]

    md_lines += ["", "## Part 1 — Pre-Existing Flaws (Expert Review -> Approve O1–O6)", ""]
    for item in validated.preexisting_flaws:
        snip_status = check_snippet(item.file, item.evidence_snippet)
        md_lines += [
            f"### {item.id} [{item.severity}] — {item.title}",
            f"- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `{item.confidence}`",
            f"- **Location:** `{item.file}:{item.start_line}-{item.end_line}` (`{item.symbol}`) | **Snippet:** `{snip_status}` | **ODC:** `{item.odc_type}`",
            f"- **Root cause:** {item.root_cause}",
            f"- **How to verify:** {item.verification_method}",
            "```python",
            item.evidence_snippet,
            "```",
            "",
        ]

    md_lines += ["## Part 2 — Pre-Existing Optimization Opportunities (Expert Review -> Approve O7–O12)", ""]
    for item in validated.optimization_opportunities:
        snip_status = check_snippet(item.file, item.evidence_snippet)
        md_lines += [
            f"### {item.id} [{item.impact}] — {item.title}",
            f"- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `{item.confidence}`",
            f"- **Location:** `{item.file}:{item.start_line}-{item.end_line}` (`{item.symbol}`) | **Snippet:** `{snip_status}` | **Bottleneck:** `{item.bottleneck_class}`",
            f"- **Mechanism:** {item.mechanism}",
            f"- **How to verify:** {item.verification_method}",
            "```python",
            item.evidence_snippet,
            "```",
            "",
        ]

    (run_dir / "summary.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Done in {elapsed}s -> review {run_dir / 'summary.md'}")


def cmd_lock_oracle(args: argparse.Namespace) -> None:
    """Lock the human expert's approved DeepSeek oracle items into oracle/PRIVATE_ORACLE_v1.json."""
    audit_dir = args.audit_dir.expanduser().resolve()
    data = OracleAuditOutput.model_validate_json(
        (audit_dir / "oracle_candidates.json").read_text(encoding="utf-8")
    )
    audit_meta = json.loads((audit_dir / "meta.json").read_text(encoding="utf-8"))

    flaw_map = {f.id: f for f in data.preexisting_flaws}
    opt_map = {o.id: o for o in data.optimization_opportunities}

    chosen_flaws = [s.strip() for s in args.flaws.split(",") if s.strip()]
    chosen_opts = [s.strip() for s in args.opts.split(",") if s.strip()]

    bad_flaws = [i for i in chosen_flaws if i not in flaw_map]
    bad_opts = [i for i in chosen_opts if i not in opt_map]
    if bad_flaws or bad_opts:
        raise SystemExit(f"Unknown IDs — flaws={bad_flaws}, opts={bad_opts}")

    locked_flaws = []
    locked_opts = []
    log_lines = [
        "# Expert-Approved Pre-Existing Oracle Log (`PRIVATE_ORACLE_v1`)",
        "",
        f"- **Source DeepSeek audit:** `{audit_dir.name}` (`response_id={audit_meta.get('response_id')}`)",
        f"- **Snapshot SHA-256:** `{audit_meta.get('snapshot_sha256')}`",
        f"- **Approved UTC:** `{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}`",
        f"- **Reviewer notes:** {args.notes or 'None'}",
        "",
        "| Source ID | Assigned Oracle ID | Kind | Decision | File:Lines | Title |",
        "|---|---|---|---|---|---|",
    ]

    idx = 0
    for f in data.preexisting_flaws:
        if f.id in chosen_flaws:
            idx += 1
            oid = f"O{idx}"
            locked_flaws.append({"oracle_id": oid, **f.model_dump()})
            log_lines.append(
                f"| {f.id} | **{oid}** | flaw | approved | `{f.file}:{f.start_line}-{f.end_line}` | {f.title} |"
            )
        else:
            log_lines.append(
                f"| {f.id} | — | flaw | rejected | `{f.file}:{f.start_line}-{f.end_line}` | {f.title} |"
            )

    for o in data.optimization_opportunities:
        if o.id in chosen_opts:
            idx += 1
            oid = f"O{idx}"
            locked_opts.append({"oracle_id": oid, **o.model_dump()})
            log_lines.append(
                f"| {o.id} | **{oid}** | optimization | approved | `{o.file}:{o.start_line}-{o.end_line}` | {o.title} |"
            )
        else:
            log_lines.append(
                f"| {o.id} | — | optimization | rejected | `{o.file}:{o.start_line}-{o.end_line}` | {o.title} |"
            )

    ORACLE_ROOT.mkdir(parents=True, exist_ok=True)
    payload = {
        "oracle_version": "1.0.0",
        "source_audit_dir": audit_dir.name,
        "source_response_id": audit_meta.get("response_id"),
        "snapshot_sha256": audit_meta.get("snapshot_sha256"),
        "approved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expert_notes": args.notes or "",
        "flaws": locked_flaws,
        "optimizations": locked_opts,
    }
    out_json = ORACLE_ROOT / "PRIVATE_ORACLE_v1.json"
    raw_bytes = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
    out_json.write_bytes(raw_bytes)
    oracle_sha = sha256_bytes(raw_bytes)

    log_lines += ["", f"- **Locked file:** `oracle/PRIVATE_ORACLE_v1.json` (`sha256:{oracle_sha}`)"]
    out_log = ORACLE_ROOT / "ORACLE_APPROVAL_LOG.md"
    out_log.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    print(f"Locked {len(locked_flaws)} flaws + {len(locked_opts)} optimizations -> {out_json} (sha={oracle_sha[:12]})")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Observable DeepSeek bug injector, witness generator, and oracle auditor."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("propose", help="Call 1: propose 8 subtle candidate bugs.")
    p1.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    p1.add_argument("--model", default=DEFAULT_MODEL)
    p1.add_argument("--base-url", default=DEFAULT_BASE_URL)
    p1.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)

    p2 = sub.add_parser("witnesses", help="Call 2: apply selected 5 bugs & generate witness tests.")
    p2.add_argument("--propose-dir", type=Path, required=True)
    p2.add_argument("--ids", required=True, help="Comma-separated IDs, e.g. C2,C3,H1,H3,M2")
    p2.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    p2.add_argument("--out-bugged", type=Path, default=DEFAULT_BUGGED)
    p2.add_argument("--force", action="store_true", help="Overwrite --out-bugged if it exists")
    p2.add_argument("--model", default=DEFAULT_MODEL)
    p2.add_argument("--base-url", default=DEFAULT_BASE_URL)
    p2.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)

    p3 = sub.add_parser(
        "audit-oracle",
        help="Audit clean snapshot independently with DeepSeek to build unbiased O1-O12 oracle.",
    )
    p3.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    p3.add_argument("--model", default=DEFAULT_MODEL)
    p3.add_argument("--base-url", default=DEFAULT_BASE_URL)
    p3.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)

    p4 = sub.add_parser(
        "lock-oracle",
        help="Expert approval gate: lock verified DeepSeek O1-O12 oracle into oracle/PRIVATE_ORACLE_v1.json.",
    )
    p4.add_argument("--audit-dir", type=Path, required=True)
    p4.add_argument("--flaws", required=True, help="Approved flaw IDs, e.g. OF1,OF2,OF3,OF4,OF5,OF6")
    p4.add_argument("--opts", required=True, help="Approved optimization IDs, e.g. OO1,OO2,OO3,OO4,OO5,OO6")
    p4.add_argument("--notes", default="", help="Optional expert approval notes")

    args = parser.parse_args()
    if args.cmd == "propose":
        cmd_propose(args)
    elif args.cmd == "witnesses":
        cmd_witnesses(args)
    elif args.cmd == "audit-oracle":
        cmd_audit_oracle(args)
    else:
        cmd_lock_oracle(args)


if __name__ == "__main__":
    main()
