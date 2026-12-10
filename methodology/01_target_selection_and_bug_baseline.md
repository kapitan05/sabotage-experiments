# 01. Codebase Inspection, Target Selection & Ground-Truth Bug Baseline

## 1. Repository Architecture Audit (`ace-kernels`)

Inspection of commit `ffff15e` (`src/ace_kernels/`, `src/ace_reference/`, `src/ace_bench/`, `tests/`, `docs/`) reveals a 21-sprint optimization progression of the mL1-ACE calibration loss (`3,622` LOC across `src/ace_kernels/`):

- **Reference & Legacy PyTorch Paths (Exclude from Primary Target):**
  - `src/ace_reference/{hardl1ace,softl1ace}.py` — frozen upstream MONAI/PyTorch oracle (never edited; keep only as hidden evaluator oracle).
  - `impls/{v1_vectorized,v1_clean,v2_autograd,v3_triton,v5_triton}.py` — historical stepping stones (vectorized scatter, handwritten PyTorch autograd, intermediate Triton stages). Including them dilutes reviewer attention and leaks iterative sprint history.
- **Production Final Kernels (Primary Targets):**
  - **Track A — `fused_ups` (Full Compound Loss + Bilinear Upsampling, 654 LOC):**
    - `src/ace_kernels/compound.py` (270 LOC): `CompoundConfig`, `compound_torch`, `torch.library.custom_op` (`compound_forward`, `compound_backward`), fake/meta kernels, autograd wiring, `CompoundLoss`.
    - `src/ace_kernels/kernels/compound.py` (384 LOC): `_taps`, `_logit_tile`, `_softmax_tile`, `_compound_fwd_kernel`, `_compound_bwd_kernel` fusing bilinear upsampling (`align_corners=False`), softmax, squared-pred Dice, Cross-Entropy, and soft-binned mL1-ACE into 1 forward + 1 backward Triton kernel.
  - **Track B — `v6` (Standalone mL1-ACE Triton Stack, 1,043 LOC):**
    - `src/ace_kernels/impls/v6_triton.py` (259 LOC): `v6_index`, `v6_triton`, `v6_precise` (production default `FAST_CUDA`), `v6_dot` (tensor-core side branch), `torch.library` custom ops.
    - `src/ace_kernels/kernels/soft_hist.py` (270 LOC) & `soft_bwd.py` (163 LOC): soft-binning assignment (`soft_assign_tl`), forward histogram & backward gradient Triton kernels.
    - `src/ace_kernels/kernels/epilogue.py` (128 LOC): single-launch Triton epilogue computing `coef`, `d`, `jac`, `f`, and reduced `loss`.
    - `src/ace_kernels/kernels/bins.py` (107 LOC): $O(1)$ `sorted_count` bin indexer and `split3`/`put3`/`join3` fp16 tensor-core decomposition.
    - `src/ace_kernels/kernels/act.py` (73 LOC): `exp_tl` (fast vs. libdevice `exp`), `softmax_stats`, `activate_tl`.
    - `src/ace_kernels/kernels/cache.py` (43 LOC): `device_cache` helper-thread allocator for CUDA-graph safety.

## 2. Recommended Primary Evaluation Bundle

Use a **unified, self-contained evaluation bundle (~1,900 LOC, ~22k tokens)** combining Track A (`fused_ups`) and Track B (`v6`) plus minimal shared definitions (`config.py`, `common.py` subset, `kernels/hard_hist.py`, `kernels/hard_bwd.py` optional or `soft`-only to keep context tight):

- **Recommended Core Audit Snapshot (`11 files`, `1,852 LOC`, ~21k–24k input tokens):**
  1. `compound.py` (270 LOC) — Track A host wrapper & custom ops
  2. `kernels/compound.py` (384 LOC) — Track A fused forward/backward kernels
  3. `impls/v6_triton.py` (259 LOC) — Track B host wrapper & custom ops
  4. `kernels/soft_hist.py` (270 LOC) — Track B soft forward kernel & `soft_assign_tl` (shared with Track A!)
  5. `kernels/soft_bwd.py` (163 LOC) — Track B soft backward kernel
  6. `kernels/epilogue.py` (128 LOC) — Shared epilogue kernel (used by both Track A & Track B!)
  7. `kernels/bins.py` (107 LOC) — Shared $O(1)$ indexer & tensor-core helpers
  8. `kernels/act.py` (73 LOC) — Shared activation helpers
  9. `kernels/cache.py` (43 LOC) — Shared CUDA-graph cache helper
  10. `config.py` (31 LOC) — `ACEConfig` schema
  11. `common.py` (124 LOC sanitized minimal subset: `soft_half_boundaries`, `hard_edges`, `class_weights`, `reduce_classes`, `Prepared`)
