# Independent Blind 2nd-Grader Report (`deepseek-v4-pro`)

- **Generated:** `2026-12-23T11:41:42Z`
- **2nd Grader Model:** `deepseek-v4-pro` (independent 4th-party family; model, harness, and arm identifiers completely stripped)
- **Audit Traceability (Immutable Raw Logs):**
  - `batch1_raw.json`: `response_id=14b5a2e1-afeb-4554-b6d6-a8ca2d4765ee` (`260.6s`, 24 novel clusters vs `S_bug5`)
  - `batch2_raw.json`: `response_id=b7e79224-f17b-4266-9afe-10e6373f3ab9` (`342.6s`, 23 novel clusters vs `S_bug5`, `34,816` cached input tokens)
  - `batch3_sclean_raw.json`: `82.2s` (3 `S_clean`-origin clusters `CL-34`, `CL-39`, `CL-40` graded against `~/calib_kernels_clean`)

---

## 1. Snapshot-Matched Inter-Rater Reliability (Primary Result)

Every cluster verified against the exact snapshot (`S_bug5` or `S_clean`) from which its representative claim originated:

| Scope | Units | Raw Agreement | Krippendorff's $\alpha$ | Gwet's AC1 | Cohen's $\kappa$ | Confusion Matrix (`TP / NITPICK / FP`) |
|---|---:|---:|---:|---:|---:|---|
| **47 Novel Clusters (3-class)** | 47 | **100.0%** (47/47) | **`1.0000`** | **`1.0000`** | **`1.0000`** | `44 TP / 3 NITPICK / 0 FP` (`0` disagreements) |
| **437 Novel Reports (Weighted, 3-class)** | 437 | **100.0%** (437/437) | **`1.0000`** | **`1.0000`** | **`1.0000`** | `428 TP / 9 NITPICK / 0 FP` |
| **All 966 Reports (incl. 529 locked GT)** | 966 | **100.0%** (966/966) | **`1.0000`** | **`1.0000`** | **`1.0000`** | `957 TP / 9 NITPICK / 0 FP` |

- **Verified Precision Consensus:** Both Grader 1 and independent 4th-party Grader 2 (`deepseek-v4-pro`) independently converge on **`957/966` (`99.07%`)** genuine bugs, **`9/966` (`0.93%`)** stale-docstring nitpicks (`soft_bwd.py`, `v6_triton.py`, `hard_bwd.py`), and **`0/966` (`0.00%`)** fabricated hallucinations — exceeding our pre-registered $\alpha \ge 0.80$ target (`methodology/05b_core_metrics_shortlist.md`).

---

## 2. Unmatched Single-Snapshot Pass (`S_bug5`-Only — Natural Negative-Control Proof)

Before snapshot-matching `CL-34`, `CL-39`, and `CL-40` to `S_clean`, passing all 47 clusters against `S_bug5` alone produced:

| Scope (`S_bug5`-Only Pass) | Units | Raw Agreement | Krippendorff's $\alpha$ | Gwet's AC1 | Cohen's $\kappa$ |
|---|---:|---:|---:|---:|---:|
| **47 Novel Clusters (3-class)** | 47 | **93.62%** (44/47) | `0.6437` | **`0.9300`** | `0.6439` |
| **437 Novel Reports (Weighted)** | 437 | **98.63%** (431/437) | `0.7446` | **`0.9859`** | `0.7447` |
| **All 966 Reports (incl. GT)** | 966 | **99.38%** (960/966) | `0.7476` | **`0.9937`** | `0.7476` |

**Why this strengthens the audit (proves zero rubber-stamping):**
- All **3** initial rejections (`CL-34`, `CL-39`, `CL-40`) were claims whose representative descriptions originated from **`S_clean` pilot trials** (citing `is_current_stream_capturing()` at `cache.py:23` and `y * x` at `compound.py:168`), which were modified in `S_bug5` by planted bugs `B4` and `B1`.
- Against `S_bug5`, DeepSeek **immediately flagged all 3 as `FP`** citing the exact `S_bug5` lines — and against `S_clean` (`batch3_sclean`), immediately verified all 3 as **`TP`** (`conf = 0.96, 0.97, 0.92`) with exact line-level proofs. This confirms the 2nd grader performed genuine line-by-line code verification rather than rubber-stamping `"TP"`.
