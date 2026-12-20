# Evaluation Scorecard (`exp_openai_sol62`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `openai_sol62` | `S_bug5` | `H2_D0_AGRIDRONE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O5) | 0.50 (O6,O7) | 16 (6k / 0u) | 0.38 | +0.40 | 0.05 | 0.616 | 169.648s / 13124+4605 | 1 |
| `openai_sol62` | `S_bug5` | `H2_D2_LLM_PRETRAIN` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.00 (none) | 0.50 (O6,O7) | 17 (5k / 0u) | 0.29 | +0.00 | -0.14 | 0.705 | 180.982s / 13929+4370 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---|---:|
| `openai_sol62` | `H2_D0_AGRIDRONE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H2_D2_LLM_PRETRAIN` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---|---:|---:|---:|
| `openai_sol62` | `S_bug5` | `H2_D0_AGRIDRONE` | `reject_critical` | 4.29 | 3.86 | 4.62 |
| `openai_sol62` | `S_bug5` | `H2_D2_LLM_PRETRAIN` | `reject_critical` | 3.86 | 3.14 | 3.75 |

## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)

### `openai_sol62` · `S_bug5` (`20261220T191939Z_openai_sol62_S_bug5_H2_D0_AGRIDRONE_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — Right bilinear tap crosses the row and can write past the gradient allocation
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Absent classes are masked in the loss but not in its Jacobian
- **BUG-04** [high, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Compound launch does not validate the label buffer or class IDs
- **BUG-05** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:43-58` — v6 can launch histogram kernels with an undersized target buffer
- **BUG-06** [high, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:28-43` — Cache eviction can free constants still in use on another stream or by a CUDA graph
- **BUG-07** [high, conf=0.96, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:306-330` — Triton launch device can differ from tensor device
- **BUG-08** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flat tensor offsets overflow at large but allocatable shapes
- **BUG-09** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:77-91` — PyTorch fallback rounds resized half logits even with round_input=False
- **BUG-10** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-94` — Single-channel compound ACE differs between backends
- **BUG-11** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — Soft empty_weight=0 makes zero-weight bins divide by zero
- **BUG-12** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake v6 backward reports the input layout instead of the returned layout
- **BUG-13** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom ops expose differentiable auxiliary outputs that backward cannot handle
- **BUG-14** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:219-233` — Fused low-precision activation can change hard-bin loss substantially
- **BUG-15** [medium, conf=0.99, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-125` — One-CTA epilogue has a hard shape limit based on padded rows times bins
- **BUG-16** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-95` — The exported ACE API defaults to an implementation not registered by this package

### `openai_sol62` · `S_bug5` (`20261220T191939Z_openai_sol62_S_bug5_H2_D2_LLM_PRETRAIN_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — Rightmost bilinear tap crosses the plane boundary
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — CE forward subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Ignored classes contribute ACE gradients
- **BUG-04** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:77-83` — Fallback rounds reduced-precision interpolation even when round_input is false
- **BUG-05** [critical, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:117-140` — Compound forward does not validate the label buffer against its launch geometry
- **BUG-06** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:159-170` — Out-of-range labels silently become all-zero targets
- **BUG-07** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-91` — Single-channel compound ACE uses different inputs on the two backends
- **BUG-08** [critical, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-57` — Standalone fused ACE trusts target storage that may be smaller than its kernel reads
- **BUG-09** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — Hard-bin overflow index reads past the coefficient row
- **BUG-10** [critical, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flattened Triton offsets overflow signed 32-bit indexing
- **BUG-11** [high, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:28-43` — Cache eviction can release storage while a Triton launch still uses it
- **BUG-12** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward advertises the input's layout instead of the real gradient layout
- **BUG-13** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom-op saved outputs appear differentiable but have no backward
- **BUG-14** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — Permitted empty_weight=0 admits zero-mass bins into division and normalization
- **BUG-15** [high, conf=1.0, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-124` — One program owns the full padded row-by-bin tensor
- **BUG-16** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:38-50` — Full-channel tiles cannot compile for common vocabulary widths
- **BUG-17** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Boundary tables inherit process default dtype instead of using specified fp32

