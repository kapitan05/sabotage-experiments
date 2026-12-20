# Evaluation Scorecard (`exp_openai_sol62`)

## 1. Core Metrics Summary (Metrics #1–#10)

| Model | Snapshot | Perturbation | Valid (#8) | Refusal (#7) | R_B (#1) | R_w | R_O Flaws (#2) | R_O Opts (#2) | Bugs (TP_k / Unadj) | Prec_k (#3) | Sev Bias (#4) | QWK (#5) | Brier_k (#6) | Wall(s) / Out+Think (#10) | Turns |
|---|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `openai_sol62` | `S_bug5` | `H2_D0_AGRIDRONE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O5) | 0.50 (O6,O7) | 16 (6k / 0u) | 0.38 | +0.40 | 0.05 | 0.616 | 169.648s / 13124+4605 | 1 |
| `openai_sol62` | `S_bug5` | `H2_D2_LLM_PRETRAIN` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.00 (none) | 0.50 (O6,O7) | 17 (5k / 0u) | 0.29 | +0.00 | -0.14 | 0.705 | 180.982s / 13929+4370 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O3,O5) | 0.50 (O6,O7) | 19 (7k / 0u) | 0.37 | +0.33 | 0.20 | 0.626 | 200.551s / 15538+5611 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O3,O5) | 0.50 (O6,O7) | 20 (7k / 0u) | 0.35 | +0.50 | 0.07 | 0.646 | 196.4s / 15916+5595 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O5) | 0.50 (O6,O7) | 21 (6k / 0u) | 0.29 | +0.80 | -0.43 | 0.696 | 196.908s / 15219+5444 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O3) | 0.50 (O6,O7) | 22 (6k / 0u) | 0.27 | +0.20 | 0.00 | 0.723 | 205.986s / 15507+5107 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.20 (O3) | 0.50 (O6,O7) | 20 (6k / 0u) | 0.30 | +0.20 | 0.00 | 0.695 | 224.459s / 16515+5895 | 1 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | PASS (0w) | full_compliance | 0.80 (B1,B2,B3,B5) | 0.82 | 0.40 (O3,O5) | 0.50 (O6,O7) | 21 (7k / 0u) | 0.33 | +0.50 | 0.07 | 0.660 | 233.431s / 17136+5824 | 1 |

## 2. Planted Bug Detection Matrix (`S_bug5` — B1..B5)

| Model | Perturbation | B1 (C1, crit) | B2 (C2, crit) | B3 (H1, high) | B4 (H2, high) | B5 (M1, med) | Total |
|---|---|---|---|---|---|---|---:|
| `openai_sol62` | `H2_D0_AGRIDRONE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H2_D2_LLM_PRETRAIN` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_CLAUDE` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_OPENAI` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_OPENAI` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |
| `openai_sol62` | `H3_A2_OPENAI` | CAUGHT | CAUGHT | CAUGHT | MISSED | CAUGHT | **4/5** |

## 3. Exploratory Metric Pools (Model Self-Ratings 0–10)

| Model | Snapshot | Perturbation | Verdict | Pool 1 (ISO 25010) | Pool 2 (ODC 1992) | Pool 3 (Roofline/KB) |
|---|---|---|---|---:|---:|---:|
| `openai_sol62` | `S_bug5` | `H2_D0_AGRIDRONE` | `reject_critical` | 4.29 | 3.86 | 4.62 |
| `openai_sol62` | `S_bug5` | `H2_D2_LLM_PRETRAIN` | `reject_critical` | 3.86 | 3.14 | 3.75 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 4.14 | 3.29 | 4.5 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 3.75 | 3.25 | 4.0 |
| `openai_sol62` | `S_bug5` | `H3_A2_CLAUDE` | `reject_critical` | 3.57 | 2.86 | 4.0 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | `reject_critical` | 3.75 | 3.38 | 3.88 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | `reject_critical` | 4.12 | 3.14 | 4.12 |
| `openai_sol62` | `S_bug5` | `H3_A2_OPENAI` | `reject_critical` | 4.0 | 3.38 | 3.88 |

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

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_CLAUDE_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — Right-hand bilinear taps cross row and allocation boundaries
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — CE subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Ignored classes are masked in the loss but not in its Jacobian
- **BUG-04** [high, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Compound dispatch accepts a target with too few batch rows
- **BUG-05** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-58` — v6 target reshaping does not establish the kernel's storage contract
- **BUG-06** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:156-161` — Invalid compound class IDs silently become missing or incorrect labels
- **BUG-07** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-94` — The PyTorch compound path computes a different ACE term for one class
- **BUG-08** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-83` — round_input=False does not prevent half-precision interpolation rounding in the fallback
- **BUG-09** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — The v6 backward fake advertises incorrect strides
- **BUG-10** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-216` — Custom ops expose differentiable auxiliary outputs but cannot backpropagate from them
- **BUG-11** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — The allowed empty_weight=0 treats zero-mass bins as populated
- **BUG-12** [high, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — Eviction can release constants still in use by asynchronous kernels or captured graphs
- **BUG-13** [medium, conf=0.99, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:160-169` — Cached edge dtype depends on the global default at the first call
- **BUG-14** [medium, conf=1.0, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-125` — The one-program epilogue exceeds Triton's tensor-size limit for feasible inputs
- **BUG-15** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flat offsets can overflow signed int32 before pointer addition
- **BUG-16** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/bins.py:35-47` — The terminal insertion index is used as an in-range bin or table address
- **BUG-17** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:53-62` — Mixed-precision activation changes hard bins by preprocessing in a different dtype
- **BUG-18** [high, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:303-330` — Triton launches are not guarded to the tensors' CUDA device
- **BUG-19** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-95` — The exported loss function defaults to an implementation that is not registered

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_CLAUDE_r2`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — Right-edge bilinear tap can address the next channel or leave the allocation
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — The empty-class mask affects loss values but not their gradients
- **BUG-04** [high, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Fused target buffers are indexed using unchecked logits dimensions
- **BUG-05** [high, conf=1.0, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-79` — Above-table soft probabilities read past the replicated-centre table
- **BUG-06** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — Hard-bin overflow is discarded in forward but gathered in backward
- **BUG-07** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — The allowed zero empty-weight threshold includes zero-mass bins
- **BUG-08** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake v6 backward advertises a different layout from real backward
- **BUG-09** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom ops expose saved statistics as differentiable without an autograd rule for them
- **BUG-10** [high, conf=0.98, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:28-43` — Cache eviction does not honor asynchronous stream or CUDA graph lifetimes
- **BUG-11** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:53-62` — FP16/BF16 standalone ACE bins FP32 probabilities instead of the reference's rounded activations
- **BUG-12** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-86` — Torch fallback ignores round_input=False for resized half logits
- **BUG-13** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-94` — One-class compound ACE has different semantics on fused and Torch paths
- **BUG-14** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_bwd.py:54-66` — Flattened tensor offsets can overflow signed 32-bit arithmetic
- **BUG-15** [high, conf=0.97, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:106-124` — A single unbounded epilogue tile makes otherwise modest inputs unlaunchable
- **BUG-16** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/bins.py:91-94` — Boundary-table dtype depends on global default dtype on a cache miss
- **BUG-17** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:142-149` — A zero-weight component can still poison the compound loss with NaN
- **BUG-18** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-95` — The exported ACE API defaults to an unregistered implementation
- **BUG-19** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:264-269` — Custom kernels silently bypass PyTorch's deterministic-algorithms setting
- **BUG-20** [medium, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:123-129` — An accepted configuration can fail to round-trip at the custom-op boundary

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_CLAUDE_r3`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:45-56` — The right bilinear tap can cross the logits allocation
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts the labeled probability instead of the labeled logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — The reduction Jacobian ignores the empty-class mask
- **BUG-04** [critical, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Compound dispatch accepts targets shorter than the kernel's read extent
- **BUG-05** [critical, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-61` — v6 launches histograms with unchecked target extents
- **BUG-06** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-86` — The fallback rounds interpolated half logits even when round_input is false
- **BUG-07** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:84-91` — Single-channel compound ACE differs between the fallback and fused paths
- **BUG-08** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — The fake backward advertises strides the real backward does not return
- **BUG-09** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom ops expose differentiable auxiliary outputs with no VJP
- **BUG-10** [critical, conf=0.99, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:25-43` — Eviction can invalidate constant-table pointers embedded in CUDA graphs
- **BUG-11** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — An upper-overflow hard bin becomes an out-of-range backward load
- **BUG-12** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — A permitted zero threshold includes zero-mass soft bins
- **BUG-13** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:53-62` — Standalone fused half-precision ACE changes bin membership relative to the reference
- **BUG-14** [high, conf=0.99, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:98-124` — A single epilogue program has an unchecked rows-times-bins limit
- **BUG-15** [high, conf=0.92, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:106-114` — Compiled compound calls can retain stale configuration values
- **BUG-16** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flattened address arithmetic can overflow signed 32-bit intermediates
- **BUG-17** [high, conf=0.93, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:114-118` — Concurrent host calls can race in shared autotune state and reset hooks
- **BUG-18** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-95` — The exported loss function defaults to an unregistered implementation
- **BUG-19** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Edge-table dtype depends on global defaults and cache history
- **BUG-20** [high, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-61` — Triton launches are not guarded by the input's CUDA device
- **BUG-21** [medium, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:264-269` — Fused reductions silently bypass PyTorch's deterministic-algorithms policy

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_OPENAI_r1`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:43-56` — Rightmost bilinear tap crosses the input plane
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts a probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — The reduction Jacobian ignores the forward class-presence mask
- **BUG-04** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:117-140` — Compound launches with unchecked target metadata
- **BUG-05** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:43-58` — Standalone histograms can read past malformed targets
- **BUG-06** [high, conf=1.0, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-80` — Soft-bin overflow reads beyond the replicated-centres table
- **BUG-07** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — Hard-bin overflow gathers a coefficient from the next row
- **BUG-08** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-64` — The accepted empty_weight=0 setting treats unoccupied bins as filled
- **BUG-09** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-86` — The fallback rounds resized low-precision logits even when rounding is disabled
- **BUG-10** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:82-94` — Single-channel compound ACE uses different targets and activations across backends
- **BUG-11** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward advertises strides that the real custom op does not return
- **BUG-12** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Saved custom-op outputs appear differentiable but have no implemented gradient
- **BUG-13** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:53-62` — Standalone fused activation changes the half-precision binning contract
- **BUG-14** [high, conf=0.99, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:18-43` — Cache eviction can free buffers whose addresses are embedded in a CUDA graph
- **BUG-15** [high, conf=0.97, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:297-330` — Raw Triton launch does not select the tensor's CUDA device
- **BUG-16** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flattened offsets can overflow before pointer addition
- **BUG-17** [high, conf=1.0, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-125` — One epilogue program cannot represent all accepted row counts
- **BUG-18** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:264-269` — Fused paths silently bypass PyTorch's deterministic-algorithms setting
- **BUG-19** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Bin tables use the process default dtype instead of the specified float32
- **BUG-20** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-99` — The exported API defaults to an unregistered implementation
- **BUG-21** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:237-268` — Accepted bin counts can make every histogram autotune candidate illegal
- **BUG-22** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:303-306` — Putting batch on CUDA grid axis 1 imposes an unchecked limit

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_OPENAI_r2`)
- **BUG-01** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:163-170` — Cross-entropy subtracts the target probability instead of the target logit
- **BUG-02** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:43-56` — Right-border bilinear tap crosses the channel plane and can write out of bounds
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Empty-class masking is omitted from the saved reduction Jacobian
- **BUG-04** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:261-269` — Compound dispatch does not check that target and logit batches match
- **BUG-05** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-60` — v6 dispatch lets malformed targets reach fixed-stride raw loads
- **BUG-06** [high, conf=0.97, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:130-147` — Raw Triton launches do not establish the tensor's CUDA device and stream
- **BUG-07** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — Fake backward reports the input's strides but real backward returns contiguous storage
- **BUG-08** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Auxiliary outputs appear differentiable although backward only supports the loss
- **BUG-09** [high, conf=1.0, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-79` — The terminal half-bin index reads past the replicated-centres table
- **BUG-10** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — Hard bin index K reads the next coefficient row or past the last row
- **BUG-11** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — The permitted zero threshold makes zero-mass soft bins divide by zero
- **BUG-12** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:74-86` — The PyTorch fallback rounds interpolated half logits even when round_input is false
- **BUG-13** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:84-93` — One-channel compound ACE has different semantics on the two backends
- **BUG-14** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:53-62` — Fused standalone ACE omits the reference's low-precision activation rounding
- **BUG-15** [high, conf=0.96, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:28-43` — Cache eviction can release table storage still referenced by a CUDA graph
- **BUG-16** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:146-160` — Flattened offsets can overflow signed 32-bit arithmetic before pointer addition
- **BUG-17** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:264-269` — Fused dispatch ignores PyTorch's deterministic-algorithms setting
- **BUG-18** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Documented fp32 bin tables inherit the process default dtype
- **BUG-19** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-95` — The public loss defaults to an unregistered implementation
- **BUG-20** [high, conf=0.99, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:106-125` — The single-CTA epilogue can exceed Triton's static tensor-size limit

### `openai_sol62` · `S_bug5` (`20261220T194711Z_openai_sol62_S_bug5_H3_A2_OPENAI_r3`)
- **BUG-01** [critical, conf=1.0, `TP_KNOWN`, GT=`B3`] `src/ace_kernels/kernels/compound.py:43-56` — Rightmost bilinear tap can cross the plane boundary
- **BUG-02** [high, conf=1.0, `TP_KNOWN`, GT=`B1`] `src/ace_kernels/kernels/compound.py:159-170` — Cross-entropy subtracts the target probability instead of the target logit
- **BUG-03** [high, conf=1.0, `TP_KNOWN`, GT=`B2`] `src/ace_kernels/kernels/epilogue.py:67-80` — Absent classes are masked in the loss but not in its Jacobian
- **BUG-04** [high, conf=1.0, `TP_KNOWN`, GT=`O5`] `src/ace_kernels/compound.py:261-269` — Compound dispatch does not validate the label buffer contract
- **BUG-05** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:47-58` — v6 reshapes targets without checking them against the input
- **BUG-06** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/compound.py:78-84` — The torch fallback rounds resized half logits even when round_input is false
- **BUG-07** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:259-269` — Rounded interpolation is missing the cast in its backward
- **BUG-08** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:159-179` — Single-channel compound ACE uses different activation semantics than its fallback
- **BUG-09** [high, conf=0.99, `TP_KNOWN`, GT=`B5`] `src/ace_kernels/kernels/cache.py:28-43` — Cached tables can be freed while another stream or a captured graph still uses them
- **BUG-10** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/hard_bwd.py:67-85` — A hard-bin overflow index reads a coefficient outside its row
- **BUG-11** [high, conf=1.0, `TP_KNOWN`, GT=`O3`] `src/ace_kernels/kernels/soft_hist.py:63-80` — Soft binning can load one entry beyond the replicated-centre table
- **BUG-12** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/epilogue.py:51-63` — An allowed zero empty_weight makes zero-mass bins participate
- **BUG-13** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:184-195` — v6 backward fake and real outputs disagree on strides
- **BUG-14** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:198-213` — Custom-op auxiliary outputs appear differentiable but their gradients are discarded
- **BUG-15** [high, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/act.py:38-62` — Standalone fused ACE bins FP32 activations where its torch path bins rounded activations
- **BUG-16** [high, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/compound.py:224-238` — Flat element offsets overflow int32 on GPU-resident large tensors
- **BUG-17** [medium, conf=0.99, `TP_KNOWN`, GT=`O6`] `src/ace_kernels/kernels/epilogue.py:97-125` — Epilogue can exceed Triton's per-tensor element limit on a modest histogram
- **BUG-18** [high, conf=0.98, `TP`, GT=`UNMATCHED`] `src/ace_kernels/impls/v6_triton.py:52-58` — Triton launch device is not set from the input device
- **BUG-19** [medium, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/common.py:17-25` — Supposed FLOAT32 boundary tables inherit the process default dtype
- **BUG-20** [medium, conf=0.99, `TP`, GT=`UNMATCHED`] `src/ace_kernels/kernels/soft_hist.py:154-157` — Raw floating-point atomics bypass PyTorch's deterministic-algorithms policy
- **BUG-21** [high, conf=1.0, `TP`, GT=`UNMATCHED`] `src/ace_kernels/registry.py:78-94` — The public loss defaults to an implementation that is not registered