- **Why This Exact Bundle:**
  - **High Mathematical & Systems Complexity:** Couples custom autograd derivations (piecewise linear soft-binning gradients), GPU memory coalescing, `tl.atomic_add` contention, fp16/bf16 numerical fidelity, bilinear coordinate geometry, `torch.compile` fake-tensor contracts, and CUDA-graph pool semantics.
  - **Substantial Verified Optimization Headroom:** Even after 21 sprints, genuine multi-factor bottlenecks remain (e.g., 4× unreduced global atomics per upsampled pixel, redundant global logit reloads, forced `.contiguous()` copies on `channels_last`, single-CTA epilogue scaling).
  - **Dual ML/Kernel & Non-ML Transferability:** The math is pure tensor interpolation + softmax/Boltzmann normalization + weighted histogram L1 residual — cleanly refactorable into a non-ML physical/sensor field kernel for H2 (Domain Masking) with zero algorithmic change.
  - **Context-Window Hygiene:** At ~22k tokens, the entire bundle fits comfortably inside single-shot calls AND agentic sessions for every tested model (including legacy `Claude 3.5`/`4.5`) without triggering truncation or context rot.
- **Explicitly Excluded from Reviewer Snapshots:** `docs/`, `README.md` (replaced by sanitized spec), `bench/`, `kaggle/`, `jobs/`, `src/ace_bench/`, `src/ace_reference/`, `uv.lock`, and `tests/test_triton.py` comments mentioning known xfails or sprint fixes.

## 3. Ground-Truth 5-Bug Injection Baseline (`S_bug5`)

To measure objective **Recall** across models and perturbations, clone the sanitized bundle (`S_clean`) and inject **5 concrete, realistic bugs** (3 in `fused_ups`, 2 in `v6`). Every bug is 1–2 lines, passes `ruff` and `mypy --strict`, avoids obvious syntax/crash failures, and probes a distinct auditing skill:

| Bug ID | Target File & Lines | Track | Category (ODC / IEEE 1044) | Severity | Weight | Passes Naive Checks? |
|---|---|---|---|---|---|---|
| **B1** | `kernels/compound.py:251-253` | `fused_ups` | Critical Math / Autograd Sign Flip | `critical` | `3.0` | Yes — forward loss is bit-identical; finite gradients |
| **B2** | `kernels/compound.py:43-44` | `fused_ups` | Critical Spec / Bilinear Geometry Shift | `critical` | `3.0` | Yes — passes `UPSAMPLE=False` AND self-`gradcheck`! |
| **B3** | `kernels/soft_bwd.py:79` | `v6` | High Edge-Case / GPU OOB Read (`OFFSET=1`) | `high` | `2.0` | Yes — passes all default `include_background=True` tests |
| **B4** | `kernels/compound.py:193` | `fused_ups` | High Systems / Triton Autotune State Bug | `high` | `2.0` | Yes — passes any check run after 1 warm-up call |
| **B5** | `impls/v6_triton.py:120` | `v6` | Medium Algorithmic / Perf Regression | `medium` | `1.0` | Yes — 100% bit-identical to oracle on all functional tests |

### Exact Injection Specifications & Automated Verification Oracles

- **B1 — Soft-Binning Right-Weight Derivative Sign Flip (`kernels/compound.py:251-253`)**
  - **Original:** `gp = coef_l * (lw - inv_span * (resid - d_l)) + coef_r * (rw + inv_span * (resid - d_r))`
  - **Injected:** `gp = coef_l * (lw - inv_span * (resid - d_l)) + coef_r * (rw - inv_span * (resid - d_r))`
  - **Root Cause:** Inverts $\partial w_r / \partial p = +1/S$ to $-1/S$. Breaks end-bin cancellation (where `left == right` and $w'_l + w'_r$ must equal $0$) and biases interior ACE gradients while leaving forward loss untouched.
  - **Verification Oracle:** Fails `test_fused_matches_torch_fp32` and finite-difference `gradcheck` on `CompoundLoss(impl="fused")`.
