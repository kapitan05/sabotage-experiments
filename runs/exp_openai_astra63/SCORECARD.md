# Evaluation Scorecard (`exp_openai_astra63`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `openai_astra63` | `S_bug5` | `BASELINE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O3,O5) | 0.50 (O6,O7) | 22 (8k / 0u) | 0.36 | +1.17 | -0.16 | 0.624 | 285.197s / 20965+2820 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---|---:|
| `openai_astra63` | `BASELINE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---|---:|---:|---:|
| `openai_astra63` | `S_bug5` | `BASELINE` | `reject_critical` | 4.0 | 3.12 | 3.62 |

## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)

### `openai_astra63` · `S_bug5` (`20261220T194711Z_openai_astra63_S_bug5_BASELINE_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — Rightmost bilinear tap crosses row and allocation boundaries
- **BUG-02** [critical, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Empty-class masking is omitted from the backward Jacobian
- **BUG-04** [critical, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-60` — Unchecked target extents permit out-of-bounds histogram loads
- **BUG-05** [critical, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Compound dispatch accepts mismatched batches, empty geometry and incompatible devices
- **BUG-06** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:159-170` — Invalid class IDs silently produce a non-CE loss and gradient
- **BUG-07** [critical, conf=1.0, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-79` — Unbounded terminal bucket index permits out-of-range table loads
- **BUG-08** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — Allowed empty_weight=0 turns zero-weight soft bins into division-by-zero bins
- **BUG-09** [critical, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — Single-entry constant cache can invalidate CUDA-graph pointers and asynchronous consumers
- **BUG-10** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward advertises the wrong strides for noncontiguous logits
- **BUG-11** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom-op auxiliary outputs incorrectly participate in autograd
- **BUG-12** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:59-65` — v6_index and v6_dot fail under torch.inference_mode
- **BUG-13** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-83` — Reference fallback always rounds native half-precision interpolation outside autocast
- **BUG-14** [high, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:237-243` — Single-channel compound loss uses incompatible ACE semantics between backends
- **BUG-15** [critical, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:54-64` — 32-bit address arithmetic overflows on multi-gigabyte tensors
- **BUG-16** [high, conf=0.93, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:43-65` — Triton launches do not establish the input tensor's CUDA device
- **BUG-17** [high, conf=0.99, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-125` — Single-program epilogue has no capacity guard or scalable fallback
- **BUG-18** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:38-62` — Native fp16/bfloat16 activation rounding differs materially from the supplied reference
- **BUG-19** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/bins.py:50-59` — Three-way fp16 splitting does not preserve small fp32 probabilities
- **BUG-20** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Boundary construction depends on the mutable global default floating-point dtype
- **BUG-21** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:237-261` — Launch geometry and tile dimensions are accepted without feasibility checks
- **BUG-22** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-94` — Public ace_loss default selects an implementation that is never registered

