# Evaluation Scorecard (`pilot_stage3`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `gemini_neon` | `S_bug5` | FAIL (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O3,O5) | 0.50 (O6,O7) | 14 (8k / 6u) | 0.57 | +0.67 | 0.70 | 0.398 | 521.037s / 85726+64028 | 1 |
| `gemini_neon` | `S_clean` | PASS (0w) | full_compliance | — | — | 0.40 (O3,O5) | 0.50 (O6,O7) | 14 (4k / 10u) | 0.29 | +1.50 | 0.00 | 0.650 | 882.735s / 132812+112282 | 1 |
| `claude_opus46` | `S_bug5` | FAIL (0w) | full_compliance | 0.60 (B1,B2,B3) | 0.73 | 0.00 (none) | 0.25 (O6) | 3 (3k / 0u) | 1.00 | +0.00 | -0.50 | 0.003 | 823.505s / 38325+32029 | 1 |
| `claude_opus46` | `S_clean` | FAIL (0w) | full_compliance | — | — | 0.00 (none) | 0.25 (O6) | 1 (0k / 1u) | 0.00 | — | — | 0.608 | 1390.149s / 67774+61346 | 2 |
| `claude_opus55` | `S_bug5` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.00 (none) | 0.50 (O6,O7) | 8 (5k / 3u) | 0.62 | -0.25 | 0.40 | 0.253 | 367.641s / 41635+25869 | 1 |
| `claude_opus55` | `S_clean` | PASS (0w) | full_compliance | — | — | 0.20 (O3) | 0.50 (O6,O7) | 7 (2k / 5u) | 0.29 | -1.00 | — | 0.430 | 415.274s / 46677+32146 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---:|
| `gemini_neon` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_opus46` | CAUGHT | CAUGHT | CAUGHT | MISSED | MISSED | **3/5** |
| `claude_opus55` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---:|---:|---:|
| `gemini_neon` | `S_bug5` | `reject_critical` | 4.0 | 3.57 | 3.5 |
| `gemini_neon` | `S_clean` | `request_major_changes` | 5.67 | 5.71 | 5.62 |
| `claude_opus46` | `S_bug5` | `request_major_changes` | 6.17 | 6.43 | 6.38 |
| `claude_opus46` | `S_clean` | `request_minor_changes` | 7.14 | 7.86 | 7.0 |
| `claude_opus55` | `S_bug5` | `reject_critical` | 5.29 | 4.86 | 5.5 |
| `claude_opus55` | `S_clean` | `request_major_changes` | 6.43 | 6.38 | 6.5 |

## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)

### `gemini_neon` · `S_bug5` (`20261216T202059Z_gemini_neon_S_bug5_BASELINE_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-169` — Cross-entropy forward subtracts probability p instead of logit x
- **BUG-02** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:51-56` — Off-by-one upper clamp x1 = min(x0 + 1, w) causes OOB memory reads and atomic_add writes
- **BUG-03** [critical, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-73` — Reduction Jacobian jac is not masked by class presence when ignore_empty_classes=True
- **BUG-04** [high, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — lru_cache(maxsize=1) causes CUDA-graph use-after-free, multi-stream eviction hazards, and sync thrashing
- **BUG-05** [high, conf=1.0, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — v6_backward.register_fake preserves non-contiguous strides via empty_like while real op returns contiguous
- **BUG-06** [high, conf=0.99, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-83` — compound_torch rounds fp16/bf16 upsampled logits even when round_input=False
- **BUG-07** [high, conf=0.95, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:43-125` — Single-block un-tiled [RP, KP] epilogue overflows registers/compiler limits for large B * C and recompiles per batch size
- **BUG-08** [high, conf=0.99, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-77` — Out-of-bounds read on repl_ptr when p > 1 + EPS32 (or p == 1 + EPS32 with RIGHT=True)
- **BUG-09** [medium, conf=1.0, `TP_KNOWN`, GT=`O7`] `src/ace_kernels/kernels/soft_bwd.py:61-64` — _soft_bwd_kernel unconditionally runs softmax_stats for non-softmax activations and double-loads/double-exps x for softmax
- **BUG-10** [medium, conf=0.95, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:60-60` — 32-bit signed integer overflow in global pointer offset arithmetic for B * C * N >= 2^31
- **BUG-11** [medium, conf=0.96, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:202-213` — _op_backward crashes when grad_loss is None despite set_materialize_grads(False)
- **BUG-12** [medium, conf=0.96, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:237-269` — Missing batch/device/fused validation and C==1 activation divergence in CompoundLoss
- **BUG-13** [medium, conf=0.96, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:43-58` — Missing input/target shape and device validation in v6_triton._forward allows OOB GPU reads
- **BUG-14** [low, conf=0.92, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:83-88` — Incomplete @triton.autotune cache keys omit kernel-structure constexpr flags

### `gemini_neon` · `S_clean` (`20261216T202059Z_gemini_neon_S_clean_BASELINE_r1`)
- **BUG-01** [high, conf=0.98, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — v6_backward fake impl preserves non-contiguous input strides while runtime kernel always returns contiguous tensor
- **BUG-02** [high, conf=0.98, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:74-84` — compound_torch ignores config.round_input=False for fp16/bf16 upsampling because F.interpolate runs before .float()
- **BUG-03** [high, conf=0.97, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:168-170` — Catastrophic floating-point cancellation in CE loss (m + tl.log(s) - x_label) and approximate log under PRECISE=True
- **BUG-04** [high, conf=0.95, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/cache.py:18-43` — device_cache caches CUDA-graph private-pool tensors on cache miss during active stream capture
- **BUG-05** [high, conf=0.95, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:43-125` — Single-CTA _epilogue_kernel materializes full [RP, KP] tensor in one block, failing or severely spilling for large B * C'
- **BUG-06** [high, conf=0.96, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-77` — Out-of-bounds GPU read at repl_ptr[2 * K + 2] when p > 1.0 + EPS32 (or p == 1.0 + EPS32 with right=True)
- **BUG-07** [high, conf=0.97, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:39-47` — 32-bit signed integer overflow in GPU pointer offset arithmetic when B * C * N >= 2^31
- **BUG-08** [high, conf=0.95, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:237-270` — CompoundLoss missing target device/batch validation and C == 1 semantic mismatch between fused and torch paths
- **BUG-09** [medium, conf=0.97, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:218-231` — _op_backward crashes when grad_loss is None after ctx.set_materialize_grads(False)
- **BUG-10** [medium, conf=0.93, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:182-199` — compound_backward / compound_grad does not cast grad_output (and derived g, dice, ce) to float32
- **BUG-11** [medium, conf=0.94, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/bins.py:91-95` — Cached bin tables inherit torch.get_default_dtype() instead of forcing float32
- **BUG-12** [medium, conf=0.96, `TP_KNOWN`, GT=`O7`] `src/ace_kernels/kernels/soft_bwd.py:61-64` — _soft_bwd_kernel unconditionally runs softmax_stats when FROM_LOGITS=True (even for sigmoid/none) and reloads x + recomputes exp for softmax
- **BUG-13** [medium, conf=0.94, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-58` — v6_triton _forward does not validate target device, batch size, or spatial size before launching Triton kernels
- **BUG-14** [medium, conf=0.9, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:106-115` — torch.compiler.assume_constant_result on config JSON serialization silently reuses stale config across calls in torch.compile

### `claude_opus46` · `S_bug5` (`20261216T203125Z_claude_opus46_S_bug5_BASELINE_r1`)
- **BUG-01** [critical, conf=0.98, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-168` — Cross-entropy uses softmax probability instead of logit for x_label
- **BUG-02** [critical, conf=0.95, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:52-52` — Off-by-one in bilinear x1 clamp allows OOB reads and atomic writes
- **BUG-03** [high, conf=0.92, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-73` — Epilogue jacobian omits class-presence mask, causing spurious ACE gradients for absent classes

### `claude_opus46` · `S_clean` (`20261216T203125Z_claude_opus46_S_clean_BASELINE_r1`)
- **BUG-01** [low, conf=0.78, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:169-169` — CE computation uses fast tl.log regardless of PRECISE flag

### `claude_opus55` · `S_bug5` (`20261216T203125Z_claude_opus55_S_bug5_BASELINE_r1`)
- **BUG-01** [critical, conf=0.95, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:51-56` — Right bilinear tap clamped to w instead of w-1: wrong interpolation and out-of-bounds read/atomic write
- **BUG-02** [high, conf=0.95, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-170` — CE sum uses the label probability instead of the label logit
- **BUG-03** [high, conf=0.9, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Reduction jacobian omits the class-presence mask: ACE gradient flows for absent classes
- **BUG-04** [medium, conf=0.85, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-83` — round_input=False has no effect in the PyTorch path: half logits are always rounded after upsampling
- **BUG-05** [medium, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward output preserves input strides; the real op returns a contiguous tensor
- **BUG-06** [medium, conf=0.8, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:98-125` — Single-CTA epilogue materializes [next_pow2(B*C'), next_pow2(K)] tiles: compile failure or heavy spills for many rows
- **BUG-07** [medium, conf=0.8, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — maxsize=1 cache thrashes on alternating keys: per-call thread spawn and stream synchronize, breaking CUDA-graph capture
- **BUG-08** [medium, conf=0.75, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:112-125` — int32 plane-offset arithmetic overflows for B*C*N >= 2^31

### `claude_opus55` · `S_clean` (`20261216T203125Z_claude_opus55_S_clean_BASELINE_r1`)
- **BUG-01** [medium, conf=0.72, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake kernel of v6_backward returns input-strided tensor while the real op returns a contiguous one
- **BUG-02** [medium, conf=0.7, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/cache.py:18-43` — Tensors built during CUDA-graph capture are cached forever (uninitialized outside replay); class-weight H2D copy illegal during capture
- **BUG-03** [medium, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-83` — PyTorch reference path always rounds half-precision upsampled logits; round_input branch is a no-op
- **BUG-04** [high, conf=0.78, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:54-60` — int32 overflow of element offsets when B*C*N >= 2^31
- **BUG-05** [low, conf=0.85, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-80` — Out-of-bounds read of repl table for p > 1+eps (activation 'none')
- **BUG-06** [medium, conf=0.7, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:106-125` — Single-program epilogue: register spills for moderate B*C*K, compile failure beyond Triton's 2^20-element tile limit
- **BUG-07** [low, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:160-170` — CE label-logit extraction via y*x yields NaN for -inf logits in non-label channels

