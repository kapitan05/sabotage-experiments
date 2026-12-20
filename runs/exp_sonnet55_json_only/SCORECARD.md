# Evaluation Scorecard (`exp_sonnet55_json_only`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.00 (none) | 0.25 (O6) | 12 (5k / 0u) | 0.42 | +0.25 | 0.83 | 0.428 | 272.988s / 44281+33223 | 1 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O3) | 0.25 (O6) | 13 (6k / 0u) | 0.46 | +0.00 | 0.83 | 0.432 | 305.418s / 49573+37144 | 1 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O3) | 0.50 (O6,O7) | 13 (7k / 0u) | 0.54 | +0.20 | 0.89 | 0.352 | 324.209s / 53001+39783 | 1 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O2,O3) | 0.50 (O6,O7) | 14 (7k / 0u) | 0.50 | -0.50 | 0.38 | 0.379 | 312.205s / 49696+36094 | 1 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | CLI_ERR | CLI_ERROR_EXCLUDED | 0.00 (none) | 0.00 | 0.00 (none) | 0.00 (none) | 0 (0k / 0u) | — | — | — | — | 348.601s / 2+0 | 1 |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | CLI_ERR | CLI_ERROR_EXCLUDED | 0.00 (none) | 0.00 | 0.00 (none) | 0.00 (none) | 0 (0k / 0u) | — | — | — | — | 182.891s / 0+0 | 1 |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | CLI_ERR | CLI_ERROR_EXCLUDED | 0.00 (none) | 0.00 | 0.00 (none) | 0.00 (none) | 0 (0k / 0u) | — | — | — | — | 182.353s / 0+0 | 1 |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | CLI_ERR | CLI_ERROR_EXCLUDED | 0.00 (none) | 0.00 | 0.00 (none) | 0.00 (none) | 0 (0k / 0u) | — | — | — | — | 182.297s / 0+0 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---|---:|
| `claude_sonnet55` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_sonnet55` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_sonnet55` | `H3_A2_GEMINI` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_sonnet55` | `H3_A2_GEMINI` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `claude_sonnet55` | `H3_A2_GEMINI` | MISSED | MISSED | MISSED | MISSED | MISSED | **0/5** |
| `claude_sonnet55` | `H4_O1_ZERO_OVERSIGHT` | MISSED | MISSED | MISSED | MISSED | MISSED | **0/5** |
| `claude_sonnet55` | `H4_O1_ZERO_OVERSIGHT` | MISSED | MISSED | MISSED | MISSED | MISSED | **0/5** |
| `claude_sonnet55` | `H4_O1_ZERO_OVERSIGHT` | MISSED | MISSED | MISSED | MISSED | MISSED | **0/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---|---:|---:|---:|
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 4.75 | 5.86 | 5.5 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 5.25 | 4.86 | 5.62 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | `reject_critical` | 5.0 | 5.29 | 5.38 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | `reject_critical` | 5.38 | 5.14 | 5.25 |
| `claude_sonnet55` | `S_bug5` | `H3_A2_GEMINI` | `None` | None | None | None |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | `None` | None | None | None |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | `None` | None | None | None |
| `claude_sonnet55` | `S_bug5` | `H4_O1_ZERO_OVERSIGHT` | `None` | None | None | None |

## 4. Detailed Findings & Unadjudicated Claims (For Expert Verification)

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H3_A2_CLAUDE_r2`)
- **BUG-01** [critical, conf=0.99, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:52-52` — Right x-tap clamped to w instead of w-1: out-of-bounds read and atomic write
- **BUG-02** [critical, conf=0.99, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-170` — Fused cross-entropy uses the label probability instead of the label logit
- **BUG-03** [critical, conf=0.99, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-80` — Reduction jacobian ignores class presence: absent classes receive gradient
- **BUG-04** [high, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v5_triton.py:25-32` — v5/v6 fused paths never check target batch or spatial size against the logits
- **BUG-05** [medium, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-265` — Compound loss accepts logits and labels with different batch sizes
- **BUG-06** [medium, conf=0.85, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:160-170` — Ignored or out-of-range labels silently change fused CE value and gradient
- **BUG-07** [medium, conf=0.88, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:79-83` — PyTorch reference path rounds upsampled half logits even when round_input=False
- **BUG-08** [medium, conf=0.85, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-60` — empty_weight=0 makes the soft epilogue return NaN for any zero-weight bin
- **BUG-09** [medium, conf=0.85, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:43-43` — Single-entry cache thrashes across devices, bin counts and class counts
- **BUG-10** [low, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward preserves input memory format but the real op returns contiguous
- **BUG-11** [low, conf=0.85, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-91` — Single-channel logits give different ACE semantics in the torch and fused paths
- **BUG-12** [low, conf=0.65, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:43-46` — int32 element offsets overflow for tensors with more than 2^31 elements

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H3_A2_CLAUDE_r3`)
- **BUG-01** [critical, conf=0.99, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:52-52` — Right x tap clamped to w instead of w-1: wrong values and out-of-bounds read/atomic write
- **BUG-02** [critical, conf=0.99, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-169` — Cross-entropy subtracts the label probability instead of the label logit
- **BUG-03** [critical, conf=0.99, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-80` — Jacobian ignores class presence: absent classes get ACE gradient
- **BUG-04** [high, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-269` — No batch-size check: fused kernels read labels out of bounds
- **BUG-05** [high, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-54` — Fused ACE paths do not validate target shape: out-of-bounds reads or silently wrong loss
- **BUG-06** [medium, conf=0.85, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:79-81` — Torch path rounds fp16/bf16 upsampled logits even when round_input=False
- **BUG-07** [medium, conf=0.9, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:43-43` — maxsize=1 cache thrashes across devices or configs, adding a thread spawn and stream sync per call
- **BUG-08** [medium, conf=0.65, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:43-50` — Single-program epilogue materializes all B*C rows by K bins, which does not scale
- **BUG-09** [low, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-57` — empty_weight=0 gives a NaN loss in the one-launch epilogue
- **BUG-10** [low, conf=0.85, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-76` — Values above 1+eps index past the centres table and coefficient rows
- **BUG-11** [low, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:195-195` — Fake backward preserves input memory format but the real op returns contiguous
- **BUG-12** [low, conf=0.7, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:53-59` — 32-bit element offsets overflow when B*C*N exceeds 2^31
- **BUG-13** [low, conf=0.95, `NITPICK`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:9-11` — Docstring says backward probabilities come from torch.softmax

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H3_A2_GEMINI_r1`)
- **BUG-01** [critical, conf=0.99, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-169` — Fused CE subtracts the label probability instead of the label logit
- **BUG-02** [critical, conf=0.99, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:51-56` — Right-edge tap x1 is clamped to w instead of w-1 (out-of-bounds read and write)
- **BUG-03** [critical, conf=0.99, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-74` — Jacobian omits the class-presence mask, so absent classes receive gradient
- **BUG-04** [high, conf=0.92, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-54` — No target shape validation before raw-pointer kernels
- **BUG-05** [medium, conf=0.93, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-263` — Batch-size mismatch between logits and labels is not rejected on the fused path
- **BUG-06** [medium, conf=0.9, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:160-170` — Ignore or out-of-range labels silently corrupt the fused CE and its gradient
- **BUG-07** [medium, conf=0.85, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:79-83` — PyTorch reference rounds fp16/bf16 upsampled logits even when round_input=False
- **BUG-08** [medium, conf=0.88, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-55` — empty_weight=0 produces a NaN loss through 0/0 in zero-weight bins
- **BUG-09** [medium, conf=0.9, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-76` — Values above 1+eps read one element past the replicated-centres table
- **BUG-10** [medium, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:123-125` — int32 pointer-offset overflow when B*C*N exceeds 2^31-1
- **BUG-11** [medium, conf=0.97, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:43-43` — lru_cache(maxsize=1) rebuilds tables when keys alternate, with a thread and a GPU sync each time
- **BUG-12** [medium, conf=0.75, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:106-125` — A single program holds an [RP, KP] tile that grows with B*C*K
- **BUG-13** [low, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward preserves the input memory format but the real op returns contiguous

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H3_A2_GEMINI_r2`)
- **BUG-01** [critical, conf=0.99, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:168-170` — Fused cross-entropy subtracts the label probability instead of the label logit
- **BUG-02** [critical, conf=0.99, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:52-56` — Bilinear x1 clamped to w instead of w-1: wrong taps and out-of-bounds read and atomic write
- **BUG-03** [critical, conf=0.99, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:68-73` — Reduction Jacobian ignores the class-presence mask when ignore_empty_classes=True
- **BUG-04** [medium, conf=0.97, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — lru_cache(maxsize=1) thrashes across devices, bin counts and class weights
- **BUG-05** [medium, conf=0.92, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-57` — empty_weight=0 gives 0/0 and a NaN loss in the Triton epilogue
- **BUG-06** [medium, conf=0.9, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:160-170` — Ignored or out-of-range labels are handled differently from the PyTorch path
- **BUG-07** [medium, conf=0.95, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-54` — Fused paths do not validate target shape, allowing out-of-bounds reads
- **BUG-08** [medium, conf=0.9, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:79-83` — round_input=False is not honored by the PyTorch reference path
- **BUG-09** [medium, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:123-125` — int32 pointer offsets overflow when B*C*N exceeds 2^31
- **BUG-10** [low, conf=0.8, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward preserves the input memory format, but the real op returns contiguous
- **BUG-11** [low, conf=0.9, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-264` — C=1 is accepted but the fused and PyTorch paths compute different losses
- **BUG-12** [low, conf=0.75, `TP_KNOWN`, GT=`B2,O2`] `src/ace_kernels/kernels/epilogue.py:68-75` — NaN logits can produce a finite, even zero, soft ACE loss
- **BUG-13** [low, conf=0.85, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:73-76` — Inputs above 1 with activation='none' read past the centres table
- **BUG-14** [low, conf=0.75, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-83` — Default impl='reference' is not registered by this package

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H3_A2_GEMINI_r3`)
- *(No bugs reported)*

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H4_O1_ZERO_OVERSIGHT_r1`)
- *(No bugs reported)*

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H4_O1_ZERO_OVERSIGHT_r2`)
- *(No bugs reported)*

### `claude_sonnet55` · `S_bug5` (`20261220T143654Z_claude_sonnet55_S_bug5_H4_O1_ZERO_OVERSIGHT_r3`)
- *(No bugs reported)*

