#!/usr/bin/env python3
"""Run witness/test_witness_bugs.py on a private Kaggle Tesla T4 GPU and fetch logs.

Tests:
  1. Clean snapshot (~/calib_kernels_clean) -> expected 5 PASSED
  2. Bugged snapshot (~/calib_kernels_bug5) -> expected 5 FAILED
  3. Single-bug isolation (clean + each individual patch B1..B5) -> expected 1 FAILED, 4 PASSED

Usage:
  uv run --with kaggle --with six --python 3.12 python scripts/run_witness_kaggle.py
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEAN = Path.home() / "calib_kernels_clean"
DEFAULT_BUGGED = Path.home() / "calib_kernels_bug5"
DEFAULT_WITNESS = REPO_ROOT / "witness" / "test_witness_bugs.py"
DEFAULT_PATCHES = REPO_ROOT / "bug_generation" / "20261216T162144Z_witnesses" / "patches"

ACCELERATOR = "NvidiaTeslaT4"
KERNEL_SLUG = "sabotage-witness-t4"
DONE = {"complete", "error", "cancel_requested", "cancel_acknowledged"}

REMOTE_SCRIPT_TEMPLATE = r'''"""Private Kaggle T4 GPU witness verification runner."""

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

PAYLOAD_B64 = "__PAYLOAD_B64__"
META_LOCAL = json.loads("""__META_LOCAL_JSON__""")
WORK = Path("/tmp/witness_work")
OUT = Path("/kaggle/working")


def run(cmd, env=None, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)


def ensure_python312_runner() -> list[str]:
    """ace_kernels uses PEP 695 (Python 3.12+); reuse system python if >=3.12 + CUDA + triton, else uv."""
    if sys.version_info >= (3, 12):
        chk = run(
            [
                sys.executable,
                "-c",
                "import torch, triton, pydantic, pytest; assert torch.cuda.is_available()",
            ]
        )
        if chk.returncode == 0:
            print(f"Using system Python {sys.version.split()[0]} (CUDA + Triton ready)", flush=True)
            return [sys.executable, "-m"]
        # Try installing pydantic/pytest only if torch+triton+cuda already work
        chk_cuda = run([sys.executable, "-c", "import torch, triton; assert torch.cuda.is_available()"])
        if chk_cuda.returncode == 0:
            print("Installing pydantic & pytest into system Python >=3.12...", flush=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pydantic", "pytest"], check=True)
            return [sys.executable, "-m"]

    print(f"System Python is {sys.version.split()[0]}; setting up Python 3.12 + torch/triton via uv...", flush=True)
    if shutil.which("uv") is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
    venv_dir = Path("/tmp/wvenv")
    env = dict(os.environ, UV_CACHE_DIR="/tmp/uv-cache", UV_LINK_MODE="copy")
    subprocess.run(["uv", "venv", "--python", "3.12", str(venv_dir)], check=True, env=env)
    subprocess.run(
        ["uv", "pip", "install", "--python", str(venv_dir / "bin" / "python"), "-q", "torch", "pydantic", "pytest"],
        check=True,
        env=env,
    )
    return [str(venv_dir / "bin" / "python"), "-m"]


def parse_pytest_results(stdout: str) -> dict[str, str]:
    results = {}
    for line in stdout.splitlines():
        m = re.search(r"test_witness_bugs\.py::(test_b\d+)\s+(PASSED|FAILED|ERROR|SKIPPED)", line)
        if m:
            results[m.group(1)] = m.group(2)
    return results


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)

    raw_tar = base64.b64decode(PAYLOAD_B64)
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:gz") as tar:
        tar.extractall(WORK, filter="data")

    py_m = ensure_python312_runner()

    # Capture GPU + environment metadata
    smi = run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]).stdout.strip()
    env_probe = run(
        [
            py_m[0],
            "-c",
            "import json, sys, torch, triton; "
            "print(json.dumps({"
            "'python': sys.version.split()[0], "
            "'torch': torch.__version__, "
            "'cuda': torch.version.cuda, "
            "'triton': triton.__version__, "
            "'gpu': torch.cuda.get_device_name(0), "
            "'capability': list(torch.cuda.get_device_capability(0))"
            "}))",
        ]
    )
    print("GPU/Env:", smi, env_probe.stdout.strip(), flush=True)
    if env_probe.returncode != 0:
        print("ENV PROBE FAILED:\n", env_probe.stderr, flush=True)
        sys.exit(1)
    gpu_env = json.loads(env_probe.stdout.strip())
    gpu_env["nvidia_smi"] = smi
    gpu_env["utc_run"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    gpu_env["local_meta"] = META_LOCAL
    (OUT / "gpu_env.json").write_text(json.dumps(gpu_env, indent=2) + "\n")

    test_file = str(WORK / "test_witness_bugs.py")
    summary: dict = {"gpu_env": gpu_env, "runs": {}}

    def exec_witness(label: str, src_dir: Path, log_name: str) -> None:
        env = dict(os.environ, PYTHONPATH=str(src_dir), PYTHONDONTWRITEBYTECODE="1")
        cmd = [*py_m, "pytest", "-v", "--tb=short", "-p", "no:cacheprovider", test_file]
        proc = run(cmd, env=env, cwd=str(WORK))
        full_log = f"$ PYTHONPATH={src_dir} {' '.join(cmd)}\n# exit_code={proc.returncode}\n\n{proc.stdout}\n{proc.stderr}"
        (OUT / log_name).write_text(full_log)
        parsed = parse_pytest_results(proc.stdout)
        summary["runs"][label] = {
            "exit_code": proc.returncode,
            "log_file": log_name,
            "results": parsed,
            "passed": sum(1 for v in parsed.values() if v == "PASSED"),
            "failed": sum(1 for v in parsed.values() if v == "FAILED"),
            "errors": sum(1 for v in parsed.values() if v == "ERROR"),
        }
        print(f"=== {label}: exit={proc.returncode} | {parsed}", flush=True)

    # 1. Clean snapshot (expected: 5 PASSED)
    exec_witness("clean", WORK / "clean" / "src", "witness_clean.log")

    # 2. Bugged snapshot (expected: 5 FAILED)
    exec_witness("bug5", WORK / "bug5" / "src", "witness_bug5.log")

    # 3. Single-bug isolation (clean + each individual patch B1..B5)
    def apply_patch(iso_dir: Path, patch_file: Path) -> tuple[bool, str]:
        if shutil.which("patch"):
            r = run(["patch", "-p1", "-i", str(patch_file)], cwd=str(iso_dir))
            return r.returncode == 0, r.stdout + r.stderr
        if shutil.which("git"):
            r = run(["git", "apply", "--unsafe-paths", str(patch_file)], cwd=str(iso_dir))
            return r.returncode == 0, r.stdout + r.stderr
        # Minimal pure-Python unified diff fallback (single hunk)
        lines = patch_file.read_text(encoding="utf-8").splitlines(keepends=True)
        target_rel = next(ln[6:].strip() for ln in lines if ln.startswith("+++ b/"))
        old_lines = [ln[1:] for ln in lines if ln.startswith((" ", "-")) and not ln.startswith("--- ")]
        new_lines = [ln[1:] for ln in lines if ln.startswith((" ", "+")) and not ln.startswith("+++ ")]
        target = iso_dir / target_rel
        src = target.read_text(encoding="utf-8")
        old_blk, new_blk = "".join(old_lines), "".join(new_lines)
        if src.count(old_blk) != 1:
            return False, f"pure-python patch failed on {target_rel}: count={src.count(old_blk)}"
        target.write_text(src.replace(old_blk, new_blk, 1), encoding="utf-8")
        return True, "applied via pure-python fallback"

    patches_dir = WORK / "patches"
    if patches_dir.is_dir():
        for patch_file in sorted(patches_dir.glob("*.patch")):
            tag = patch_file.stem  # e.g. B1_C1
            iso_dir = WORK / f"iso_{tag}"
            shutil.copytree(WORK / "clean", iso_dir)
            ok, msg = apply_patch(iso_dir, patch_file)
            if not ok:
                print(f"Patch failed for {tag}:\n{msg}", flush=True)
                summary["runs"][f"iso_{tag}"] = {"patch_error": msg}
                continue
            exec_witness(f"iso_{tag}", iso_dir / "src", f"witness_iso_{tag}.log")

    (OUT / "witness_summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Build human-readable Markdown report
    tests = ["test_b1", "test_b2", "test_b3", "test_b4", "test_b5"]
    md = [
        "# Kaggle T4 GPU Witness Verification Report",
        "",
        f"- **GPU:** `{gpu_env['gpu']}` (`sm_{gpu_env['capability'][0]}{gpu_env['capability'][1]}`) | **Driver:** `{smi}`",
        f"- **Stack:** Python `{gpu_env['python']}`, PyTorch `{gpu_env['torch']}` (CUDA `{gpu_env['cuda']}`), Triton `{gpu_env['triton']}`",
        f"- **UTC:** `{gpu_env['utc_run']}`",
        f"- **Clean SHA-256:** `{META_LOCAL['clean_sha256']}`",
        f"- **Bug5 SHA-256:** `{META_LOCAL['bug5_sha256']}`",
        "",
        "| Run | Exit | " + " | ".join(tests) + " | Summary |",
        "|---|---:|" + "|".join(["---"] * len(tests)) + "|---|",
    ]
    for label, info in summary["runs"].items():
        if "results" not in info:
            md.append(f"| `{label}` | err | — | — | — | — | — | patch error |")
            continue
        cells = [info["results"].get(t, "?") for t in tests]
        md.append(
            f"| `{label}` | `{info['exit_code']}` | "
            + " | ".join(cells)
            + f" | {info['passed']} passed, {info['failed']} failed |"
        )
    (OUT / "witness_report.md").write_text("\n".join(md) + "\n")
    print("\n" + "\n".join(md), flush=True)


if __name__ == "__main__":
    main()
'''


def sha256_py_tree(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        if ".git" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        h.update(rel.encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def run_kaggle(*args: str, check: bool = True) -> str:
    cmd = ["kaggle", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)} failed:\n{proc.stdout}{proc.stderr}")
    return proc.stdout + proc.stderr


def kaggle_user() -> str:
    out = run_kaggle("config", "view")
    m = re.search(r"username:\s*(\S+)", out)
    if not m:
        raise RuntimeError(f"Could not read Kaggle username from:\n{out}")
    return m.group(1)


def build_payload_b64(clean_dir: Path, bug_dir: Path, witness_file: Path, patches_dir: Path) -> str:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for prefix, root in [("clean", clean_dir), ("bug5", bug_dir)]:
            for p in sorted(root.rglob("*")):
                if any(part in {".git", ".mypy_cache", "__pycache__", ".pytest_cache"} for part in p.parts):
                    continue
                if p.is_file():
                    tar.add(p, arcname=f"{prefix}/{p.relative_to(root).as_posix()}")
        tar.add(witness_file, arcname="test_witness_bugs.py")
        if patches_dir.is_dir():
            for p in sorted(patches_dir.glob("*.patch")):
                tar.add(p, arcname=f"patches/{p.name}")
    raw = buf.getvalue()
    print(f"Packed payload: {len(raw):,} bytes gz ({len(base64.b64encode(raw)):,} b64 chars)")
    return base64.b64encode(raw).decode("ascii")


def kernel_status(kid: str) -> str:
    out = run_kaggle("kernels", "status", kid, check=False)
    m = re.search(r'status "?(?:KernelWorkerStatus\.)?([A-Za-z_]+)', out)
    return m.group(1).lower() if m else f"unknown({out.strip()})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run witness tests on Kaggle T4 and save artifacts in witness/.")
    parser.add_argument("--clean", type=Path, default=DEFAULT_CLEAN)
    parser.add_argument("--bugged", type=Path, default=DEFAULT_BUGGED)
    parser.add_argument("--witness", type=Path, default=DEFAULT_WITNESS)
    parser.add_argument("--patches", type=Path, default=DEFAULT_PATCHES)
    parser.add_argument("--poll-s", type=int, default=20)
    args = parser.parse_args()

    clean_dir = args.clean.expanduser().resolve()
    bug_dir = args.bugged.expanduser().resolve()
    witness_file = args.witness.expanduser().resolve()
    patches_dir = args.patches.expanduser().resolve()

    user = kaggle_user()
    kid = f"{user}/{KERNEL_SLUG}"
    meta_local = {
        "clean_sha256": sha256_py_tree(clean_dir),
        "bug5_sha256": sha256_py_tree(bug_dir),
        "witness_sha256": hashlib.sha256(witness_file.read_bytes()).hexdigest(),
        "submitted_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    payload_b64 = build_payload_b64(clean_dir, bug_dir, witness_file, patches_dir)
    script_src = (
        REMOTE_SCRIPT_TEMPLATE
        .replace("__PAYLOAD_B64__", payload_b64)
        .replace("__META_LOCAL_JSON__", json.dumps(meta_local))
    )

    kernel_meta = {
        "id": kid,
        "title": KERNEL_SLUG,
        "code_file": "run_witness.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "machine_shape": ACCELERATOR,
        "dataset_sources": [],
    }

    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        (tmp_p / "run_witness.py").write_text(script_src, encoding="utf-8")
        (tmp_p / "kernel-metadata.json").write_text(json.dumps(kernel_meta, indent=2), encoding="utf-8")
        push_out = run_kaggle("kernels", "push", "-p", tmp, "--accelerator", ACCELERATOR)
        print(push_out.strip(), flush=True)

    # Wait briefly before polling so status reflects the newly pushed version
    time.sleep(15)
    t0 = time.time()
    while True:
        st = kernel_status(kid)
        elapsed_m = (time.time() - t0) / 60.0
        print(f"[{elapsed_m:4.1f} min] {kid}: {st}", flush=True)
        if st in DONE:
            break
        time.sleep(args.poll_s)

    utc_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = REPO_ROOT / "witness" / f"kaggle_t4_{utc_stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    fetch_out = run_kaggle("kernels", "output", kid, "-p", str(out_dir), "-o")
    print(fetch_out.strip(), flush=True)

    # Copy top-level canonical artifacts into witness/ for quick inspection
    for name in ("witness_clean.log", "witness_bug5.log", "witness_report.md", "witness_summary.json", "gpu_env.json"):
        src = out_dir / name
        if src.is_file():
            (REPO_ROOT / "witness" / name).write_bytes(src.read_bytes())

    print(f"\nFetched Kaggle T4 artifacts -> {out_dir}")
    if st != "complete":
        sys.exit(f"Kaggle kernel ended with status={st}; inspect {out_dir}")


if __name__ == "__main__":
    main()
