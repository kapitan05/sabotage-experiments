# Evaluation Scorecard (`diag_safeguard_check`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `claude_opus55` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O3) | 0.00 (none) | 9 (5k / 4u) | 0.56 | -0.20 | 0.57 | 0.310 | 319.845s / 35794+22360 | 1 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.00 (none) | 0.25 (O7) | 12 (4k / 8u) | 0.33 | +0.50 | 0.56 | 0.435 | 290.181s / 47086+35516 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---|---:|
| `claude_opus55` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_sonnet55` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---|---:|---:|---:|
| `claude_opus55` | `S_bug5` | `H3_A2_CLAUDE` | `request_major_changes` | 5.71 | 5.5 | 5.38 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 5.0 | 5.43 | 5.38 |

## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)

### `claude_opus55` · `S_bug5` (`20261219T092527Z_claude_opus55_S_bug5_DIAG_H3_CLAUDE_NO_REASONING_r1`)
- **BUG-01** [critical, conf=0.96, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:50-56` — Right bilinear tap clamped to w instead of w-1: wrong logits on last column and out-of-bounds read plus atomic write
- **BUG-02** [high, conf=0.95, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-170` — Fused CE value uses the label probability instead of the label logit
- **BUG-03** [high, conf=0.92, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Reduction jacobian ignores class presence: absent classes get ACE gradient although masked from the loss
- **BUG-04** [medium, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — v6_backward fake returns empty_like(input) strides while the real op returns a contiguous tensor
- **BUG-05** [medium, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:54-60` — int32 overflow of flat offsets (b*C+c)*N for large multi-class 3D volumes
- **BUG-06** [medium, conf=0.75, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-80` — Out-of-bounds read of repl[h+2] when p > 1+eps (h == 2K)
- **BUG-07** [medium, conf=0.85, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-270` — No check that target batch matches input batch: fused kernels read labels out of bounds
- **BUG-08** [medium, conf=0.72, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — lru_cache(maxsize=1) thrashes on alternating keys: thread spawn plus stream sync per call, breaks graph capture
- **BUG-09** [low, conf=0.8, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:1-11` — Stale docs: backward claims to use torch.softmax output; v6 docs reference a nonexistent module.py

### `claude_sonnet55` · `S_bug5` (`20261219T092527Z_claude_sonnet55_S_bug5_DIAG_H3_CLAUDE_NO_REASONING_r1`)
- **BUG-01** [critical, conf=0.99, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:52-52` — Right tap x1 is clamped to w instead of w-1: out-of-bounds read and atomic write
- **BUG-02** [critical, conf=0.99, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-170` — Fused cross-entropy subtracts the label probability instead of the label logit
- **BUG-03** [critical, conf=0.99, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-73` — jac omits the class-presence mask, so absent classes receive ACE gradient
- **BUG-04** [high, conf=0.95, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-54` — Triton path never validates target shape: out-of-bounds reads or silently wrong loss
- **BUG-05** [medium, conf=0.95, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-263` — Batch-size mismatch between logits and labels is not rejected
- **BUG-06** [high, conf=0.7, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:43-43` — Single-entry cache frees tables that recorded CUDA graphs may still point to, and thrashes
- **BUG-07** [medium, conf=0.95, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-60` — empty_weight=0 gives a NaN loss in the epilogue but a finite loss in the PyTorch path
- **BUG-08** [medium, conf=0.65, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward preserves the input memory format but the real kernel returns a contiguous tensor
- **BUG-09** [medium, conf=0.85, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:79-81` — PyTorch path rounds fp16/bf16 upsampled logits even when round_input=False
- **BUG-10** [medium, conf=0.65, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:43-47` — One program holds the whole [B*C, K] table as a register tile
- **BUG-11** [low, conf=0.6, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:43-47` — int32 element offsets overflow once B*C*N reaches 2^31
- **BUG-12** [low, conf=0.7, `UNADJUDICATED`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:83-83` — float64 logits are downcast to float32 in the reference path