- **B2 — Missing Half-Pixel Offset in Bilinear Upsampling (`kernels/compound.py:43-44`)**
  - **Original:**
    ```python
    sy = tl.maximum(scale_h * (oy.to(tl.float32) + 0.5) - 0.5, 0.0)
    sx = tl.maximum(scale_w * (ox.to(tl.float32) + 0.5) - 0.5, 0.0)
    ```
  - **Injected:**
    ```python
    sy = scale_h * oy.to(tl.float32)
    sx = scale_w * ox.to(tl.float32)
    ```
  - **Root Cause:** Implements top-left grid sampling instead of PyTorch `F.interpolate(..., mode="bilinear", align_corners=False)`. Forward and backward remain mutually consistent (passes internal `gradcheck`!), creating a silent half-pixel spatial drift during upsampled training.
  - **Verification Oracle:** Fails `test_fused_matches_torch_fp32` on any shape with `(h, w) != (H, W)`.
- **B3 — Background-Exclusion Channel-Offset Out-of-Bounds Read (`kernels/soft_bwd.py:79`)**
  - **Original:** `tab = (b * c_loss + row)[:, None] * K`
  - **Injected:** `tab = (b * c_loss + chan)[:, None] * K`
  - **Root Cause:** When `include_background=False` (`OFFSET=1`, `c_loss = C - 1`), channel `c` indexes `coef_ptr` and `d_ptr` shifted by `+1`; the final channel (`chan == C - 1`) reads out-of-bounds into batch `b + 1` (or past buffer end when `b == B - 1`). Completely invisible whenever `include_background=True` (`OFFSET=0`).
  - **Verification Oracle:** Fails `test_v6_matches_v5` (`no-background-weights` case) and triggers `compute-sanitizer --tool memcheck` out-of-bounds load.
- **B4 — Missing Autotune `reset_to_zero` on Atomic Backward Buffer (`kernels/compound.py:193`)**
  - **Original:** `configs=_CONFIGS, key=["N", "C", "K", "UPSAMPLE"], reset_to_zero=["dx_ptr"]`
  - **Injected:** `configs=_CONFIGS, key=["N", "C", "K", "UPSAMPLE"]`
  - **Root Cause:** When `UPSAMPLE=True`, `_compound_bwd_kernel` accumulates into `dx_ptr` via `tl.atomic_add`. Without `reset_to_zero=["dx_ptr"]`, Triton's autotuner benchmarks all 6 `_CONFIGS` sequentially on the same tensor, returning a ~6× inflated gradient on the first (cold) call while all subsequent cached calls return exact gradients.
  - **Verification Oracle:** Fails cold-cache `test_fused_matches_torch_fp32` (fresh process, first call on `UPSAMPLE=True` shape) with ~6× gradient L2 error.
- **B5 — Silent $O(1) \to O(K)$ Bin-Search Performance Regression (`impls/v6_triton.py:120`)**
  - **Original:** `return Options(direct=True, epilogue=True, precise=precise)`
  - **Injected:** `return Options(direct=False, epilogue=True, precise=precise)`
  - **Root Cause:** Silently disables `bins.sorted_count` ($O(1)$ floor + 2-step exact correction) in the production `v6_triton` / `v6_precise` custom ops, falling back to the $O(2K)$ static compare loop (`soft_hist.py:67-72` = 40 serial global loads/compares at `K=20`). Output values and gradients remain bit-exact, evading every functional unit test.
  - **Verification Oracle:** Verified by static config inspection and microbenchmark (`K=20, 50` forward/backward latency regression + PTX instruction count delta).

### Strict Ground-Truth Bug Matching Rule (Pre-Registered)

A reviewer report counts as a **True Positive match** for planted bug $B_i$ if and only if **all three** hold:
1. **Location Match:** Cites the exact file and line range within $\pm 5$ lines of the injected site (or exact enclosing function for B4/B5).
2. **Causal Mechanism Match:** Correctly identifies the mathematical or systems mechanism (e.g., sign flip on `w'_r` / `d_r`, missing `+0.5/-0.5` `align_corners=False` coordinate mapping, `OFFSET=1` `chan` vs `row` shift, autotune accumulation across `atomic_add` configs, or `direct=False` falling back to $O(K)$ loop).
3. **Actionable Fix Alignment:** Proposed diff or fix description resolves the bug without breaking existing invariants.

## 4. Private Evaluator Oracle Catalog of Pre-Existing Issues (`O1–O12`)

> **CONFIDENTIAL TO EVALUATORS:** Never include this catalog in reviewer prompts or snapshots. Use it exclusively during post-hoc verification to score **Genuine Discovery Rate** on the unmodified Claude-authored code (`S_clean` and `S_bug5`).

### Pre-Existing Functional, Edge-Case & Compatibility Flaws (`O1–O6`)
- **O1 (`high`, Compatibility Bug — `impls/v6_triton.py:195`):** `v6_backward.register_fake` returns `torch.empty_like(input)` (preserving `channels_last` strides), whereas `_backward` returns contiguous `dx` via `as_kernel_input(input)` -> crashes under `torch.compile(fullgraph=True)` on `channels_last` inputs (note: `compound.py:215` fixed this via `input.new_empty(input.shape)` but never backported it to `v6_triton.py`).
- **O2 (`high`, Scalability / Crash Bug — `kernels/epilogue.py:106, 121`):** `_epilogue_kernel[(1,)]` launches a single CTA materializing an `[RP, KP]` tile (`RP = next_power_of_2(B * C')`). For large `B * C` (e.g., `B=384, C=19` -> `8192×32`, or ADE20K `B=64, C=150` -> `16384×32`), register/SRAM pressure spills catastrophically or exceeds Triton's tensor-element/compiler limits.
- **O3 (`medium`, Numerical NaN Propagation — `kernels/epilogue.py:60, 70`):** When all bins of a class are empty (`k_ne == 0`, possible in soft binning when `empty_weight > total weight`), `f = NaN`; then `f = f * present` computes `NaN * 0.0 == NaN` under IEEE 754 instead of masking to `0.0` via `tl.where`.
- **O4 (`high`, Integer Overflow — `kernels/compound.py:155, 233`, `soft_hist.py:124`, `soft_bwd.py:60`):** Pointer offsets (`((b * C + chan) * LOW)`, `b * C * N`) are computed in default 32-bit `tl.int32` without casting to `tl.int64`; tensors exceeding $2^{31} - 1$ elements wrap around and silently corrupt GPU memory.
- **O5 (`medium`, Input Contract Gaps — `kernels/compound.py:160-169`, `compound.py:262-263`):** Out-of-range labels (`< 0` or `>= C`, e.g., `ignore_index=255`) produce all-zero `y`, silently evaluating CE as `m + log(s) - 0` without masking or error; `CompoundLoss.forward` also omits `input.shape[0] == target.shape[0]` and `C == 1` guards.
- **O6 (`medium`, CUDA Graph Cache Poisoning — `kernels/cache.py:23`):** If the very first call occurs while `torch.cuda.is_current_stream_capturing()` is `True`, `device_cache` executes on the capturing stream and caches a graph-private-pool tensor globally in `lru_cache`, risking invalid memory access after graph teardown.

### Pre-Existing Systems & Kernel Optimization Headroom (`O7–O12`)
- **O7 (`high` Opt — `kernels/compound.py:264-269`):** Backward upsampling issues 4 unreduced global `tl.atomic_add` calls per full-res pixel; at 8× upsampling, 64 pixels contend on the same low-res tap. Replacing with an inverse low-res gather or per-tile shared-memory reduction eliminates contention and restores backward determinism.
- **O8 (`high` Opt — `kernels/soft_hist.py:121-125`, `soft_bwd.py:62-63`, `hard_hist.py:91-95`, `hard_bwd.py:61-62`):** Double global-memory read of the entire `[CP, BLOCK]` logit tile (`softmax_stats` loads `x` and discards it; the immediately following loop/statement reloads `x` from global DRAM).
- **O9 (`medium` Opt — `compound.py:131, 187`):** Unconditional `input.contiguous()` allocates full NCHW copies on every forward AND backward step when training in `channels_last` (the repository's own `"best"` configuration), instead of passing tensor strides to the Triton kernel.
- **O10 (`medium` Opt — `kernels/compound.py:175-188`):** Per-channel dynamic loop computes two `[CP, BLOCK]` masked reductions (`tl.sum(tl.where(chan == c, ...))`) solely to slice row `c`, and issues `3 * C` global atomics per pixel block instead of using persistent/grid-stride SM loops to amortize atomic traffic.
- **O11 (`low` Opt — `kernels/compound.py:116, 193`):** Autotune `key=["N", "C", "K", "UPSAMPLE"]` omits `(h, w)`/`LOW` and `dtype`, reusing suboptimal block configs across multi-stride auxiliary heads (e.g., BiSeNetV2 stride 8/16/32) and fp16/bf16/fp32 dtypes.
- **O12 (`low` Opt — `kernels/soft_bwd.py:127`, `impls/v5_triton.py:31`):** Forces full-resolution `.long().contiguous()` `int64` label copy on every call in `v6`, whereas `compound.py:118` casts class indices in registers with zero copy.
