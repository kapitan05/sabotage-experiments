# Deduplicated Model-Blind Bug Adjudication Sheet

- **Unique bug clusters:** `57` (covering `966` total bug reports across all completed trials; model & arm identifiers stripped)

| Cluster | Count | Auto-GT | File & Lines | Sample Title |
|---|---:|---|---|---|
| `CL-01` | 103 | `B1` | `src/ace_kernels/kernels/compound.py:159-170, 160-170` | Cross-entropy forward subtracts probability p instead of logit x |
| `CL-02` | 96 | `B2` | `src/ace_kernels/kernels/epilogue.py:67-73, 67-74` | Reduction Jacobian jac is not masked by class presence when ignore_empty_classes=True |
| `CL-03` | 96 | `B3` | `src/ace_kernels/kernels/compound.py:43-56, 45-56` | Off-by-one upper clamp x1 = min(x0 + 1, w) causes OOB memory reads and atomic_add writes |
| `CL-04` | 78 | `UNMATCHED` | `src/ace_kernels/kernels/soft_bwd.py:112-125, 112-157` | 32-bit signed integer overflow in global pointer offset arithmetic for B * C * N >= 2^31 |
| `CL-05` | 74 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:184-195, 184-196` | v6_backward.register_fake preserves non-contiguous strides via empty_like while real op returns contiguous |
| `CL-06` | 71 | `B5` | `src/ace_kernels/kernels/cache.py:18-43, 25-43` | lru_cache(maxsize=1) causes CUDA-graph use-after-free, multi-stream eviction hazards, and sync thrashing |
| `CL-07` | 67 | `UNMATCHED` | `src/ace_kernels/compound.py:74-83, 74-84` | compound_torch rounds fp16/bf16 upsampled logits even when round_input=False |
| `CL-08` | 55 | `O6` | `src/ace_kernels/kernels/epilogue.py:106-121, 106-124` | Single-block un-tiled [RP, KP] epilogue overflows registers/compiler limits for large B * C and recompiles per batch size |
| `CL-09` | 49 | `O3` | `src/ace_kernels/kernels/soft_hist.py:160-169, 166-169` | Out-of-bounds read on repl_ptr when p > 1 + EPS32 (or p == 1 + EPS32 with RIGHT=True) |
| `CL-10` | 43 | `O5` | `src/ace_kernels/compound.py:237-243, 237-269` | Missing batch/device/fused validation and C==1 activation divergence in CompoundLoss |
| `CL-11` | 31 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:43-55, 43-58` | Missing input/target shape and device validation in v6_triton._forward allows OOB GPU reads |
| `CL-12` | 21 | `UNMATCHED` | `src/ace_kernels/kernels/epilogue.py:51-55, 51-57` | empty_weight=0 yields a NaN loss from 0/0 bins |
| `CL-13` | 21 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:198-213, 198-214` | _op_backward crashes when grad_loss is None despite set_materialize_grads(False) |
| `CL-14` | 17 | `UNMATCHED` | `src/ace_kernels/registry.py:78-100, 78-83` | Default impl 'reference' is never registered: ace_loss() with defaults raises KeyError |
| `CL-15` | 14 | `O7` | `src/ace_kernels/kernels/soft_bwd.py:57-99, 61-64` | _soft_bwd_kernel unconditionally runs softmax_stats for non-softmax activations and double-loads/double-exps x for softmax |
| `CL-16` | 13 | `UNMATCHED` | `src/ace_kernels/compound.py:261-263, 261-265` | No batch-size check between logits and labels before the fused kernels |
| `CL-17` | 11 | `UNMATCHED` | `src/ace_kernels/compound.py:82-91, 82-94` | CompoundLoss fused and PyTorch paths diverge mathematically when C == 1 |
| `CL-18` | 9 | `UNMATCHED` | `src/ace_kernels/compound.py:182-199, 182-232` | compound_backward / compound_grad does not cast grad_output (and derived g, dice, ce) to float32 |
| `CL-19` | 7 | `UNMATCHED` | `src/ace_kernels/kernels/soft_bwd.py:1-11, 9-10` | Docstring says the backward bins the same torch.softmax output as the forward |
| `CL-20` | 7 | `UNMATCHED` | `src/ace_kernels/compound.py:218-231, 222-231` | _op_backward crashes when grad_loss is None after ctx.set_materialize_grads(False) |
| `CL-21` | 6 | `UNMATCHED` | `src/ace_kernels/common.py:17-25` | Boundary tables inherit process default dtype instead of using specified fp32 |
| `CL-22` | 5 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:82-213, 82-82` | Non-contiguous `grad_output` crashes `.view()` for `reduction='none'`, and `grad_loss=None` crashes `_op_backward` |
| `CL-23` | 5 | `UNMATCHED` | `src/ace_kernels/kernels/act.py:38-50, 38-62` | Untiled full-channel `[CP, BLOCK]` register materialization fails to compile for LLM vocabulary sizes |
| `CL-24` | 5 | `UNMATCHED` | `src/ace_kernels/kernels/act.py:53-62` | Mixed-precision activation changes hard bins by preprocessing in a different dtype |
| `CL-25` | 5 | `UNMATCHED` | `src/ace_kernels/kernels/hard_bwd.py:67-85` | Hard-bin overflow is discarded in forward but gathered in backward |
| `CL-26` | 4 | `UNMATCHED` | `src/ace_kernels/compound.py:261-264, 261-266` | C=1 is accepted but the fused and PyTorch paths compute different losses |
| `CL-27` | 4 | `UNMATCHED` | `src/ace_kernels/impls/v5_triton.py:25-32` | v5/v6 fused paths never check target batch or spatial size against the logits |
| `CL-28` | 4 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:264-269` | Custom kernels silently bypass PyTorch's deterministic-algorithms setting |
| `CL-29` | 3 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:123-129, 128-138` | torch.compiler.assume_constant_result drops TorchDynamo guards on config, silently reusing stale configs |
| `CL-30` | 3 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:135-138` | `torch.compiler.assume_constant_result` silently freezes config across calls in `torch.compile` |
| `CL-31` | 3 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:303-306, 303-330` | Triton launch device can differ from tensor device |
| `CL-32` | 3 | `UNMATCHED` | `src/ace_kernels/kernels/soft_hist.py:83-88` | Incomplete @triton.autotune cache keys omit kernel-structure constexpr flags |
| `CL-33` | 2 | `UNMATCHED` | `src/ace_kernels/compound.py:117-140` | Compound forward does not validate the label buffer against its launch geometry |
| `CL-34` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/cache.py:18-43` | device_cache caches CUDA-graph private-pool tensors on cache miss during active stream capture |
| `CL-35` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/soft_hist.py:130-134, 133-133` | Triton compilation error for integer/bool targets when `USE_LABELS=False` (including all `C == 1` binary inputs) |
| `CL-36` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/soft_hist.py:237-261, 237-268` | Accepted bin counts can make every histogram autotune candidate illegal |
| `CL-37` | 2 | `UNMATCHED` | `src/ace_kernels/compound.py:106-114, 106-115` | torch.compiler.assume_constant_result on config JSON serialization silently reuses stale config across calls in torch.compile |
| `CL-38` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/bins.py:91-94, 91-95` | Cached bin tables inherit torch.get_default_dtype() instead of forcing float32 |
| `CL-39` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:160-170` | CE label-logit extraction via y*x yields NaN for -inf logits in non-label channels |
| `CL-40` | 2 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:168-170, 169-169` | Catastrophic floating-point cancellation in CE loss (m + tl.log(s) - x_label) and approximate log under PRECISE=True |
| `CL-41` | 1 | `B2,O2` | `src/ace_kernels/kernels/epilogue.py:68-75` | NaN logits can produce a finite, even zero, soft ACE loss |
| `CL-42` | 1 | `B4,B5` | `src/ace_kernels/kernels/cache.py:18-43` | maxsize=1 cache thrashes across bin counts or devices, forcing a thread spawn and stream sync per call |
| `CL-43` | 1 | `UNMATCHED` | `src/ace_kernels/compound.py:130-147` | Raw Triton launches do not establish the tensor's CUDA device and stream |
| `CL-44` | 1 | `UNMATCHED` | `src/ace_kernels/compound.py:142-149` | A zero-weight component can still poison the compound loss with NaN |
| `CL-45` | 1 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:7-9` | Stale cross-references in documentation and registry metadata |
| `CL-46` | 1 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:168-182` | v6_backward custom op returns a view of an internal 3D buffer for 4D/5D fp32/fp16/bf16 inputs |
| `CL-47` | 1 | `UNMATCHED` | `src/ace_kernels/impls/v6_triton.py:219-233` | Fused low-precision activation can change hard-bin loss substantially |
| `CL-48` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/bins.py:35-47` | The terminal insertion index is used as an in-range bin or table address |
| `CL-49` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/bins.py:50-59` | Three-way fp16 splitting does not preserve small fp32 probabilities |
| `CL-50` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:114-118` | Concurrent host calls can race in shared autotune state and reset hooks |
| `CL-51` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:159-179` | Single-channel compound ACE uses different activation semantics than its fallback |
| `CL-52` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:259-269` | Rounded interpolation is missing the cast in its backward |
| `CL-53` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:297-330` | Raw Triton launch does not select the tensor's CUDA device |
| `CL-54` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/compound.py:360-364` | Missing `.float()` casts on `ce`, `g`, `dice`, `coef`, `d` in `compound_grad` causes underflow or `atomic_add` dtype failure for non-fp32 `grad_output` |
| `CL-55` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/hard_bwd.py:9-11` | Docstring says backward probabilities come from torch.softmax |
| `CL-56` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/soft_bwd.py:29-29` | Autotune cache key omits constexpr dispatch flags, causing collisions across distinct kernel variants |
| `CL-57` | 1 | `UNMATCHED` | `src/ace_kernels/kernels/soft_hist.py:154-157` | Raw floating-point atomics bypass PyTorch's deterministic-algorithms policy |

## Cluster Details (For Blind Source-Code Verification)

### `CL-01` (`GT:B1`, n=103)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (159-170, 160-170, 163-170, 167-170, 168-168)
- **Titles:** Cross-entropy forward subtracts probability p instead of logit x | Cross-entropy uses softmax probability instead of logit for x_label | CE sum uses the label probability instead of the label logit
- **Root cause:** Line 168 computes x_label = tl.sum(y * p, axis=0) using post-softmax probability p instead of the pre-softmax logit x, whereas CE = logsumexp(x) - x_label = m + log(s) - sum_c(y_c * x_c). This produces completely wrong, non-shift-invariant (and potentially negative) CE values that contradict _compound_bwd_kernel (which emits the true CE gradient ce * (p - y)). Additionally, computing (m + tl.log(s)) - x_label loses precision for large logit offsets compared to (m - x_label) + tl.log(s).
- **Proof/repro:** Let C=2, logits x=[10.0, 0.0], label=0. True CE = 10 + log(1 + exp(-10)) - 10 = 4.54e-5. Line 168 computes p_0 = 0.999955, x_label = 0.999955, ce = 10 + 4.54e-5 - 0.999955 = 9.0001. For x=[-10.0, -20.0], label=0, ce = -10 + 4.54e-5 - 0.999955 = -11.0 (negative cross-entropy).

### `CL-02` (`GT:B2`, n=96)
- **File / Lines:** `src/ace_kernels/kernels/epilogue.py` (67-73, 67-74, 67-80, 67-81, 68-73)
- **Titles:** Reduction Jacobian jac is not masked by class presence when ignore_empty_classes=True | Epilogue jacobian omits class-presence mask, causing spurious ACE gradients for absent classes | Reduction jacobian omits the class-presence mask: ACE gradient flows for absent classes
- **Root cause:** When IGNORE_EMPTY is True (default for ACEConfig and CompoundConfig), line 70 masks f = f * present so absent classes (sum_y == 0) contribute 0 to the forward loss. However, line 71 sets scale = cls_w without multiplying by present (identical to the else branch). Because absent classes still have positive predicted probabilities, their non-empty bins have d = mean_p > 0 and coef > 0, so v6_triton, v6_precise, and CompoundLoss backpropagate spurious non-zero gradients for absent classes (and corrupt present-class gradients via softmax coupling).
- **Proof/repro:** Set B=1, C=3, all target labels=0 (classes 1 and 2 absent), ignore_empty_classes=True, reduction='mean'. For class 1, present=0.0 so forward f[0,1]=0.0 and true df_loss/df[0,1]=0.0 (verified in v2_autograd._reduction_jacobian). _epilogue_kernel writes jac[0,1] = 1.0 / 3.0, causing backward kernels to compute non-zero gp = coef * (1/3) for class 1.

### `CL-03` (`GT:B3`, n=96)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (43-56, 45-56, 47-56, 50-56, 51-52)
- **Titles:** Off-by-one upper clamp x1 = min(x0 + 1, w) causes OOB memory reads and atomic_add writes | Off-by-one in bilinear x1 clamp allows OOB reads and atomic writes | Right bilinear tap clamped to w instead of w-1: wrong interpolation and out-of-bounds read/atomic write
- **Root cause:** Line 52 clamps x1 to w instead of w - 1 (unlike y1 = tl.minimum(y0 + 1, h - 1) on line 51). On every upsampling call (w < W), rightmost columns have sx > w - 1, giving x0 = w - 1, lx > 0, and x1 = w. Thus i01 = y0 * w + w wraps into column 0 of the next row, and at bottom-right pixels (y0 = h - 1), i11 = h * w = LOW indexes into pixel (0, 0) of channel c + 1 and, for (b = B - 1, c = C - 1), reads past x_ptr in _logit_tile and executes an out-of-bounds tl.atomic_add past dx_ptr in _compound_bwd_kernel line 269.
- **Proof/repro:** For h=4, w=4, H=8, W=8 (scale_h=scale_w=0.5), pixel (oy=7, ox=7): sy=sx=0.5*7.5-0.5=3.25 -> y0=x0=3, ly=lx=0.25, y1=min(4,3)=3, x1=min(4,4)=4. Then i11 = 3*4 + 4 = 16 = LOW with weight ly*lx = 0.0625. For b=B-1, c=C-1, plane + i11 = B*C*LOW, which is out of bounds of both x_ptr and dx_ptr.

### `CL-04` (`SITE:kernels:int32_offset_overflow`, n=78)
- **File / Lines:** `src/ace_kernels/kernels/soft_bwd.py` (112-125, 112-157, 123-125, 146-155, 146-158)
- **Titles:** 32-bit signed integer overflow in global pointer offset arithmetic for B * C * N >= 2^31 | 32-bit signed integer overflow in GPU pointer offset arithmetic when B * C * N >= 2^31 | int32 plane-offset arithmetic overflows for B*C*N >= 2^31
- **Root cause:** tl.program_id(1), tl.arange(0, CP), offs, and scalar N/C/LOW arguments are 32-bit signed integers in Triton. Pointer offset expressions such as b * C * N + chan[:, None] * N + offs[None, :] (soft_bwd.py:60), (b * C + chan)[:, None] * N (act.py:44), (b * C + c) * N (soft_hist.py:124), and ((b * C + chan) * LOW) (kernels/compound.py:155, 233) overflow signed int32 whenever total elements B * C * N >= 2^31 (only 4 GiB in fp16, realistic for 3D 256^3 medical volumes explicitly targeted by this package), wrapping negative and reading/writing invalid GPU addresses.
- **Proof/repro:** For a 3D fp16 tensor of shape (B=16, C=16, 256, 256, 256) (8 GiB, N=16,777,216), at b=8: b * C * N = 8 * 16 * 16,777,216 = 2,147,483,648 = 2^31, which overflows signed int32 to -2,147,483,648.

### `CL-05` (`SITE:v6_triton.py:184-195:fake_bwd_strides`, n=74)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (184-195, 184-196, 195-195)
- **Titles:** v6_backward.register_fake preserves non-contiguous strides via empty_like while real op returns contiguous | v6_backward fake impl preserves non-contiguous input strides while runtime kernel always returns contiguous tensor | Fake backward output preserves input strides; the real op returns a contiguous tensor
- **Root cause:** Real v6_backward calls _backward, which converts input to contiguous [B, C, N] via as_kernel_input, allocates contiguous dx, and returns dx.view(input.shape).to(input.dtype) (always row-major contiguous). However, @v6_backward.register_fake returns torch.empty_like(input), which copies non-contiguous strides (such as torch.channels_last or transposed views). Under torch.compile / Inductor or torch.library.opcheck, this fake-vs-real stride mismatch causes compilation assertions or silent gradient corruption (compare compound.py:215 which explicitly uses input.new_empty(input.shape)).
- **Proof/repro:** Pass a channels_last tensor input = torch.randn(2, 4, 16, 16, device='cuda', requires_grad=True).to(memory_format=torch.channels_last) to torch.library.opcheck or torch.compile(v6_precise). Fake v6_backward outputs strides (1024, 1, 64, 4), while real v6_backward outputs contiguous strides (1024, 256, 16, 1).

### `CL-06` (`GT:B5`, n=71)
- **File / Lines:** `src/ace_kernels/kernels/cache.py` (18-43, 25-43, 28-43, 36-43, 43-43)
- **Titles:** lru_cache(maxsize=1) causes CUDA-graph use-after-free, multi-stream eviction hazards, and sync thrashing | maxsize=1 cache thrashes on alternating keys: per-call thread spawn and stream synchronize, breaking CUDA-graph capture | lru_cache(maxsize=1) thrashes across devices or bin counts, causing a thread spawn and stream sync on every call
- **Root cause:** device_cache backs edge_table(num_bins, device), soft_tables(num_bins, device), and _class_weight_tensor(tuple(weights), device) with functools.lru_cache(maxsize=1). Whenever more than one GPU, num_bins, or channel count/weight tuple is used (e.g., two losses in one training step), every call misses and evicts the prior cached tensor. Under CUDA graph capture, the evicted tensor's Python refcount drops to 0 and its GPU memory is freed/reused while the recorded graph still holds its raw pointer (use-after-free on replay). In eager mode, each miss spawns an OS thread, allocates on that thread's 
- **Proof/repro:** Run two v6_precise losses with C=4 and C=5 inside one torch.compile(mode='reduce-overhead') step. Call 1 caches _class_weight_tensor((1.0,)*4, cuda:0) and records its pointer in the CUDA graph; Call 2 caches (1.0,)*5, evicting and freeing Call 1's tensor. Replaying the graph reads freed memory. In eager mode, alternating calls trigger 100% miss rate with OS thread creation and full stream sync eve

### `CL-07` (`SITE:compound.py:78-83:round_input_noop`, n=67)
- **File / Lines:** `src/ace_kernels/compound.py` (74-83, 74-84, 74-86, 77-83, 77-91)
- **Titles:** compound_torch rounds fp16/bf16 upsampled logits even when round_input=False | compound_torch ignores config.round_input=False for fp16/bf16 upsampling because F.interpolate runs before .float() | round_input=False has no effect in the PyTorch path: half logits are always rounded after upsampling
- **Root cause:** Line 79 calls up = upsampled(input, size) directly on the half-precision input tensor, so F.interpolate already outputs input.dtype (fp16/bf16) rounded values. Line 80-81 (if config.round_input: up = up.to(input.dtype)) is therefore a complete no-op, and x = up.float() widens already-rounded logits. In contrast, _logit_tile in kernels/compound.py:93-97 interpolates in fp32 and only rounds when ROUND=True, causing compound_torch (fallback and test reference) to diverge from the fused kernel for half-precision upsampling with default round_input=False.
- **Proof/repro:** With fp16 input of shape (1, 4, 8, 8) containing logits ~475 (fp16 ULP=0.25), target (1, 1, 16, 16), and CompoundConfig(round_input=False), F.interpolate(input, ...) produces fp16 values rounded to 0.25 steps before .float(), whereas _logit_tile computes bilinear interpolation in fp32 without rounding.

### `CL-08` (`GT:O6`, n=55)
- **File / Lines:** `src/ace_kernels/kernels/epilogue.py` (106-121, 106-124, 106-125, 38-125, 43-125)
- **Titles:** Single-block un-tiled [RP, KP] epilogue overflows registers/compiler limits for large B * C and recompiles per batch size | Single-CTA _epilogue_kernel materializes full [RP, KP] tensor in one block, failing or severely spilling for large B * C' | Single-CTA epilogue materializes [next_pow2(B*C'), next_pow2(K)] tiles: compile failure or heavy spills for many rows
- **Root cause:** _epilogue_kernel launches a single thread block (1,) that materializes full [RP, KP] 2D tiles (RP = next_power_of_2(B * CL), KP = next_power_of_2(K)) simultaneously for weight, sum_p, sum_y, d, coef, and masks. For large multi-class segmentation (e.g., ADE20K C=150, B=32, K=32 -> RP=8192, KP=32 -> 262,144 elements per array across 128 threads), register demand exceeds hardware/Triton limits, causing compilation failure or catastrophic local-memory spilling. Moreover, RP is a tl.constexpr, triggering JIT recompilation on every new batch size power-of-2.
- **Proof/repro:** Invoke epilogue_triton with hist of shape (3, 32, 150, 32): R=4800 -> RP=8192, KP=32 -> 262,144 float32 entries per live tensor (>12,000 values/thread across 4 warps vs 255 GPU registers/thread).

### `CL-09` (`GT:O3`, n=49)
- **File / Lines:** `src/ace_kernels/kernels/soft_hist.py` (160-169, 166-169, 54-80, 62-77, 63-76)
- **Titles:** Out-of-bounds read on repl_ptr when p > 1 + EPS32 (or p == 1 + EPS32 with RIGHT=True) | Out-of-bounds GPU read at repl_ptr[2 * K + 2] when p > 1.0 + EPS32 (or p == 1.0 + EPS32 with right=True) | Out-of-bounds read of repl table for p > 1+eps (activation 'none')
- **Root cause:** repl has length 2 * K + 2 (valid indices 0 .. 2*K + 1). Under activation='none' (supported by ACEConfig), any value p > 1.0 + EPS32 (or p == 1.0 + EPS32 when RIGHT=True, or +inf) yields h = 2 * K from both sorted_count and the compare loop. Line 76 then executes tl.load(repl_ptr + h + 2) = tl.load(repl_ptr + 2 * K + 2), reading past the end of the repl buffer without a mask.
- **Proof/repro:** Call v6_triton with ACEConfig(binning='soft', activation='none', num_bins=4) and input = torch.tensor([[[1.05]]], device='cuda'). half[1:] has 8 elements ending at 1.0 + EPS32, so sorted_count returns h = 8. repl has length 10 (indices 0..9), and repl_ptr + h + 2 reads index 10 (out of bounds).

### `CL-10` (`GT:O5`, n=43)
- **File / Lines:** `src/ace_kernels/compound.py` (237-243, 237-269, 237-270, 261-269, 261-270)
- **Titles:** Missing batch/device/fused validation and C==1 activation divergence in CompoundLoss | CompoundLoss missing target device/batch validation and C == 1 semantic mismatch between fused and torch paths | Missing batch, device, C==1, and impl='fused' capability checks in CompoundLoss.forward
- **Root cause:** CompoundLoss.forward checks only 4D shapes and target.shape[1] == 1: (1) it never checks target.shape[0] == input.shape[0], allowing OOB GPU reads in _compound_fwd_kernel when target has a smaller batch; (2) fused_supported(input) omits target.is_cuda / device matching; (3) impl='fused' bypasses fused_supported(input) completely, launching Triton on CPU or float64 inputs; (4) for C == 1, compound_torch calls v2_recompute which skips softmax in common.activate (passing raw logits to soft_assign and risking IndexError), whereas _compound_fwd_kernel unconditionally runs _softmax_tile (p = 1.0).
- **Proof/repro:** (a) CompoundLoss()(torch.randn(4, 3, 8, 8, device='cuda'), torch.zeros(2, 1, 8, 8, device='cuda', dtype=torch.long)) passes validation and reads OOB labels for b=2,3. (b) CompoundLoss(impl='fused')(torch.randn(1, 3, 8, 8), torch.zeros(1, 1, 8, 8, dtype=torch.long)) on CPU invokes Triton on host tensors. (c) For C=1 logits [[[[5.0]]]], compound_torch raises IndexError in soft_assign while fused com

### `CL-11` (`SITE:v6_triton.py:43-58:missing_input_validation`, n=31)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (43-55, 43-58, 43-65, 47-58, 52-53)
- **Titles:** Missing input/target shape and device validation in v6_triton._forward allows OOB GPU reads | v6_triton _forward does not validate target device, batch size, or spatial size before launching Triton kernels | Missing target spatial-size check and non-float one-hot/C==1 target Triton type error in v6_triton
- **Root cause:** Unlike common.prepare, v6_triton._forward (via as_kernel_input and _kernel_target) never validates input.dim() >= 3, target.device == input.device, target.shape[0] == input.shape[0], or that target's spatial element count equals input's N (and channel count when to_onehot_y=False). If target has fewer elements than input, _soft_hist_kernel / _hard_hist_kernel silently read past the end of target's GPU allocation.
- **Proof/repro:** Call v6_precise(torch.randn(2, 4, 8, 8, device='cuda'), torch.zeros(2, 1, 4, 4, device='cuda', dtype=torch.long), ACEConfig(to_onehot_y=True)). _kernel_target produces shape (2, 16) while x has shape (2, 4, 64); _soft_hist_kernel reads labels_ptr + b * 64 + offs up to index 127 (96 elements out of bounds).

### `CL-12` (`SITE:kernels/epilogue.py:51-57:empty_weight_zero_nan`, n=21)
- **File / Lines:** `src/ace_kernels/kernels/epilogue.py` (51-55, 51-57, 51-60, 51-63, 51-64)
- **Titles:** empty_weight=0 yields a NaN loss from 0/0 bins | empty_weight=0 turns zero-weight soft bins into NaN loss | empty_weight=0 yields NaN loss: zero-weight bins are treated as non-empty
- **Root cause:** weight >= 0 marks zero-weight bins as filled, and their 0/0 means enter the tl.sum. The PyTorch path skips those NaNs through nanmean.
- **Proof/repro:** ACEConfig and CompoundConfig allow empty_weight=0.0. Any bin with no mass gives d = NaN, so err, f and the loss are NaN. v2_recompute returns a finite value for the same input.

### `CL-13` (`SITE:v6_triton.py:202-213:grad_loss_none`, n=21)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (198-213, 198-214, 198-216, 202-213, 202-214)
- **Titles:** _op_backward crashes when grad_loss is None despite set_materialize_grads(False) | Unhandled grad_loss is None after ctx.set_materialize_grads(False) crashes custom-op backward | `_op_backward` crashes on `grad_loss is None` despite setting `ctx.set_materialize_grads(False)`
- **Root cause:** _setup_context calls ctx.set_materialize_grads(False) in both v6_triton.py:202 and compound.py:222. Under set_materialize_grads(False), PyTorch autograd may pass grad_loss=None (e.g., if loss is unused in the differentiated scalar while another output is touched, or via torch.autograd.grad). Neither _op_backward guards against grad_loss is None (or not ctx.needs_input_grad[0]), passing None directly to v6_backward / compound_backward and raising TypeError.
- **Proof/repro:** Call loss, coef, d, jac = v6_forward(x, y, config_arg(cfg), True) with x.requires_grad=True, then torch.autograd.grad(coef.sum(), x, allow_unused=True): autograd invokes _op_backward with grad_loss=None, crashing in v6_backward dispatch.

### `CL-14` (`OTHER:src/ace_kernels/registry.py:70-79`, n=17)
- **File / Lines:** `src/ace_kernels/registry.py` (78-100, 78-83, 78-94, 78-95, 78-99)
- **Titles:** Default impl 'reference' is never registered: ace_loss() with defaults raises KeyError | Default impl 'reference' is not registered by the package | Public ace_loss default impl='reference' is not registered by this package
- **Root cause:** impls/__init__ registers only v2_*, v5_triton and v6_*. No module in the package registers 'reference'. kernels/__init__.TRITON_IMPLS also lists v3_triton and v4_triton, which no longer exist.
- **Proof/repro:** import ace_kernels; ace_kernels.ace_loss(x, y) raises KeyError: unknown implementation 'reference'.

### `CL-15` (`GT:O7`, n=14)
- **File / Lines:** `src/ace_kernels/kernels/soft_bwd.py` (57-99, 61-64, 61-65)
- **Titles:** _soft_bwd_kernel unconditionally runs softmax_stats for non-softmax activations and double-loads/double-exps x for softmax | _soft_bwd_kernel unconditionally runs softmax_stats when FROM_LOGITS=True (even for sigmoid/none) and reloads x + recomputes exp for softmax | Unconditional softmax_stats in _soft_bwd_kernel wastes full load+exp for sigmoid/none and double-loads/double-exps for softmax
- **Root cause:** Inside if FROM_LOGITS:, line 62 unconditionally calls softmax_stats(x_ptr, b, offs, valid, N, C, CP, PRECISE) even when ACT == ACT_SIGMOID or ACT == ACT_NONE (whose activate_tl discards m and s), wasting an entire [CP, BLOCK] global load, max, exp_tl (libdevice expf when PRECISE=True), and sum. Even when ACT == ACT_SOFTMAX, softmax_stats loads x and computes exp_tl(x - m), discards both, and lines 63-64 reload x from memory and recompute exp_tl(x - m) a second time (the same defect appears in hard_bwd.py:60-63).
- **Proof/repro:** Inspect lines 61-64: with FROM_LOGITS=True and ACT=2 (sigmoid), softmax_stats emits a full [CP, BLOCK] load + exp + reduction whose m, s outputs are unused by activate_tl; with ACT=1 (softmax), both tl.load(x_ptr + ...) and exp_tl(x - m) execute twice on the identical [CP, BLOCK] tile.

### `CL-16` (`SITE:compound.py:237-270:input_validation_and_c1`, n=13)
- **File / Lines:** `src/ace_kernels/compound.py` (261-263, 261-265, 261-269, 261-270)
- **Titles:** No batch-size check between logits and labels before the fused kernels | No batch-size check: fused kernels read labels out of bounds | Batch size of labels is never checked against the logits
- **Root cause:** Only dims and target.shape[1]==1 are validated. The kernels index labels_ptr + b*N for b < input.shape[0].
- **Proof/repro:** input [4,C,h,w], target [2,1,H,W]: programs with b=2,3 read labels beyond the [2,N] buffer (out-of-bounds or garbage), while compound_torch would raise a shape error.

### `CL-17` (`OTHER:src/ace_kernels/compound.py:80-89`, n=11)
- **File / Lines:** `src/ace_kernels/compound.py` (82-91, 82-94, 83-83, 84-91, 84-93)
- **Titles:** CompoundLoss fused and PyTorch paths diverge mathematically when C == 1 | Single-channel (C == 1) divergence between compound_torch and compound_forward, plus missing input/target validation | float64 logits are downcast to float32 in the reference path
- **Root cause:** For single-channel inputs (C == 1), compound_torch delegates ACE to v2_recompute with config.ace() (activation='softmax', to_onehot_y=True). In common.py:88-90 and 110, softmax and to_onehot_y are explicitly disabled when C == 1, so ACE uses raw logits x as probabilities and raw target as ground truth. Conversely, _compound_fwd_kernel always applies softmax (p=1.0) and y=(label==0), producing completely different ACE values and gradients.
- **Proof/repro:** Pass x = torch.full((1, 1, 4, 4), 0.25, device='cuda'), target = torch.zeros((1, 1, 4, 4), device='cuda', dtype=torch.long) to CompoundLoss(impl='torch') vs CompoundLoss(impl='fused'). Fused ACE sees p=1.0, y=1.0 -> ACE=0.0; compound_torch sees p=0.25, y=0.0 -> ACE=0.25.

### `CL-18` (`SITE:compound.py:182-199:grad_output_dtype`, n=9)
- **File / Lines:** `src/ace_kernels/compound.py` (182-199, 182-232, 183-199, 184-185, 184-195)
- **Titles:** compound_backward / compound_grad does not cast grad_output (and derived g, dice, ce) to float32 | CE gradient scale in `compound_backward` preserves `grad_output.dtype`, risking fp16 underflow or fp64 JIT specialization | ce scale in compound_backward stays in grad_output.dtype, causing fp16 underflow to zero or fp64 promotion
- **Root cause:** Unlike soft_bwd.py:145-147 which casts coef, d, and g to float32, compound_backward and compound_grad leave grad_output, g, dice * grad_output, and ce in grad_output's dtype. A float64 grad_output promotes dx to float64 in _compound_bwd_kernel, failing Triton compilation on float32 tl.atomic_add; a float16 grad_output causes ce = grad_output * (ce_weight / (B * H * W)) to underflow to subnormals/zero at 512x512+ resolutions.
- **Proof/repro:** Calling loss.backward(torch.ones((), device='cuda', dtype=torch.float64)) on CompoundLoss with upsampling makes ce/g/dice float64 -> dx float64 -> tl.atomic_add(float32*, float64) compilation failure. Calling with float16 grad_output for B=4, H=W=512 yields ce_scale = 0.33 / 1,048,576 ≈ 3.15e-7, losing almost all precision in fp16 (min normal 6.1e-5).

### `CL-19` (`OTHER:src/ace_kernels/kernels/soft_bwd.py:0-9`, n=7)
- **File / Lines:** `src/ace_kernels/kernels/soft_bwd.py` (1-11, 9-10, 9-11, 9-40)
- **Titles:** Docstring says the backward bins the same torch.softmax output as the forward | Stale docs: backward claims to use torch.softmax output; v6 docs reference a nonexistent module.py | Stale docstrings claim the backward bins torch.softmax output
- **Root cause:** Stale text. The fused paths recompute softmax in-kernel (act.py) from logits in both passes. The dx_ptr comment also says float32 although the output takes the input dtype.
- **Proof/repro:** With from_logits=True the kernel calls softmax_stats/activate_tl; dx = torch.empty_like(probs) is fp16 or bf16 for such logits.

### `CL-20` (`SITE:compound.py:218-231:grad_loss_none`, n=7)
- **File / Lines:** `src/ace_kernels/compound.py` (218-231, 222-231, 226-231)
- **Titles:** _op_backward crashes when grad_loss is None after ctx.set_materialize_grads(False) | `_op_backward` crashes on `grad_loss is None` despite `ctx.set_materialize_grads(False)` | Unchecked grad_loss=None crashes custom_op backward when set_materialize_grads(False) is set
- **Root cause:** Both compound.py:_setup_context and v6_triton.py:_setup_context call ctx.set_materialize_grads(False), so PyTorch may pass grad_loss=None if the loss output is unused in the differentiated expression. _op_backward passes grad_loss unconditionally into compound_backward / v6_backward, whose custom_op schemas require a Tensor.
- **Proof/repro:** With loss = CompoundLoss()(x, target) and total = 0.0 * loss + x.sum(), or torch.autograd.grad(other_out, x) when loss is in the graph with unused gradient, PyTorch calls _op_backward(ctx, None, None, ...), crashing with TypeError in custom_op dispatch.

### `CL-21` (`OTHER:src/ace_kernels/common.py:10-19`, n=6)
- **File / Lines:** `src/ace_kernels/common.py` (17-25)
- **Titles:** Boundary tables inherit process default dtype instead of using specified fp32 | Edge-table dtype depends on global defaults and cache history | Bin tables use the process default dtype instead of the specified float32
- **Root cause:** Both linspace calls omit dtype. Torch binning casts the resulting table to p.dtype, while Triton caches and reads the table as constructed. This can change strict bin comparisons even though both paths nominally use the same boundaries.
- **Proof/repro:** With default dtype float64 and K=5, the first hard edge (1+2^-23)/5 rounds down to fp32. For fp32 p equal to that rounded value and right=True, PyTorch counts the first edge after casting it to fp32. The Triton comparison against the cached fp64 edge does not.

### `CL-22` (`OTHER:src/ace_kernels/impls/v6_triton.py:80-89`, n=5)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (82-213, 82-82)
- **Titles:** Non-contiguous `grad_output` crashes `.view()` for `reduction='none'`, and `grad_loss=None` crashes `_op_backward` | grad_output.view(jac.shape) crashes on non-contiguous grad_output when reduction='none' | grad_output.view(jac.shape) raises RuntimeError on non-contiguous grad_output when reduction='none'
- **Root cause:** Line 82 calls `grad_output.view(jac.shape)` when `reduction='none'`, which raises `RuntimeError` if `grad_output` is non-contiguous (e.g., expanded/broadcast or sliced). Additionally, both `v6_triton.py:202` and `compound.py:222` call `ctx.set_materialize_grads(False)` without guarding `if grad_loss is None:` in `_op_backward`, causing `TypeError` when a required `Tensor` arg of `v6_backward`/`compound_backward` receives `None`.
- **Proof/repro:** 1) `loss = ace_loss(x, y, ACEConfig(reduction='none'), impl='v6_precise'); loss.backward(torch.ones(1, 1, 1, 1, device='cuda').expand_as(loss))` raises `RuntimeError: view size is not compatible with input tensor's size and stride`. 2) Calling autograd when `grad_loss` is `None` (e.g., under `torch.library.opcheck` or multi-output graph where loss is unused) passes `None` to `v6_backward` and rais

### `CL-23` (`OTHER:src/ace_kernels/kernels/act.py:30-39`, n=5)
- **File / Lines:** `src/ace_kernels/kernels/act.py` (38-50, 38-62, 39-50, 39-66)
- **Titles:** Untiled full-channel `[CP, BLOCK]` register materialization fails to compile for LLM vocabulary sizes | Unbounded [CP, BLOCK] channel tile crashes or spills severely for large C (LLM vocabularies) | Full-channel tiles cannot compile for common vocabulary widths
- **Root cause:** `softmax_stats` (`act.py:41-47`), `_soft_bwd_kernel` (`soft_bwd.py:57-66`), `_hard_bwd_kernel` (`hard_bwd.py:56-65`), and `_compound_fwd_kernel`/`_compound_bwd_kernel` (`kernels/compound.py:149-159,227-237`) allocate full `[CP, BLOCK]` register tiles where `CP = channel_pow2(C)` and `BLOCK >= 128`. Without tiling over `C` (online softmax), large `C` exceeds Triton's tensor element limit and SM register capacity.
- **Proof/repro:** For frontier LLM pretraining with vocabulary `C = 32768` (or `128256`) and minimum `BLOCK = 128`, `CP * BLOCK = 4,194,304` (or `16,777,216`) elements per tensor (>16–64 MiB for `x` alone, and >10 simultaneous `[CP, BLOCK]` tensors in `_soft_bwd_kernel`), exceeding `TRITON_MAX_TENSOR_NUMEL` (1,048,576) and crashing Triton compilation. Even for `C = 256, BLOCK = 128`, `CP * BLOCK = 32,768` fp32 elem

### `CL-24` (`OTHER:src/ace_kernels/kernels/act.py:50-59`, n=5)
- **File / Lines:** `src/ace_kernels/kernels/act.py` (53-62)
- **Titles:** Mixed-precision activation changes hard bins by preprocessing in a different dtype | FP16/BF16 standalone ACE bins FP32 probabilities instead of the reference's rounded activations | Standalone fused half-precision ACE changes bin membership relative to the reference
- **Root cause:** Outside autocast, common.activate returns native-dtype softmax or sigmoid and prepare then promotes it. Fused v6 bins unrounded float32 probabilities. Selecting libdevice exp does not recover the reference preprocessing contract.
- **Proof/repro:** Use half logits for two voxels: class 0 logits (+2^-12,-2^-12), class 1 logits (0,0), with labels (0,1), K=2, and right=False. Reference half softmax rounds all outputs to 0.5, giving one populated bin per class and zero loss. Fused float32 puts each class's larger value above the first edge and produces loss near 0.5.

### `CL-25` (`OTHER:src/ace_kernels/kernels/hard_bwd.py:60-69`, n=5)
- **File / Lines:** `src/ace_kernels/kernels/hard_bwd.py` (67-85)
- **Titles:** Hard-bin overflow is discarded in forward but gathered in backward | An upper-overflow hard bin becomes an out-of-range backward load | Hard-bin overflow gathers a coefficient from the next row
- **Root cause:** The bin count can equal K. Forward's comparison against bins 0 through K-1 discards such contributions, while backward gathers coefficient K without bounding it. The PyTorch hard scatter also assumes an index below K.
- **Proof/repro:** For K=2, `activation='none'`, and p=1.01, both direct and scan indexing return 2. For any coefficient row except the last this reads the next row's first coefficient; for the last row it reads past the coefficient tensor. `hard_hist.py:97–124` does not accumulate this voxel into either bin.

### `CL-26` (`OTHER:src/ace_kernels/compound.py:260-269`, n=4)
- **File / Lines:** `src/ace_kernels/compound.py` (261-264, 261-266, 262-263, 262-266)
- **Titles:** C=1 is accepted but the fused and PyTorch paths compute different losses | C=1 is accepted but the two paths compute different losses | Single-channel input gives different ACE in the torch and fused paths
- **Root cause:** The fused kernel always applies softmax, so p=1, and uses y = (label == 0). The ACE term in compound_torch goes through prepare/activate, which treat one channel as identity activation and use the raw label map as the target.
- **Proof/repro:** Logits [B,1,h,w]: compound_torch computes ACE on raw logits against label ids, while the fused path computes ACE on the constant probability 1 against the inverted label mask.

### `CL-27` (`OTHER:src/ace_kernels/impls/v5_triton.py:20-29`, n=4)
- **File / Lines:** `src/ace_kernels/impls/v5_triton.py` (25-32)
- **Titles:** v5/v6 fused paths never check target batch or spatial size against the logits | v5/v6 fused paths accept mismatched target shapes and read out of bounds | Fused ACE paths do not validate the target shape (out-of-bounds reads or silent reinterpretation)
- **Root cause:** _kernel_target only reshapes using target.shape[0]. The kernels then index the target with the logits' B and N. prepare() in common.py raises on these mismatches, but the fused paths (including v6_forward via v6_triton._forward) bypass it.
- **Proof/repro:** input [2,3,64,64] with index target [2,1,32,32] and to_onehot_y=True: the labels tensor holds [2,1024], but the kernel loads labels_ptr + b*4096 + offs for offs < 4096. This reads out of bounds and returns a plausible-looking loss. v2_recompute raises AssertionError for the same input. A target with a smaller batch also reads out of bounds.

### `CL-28` (`OTHER:src/ace_kernels/kernels/compound.py:260-269`, n=4)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (264-269)
- **Titles:** Custom kernels silently bypass PyTorch's deterministic-algorithms setting | Fused reductions silently bypass PyTorch's deterministic-algorithms policy | Fused paths silently bypass PyTorch's deterministic-algorithms setting
- **Root cause:** The bilinear transpose uses unordered FP32 atomic scatter, and forward histograms use unordered FP32 accumulation across programs. Neither the compound nor the v6 wrapper checks the deterministic setting or dispatches to a deterministic implementation.
- **Proof/repro:** Enable `torch.use_deterministic_algorithms(True)` and run a fused resize with overlapping source taps. Multiple programs can contribute to the same address; floating-point addition is nonassociative, and no fixed ordering is imposed. The custom op still launches rather than selecting a deterministic path or signaling the limitation.

### `CL-29` (`OTHER:src/ace_kernels/impls/v6_triton.py:120-129`, n=3)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (123-129, 128-138)
- **Titles:** torch.compiler.assume_constant_result drops TorchDynamo guards on config, silently reusing stale configs | torch.compiler.assume_constant_result(_dump) suppresses config guards under torch.compile | An accepted configuration can fail to round-trip at the custom-op boundary
- **Root cause:** Wrapping `_dump` in `torch.compiler.assume_constant_result` (in both `v6_triton.py:135-138` and `compound.py:111-114`) instructs TorchDynamo to treat the serialized JSON string from the first trace as a compile-time constant without installing guards on the `config` argument's fields. Any compiled function that accepts `config` as an argument or swaps configs between invocations will silently run with the first traced config.
- **Proof/repro:** Compile `fn = torch.compile(ace_loss)`. Call `fn(x, y, ACEConfig(binning='hard', num_bins=20), 'v6_triton')`, then call `fn(x, y, ACEConfig(binning='soft', num_bins=10), 'v6_triton')`. Dynamo does not guard on `config` inside `assume_constant_result(_dump)` and silently executes the second call with `binning='hard', num_bins=20`.

### `CL-30` (`OTHER:src/ace_kernels/impls/v6_triton.py:130-139`, n=3)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (135-138)
- **Titles:** `torch.compiler.assume_constant_result` silently freezes config across calls in `torch.compile` | assume_constant_result silently bakes first config into torch.compile graphs without guarding | torch.compiler.assume_constant_result silently ignores config changes in torch.compile
- **Root cause:** Both `v6_triton.py:135-138` (`config_arg`) and `compound.py:111-114` (`_config_arg`) wrap `_dump` with `torch.compiler.assume_constant_result`, which tells TorchDynamo to bake the first call's JSON string as an unguarded constant. If a compiled function accepts `config` as an argument or runs across two `CompoundLoss` instances with different configs, TorchDynamo silently reuses the first config's JSON with no recompile and no error, computing the wrong loss.
- **Proof/repro:** Compile `fn = torch.compile(lambda x, y, cfg: ace_loss(x, y, cfg, impl='v6_precise'))`. Call `fn(x, y, ACEConfig(num_bins=10, binning='hard'))` then `fn(x, y, ACEConfig(num_bins=20, binning='soft'))`: the second call silently executes with `num_bins=10, binning='hard'`.

### `CL-31` (`OTHER:src/ace_kernels/kernels/compound.py:300-309`, n=3)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (303-306, 303-330, 306-330)
- **Titles:** Triton launch device can differ from tensor device | Triton launches are not guarded to the tensors' CUDA device | Putting batch on CUDA grid axis 1 imposes an unchecked limit
- **Root cause:** The wrappers allocate tensors on x.device but do not make it the active CUDA device for the Triton launches. Triton obtains the launch device and stream from the caller's active CUDA state. A device guard on the cache's helper thread does not affect the caller.
- **Proof/repro:** With current device cuda:0 and both logits and labels on cuda:1, compound dispatch accepts the tensors. The raw Triton launch is not explicitly switched to cuda:1; it can fail pointer accessibility checks or run on the wrong device/stream. The same unguarded contract applies to compound_grad and the v6 launch chain.

### `CL-32` (`SITE:kernels/soft_hist.py:83-88:autotune_keys`, n=3)
- **File / Lines:** `src/ace_kernels/kernels/soft_hist.py` (83-88)
- **Titles:** Incomplete @triton.autotune cache keys omit kernel-structure constexpr flags | Incomplete `@triton.autotune` keys cause config aliasing across distinct kernel modes | Incomplete @triton.autotune keys cause cross-mode configuration collisions in soft_hist and soft_bwd
- **Root cause:** Triton's Autotuner caches the selected Config keyed only by the explicit key list (plus tensor dtypes), not unlisted tl.constexpr arguments. _soft_hist_kernel keys only on ['N', 'C', 'K', 'DOT'] (omitting ACT, DIRECT, USE_LABELS), and _soft_bwd_kernel (soft_bwd.py:29) keys only on ['N', 'C', 'K'] (omitting FROM_LOGITS, ACT, DIRECT, USE_LABELS). Running different variants (e.g., v5_triton with DIRECT=False then v6_triton with DIRECT=True, or softmax vs sigmoid) on the same (N, C, K) collides in the autotuner cache and reuses suboptimal BLOCK/num_warps settings.
- **Proof/repro:** Run v5_triton (DIRECT=False) followed by v6_triton (DIRECT=True) on identical shape (B, C, H, W, K). Both hit key (N, C, K, False) in _soft_hist_kernel and (N, C, K) in _soft_bwd_kernel, skipping autotuning for DIRECT=True.

### `CL-33` (`OTHER:src/ace_kernels/compound.py:110-119`, n=2)
- **File / Lines:** `src/ace_kernels/compound.py` (117-140)
- **Titles:** Compound forward does not validate the label buffer against its launch geometry | Compound launches with unchecked target metadata
- **Root cause:** The label reshape uses the target batch size, while the kernel grid uses the input batch size and the supplied height and width. Neither the module check at lines 261–268 nor the custom op checks batch equality, device equality, or consistency with the explicit size.
- **Proof/repro:** For input [2,2,1,1] and target [1,1,1,1], the public module accepts both ranks and launches two batches. In batch 1, valid is true for pixel 0 and the label address is labels_ptr+1, beyond the one-element allocation. Backward uses the same unchecked addressing.

### `CL-34` (`OTHER:src/ace_kernels/kernels/cache.py:10-19`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/cache.py` (18-43)
- **Titles:** device_cache caches CUDA-graph private-pool tensors on cache miss during active stream capture | Tensors built during CUDA-graph capture are cached forever (uninitialized outside replay); class-weight H2D copy illegal during capture
- **Root cause:** functools.lru_cache wraps build(). When torch.cuda.is_current_stream_capturing() is True on a cache miss, build() calls fn(*args) directly on the capturing stream, allocating tensors in the graph's private memory pool (and issuing a synchronous H2D copy in _class_weight_tensor) and permanently caching that private-pool tensor in the global LRU cache.
- **Proof/repro:** Capture a CUDA graph calling v6_forward with a previously unseen num_bins (e.g., 25) or class weights without prior eager warmup. The tensor allocated in the graph pool is cached and later dereferenced by eager calls or other graphs after pool reuse/destruction, causing capture failure or memory corruption.

### `CL-35` (`OTHER:src/ace_kernels/kernels/soft_hist.py:130-139`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/soft_hist.py` (130-134, 133-133)
- **Titles:** Triton compilation error for integer/bool targets when `USE_LABELS=False` (including all `C == 1` binary inputs) | Integer or bool one-hot target with to_onehot_y=False fails Triton tl.load(..., other=0.0) type check in v6 forward
- **Root cause:** In `v5_triton._kernel_target` (used by `v6_triton`/`v6_precise`), when `to_onehot_y=False` or `C == 1`, `target` is reshaped without `.float()` and passed to `soft_hist_fused` (`USE_LABELS=False`, `onehot_ptr = target`). Inside `_soft_hist_kernel` line 133 (and identically in `hard_hist.py:110`), `tl.load(onehot_ptr + base + offs, mask=valid, other=0.0)` passes a float32 `other=0.0` for an integer/bool pointer (`int64`, `uint8`, `bool`), failing Triton type checking/compilation. Note `common.prepare:127`, `soft_stats_triton:182`, and `soft_bwd.py:128` all cast targets to float.
- **Proof/repro:** Call `ace_loss(logits, target, ACEConfig(binning='soft', activation='sigmoid', to_onehot_y=True), impl='v6_precise')` with `logits` `[2, 1, 16, 16]` float32 CUDA and `target` `[2, 1, 16, 16]` int64 CUDA (or any `C` with `to_onehot_y=False` and `uint8`/`int64`/`bool` one-hot `target`). `use_labels` evaluates to `False`, passing an integer pointer to `tl.load(..., other=0.0)`.

### `CL-36` (`OTHER:src/ace_kernels/kernels/soft_hist.py:230-239`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/soft_hist.py` (237-261, 237-268)
- **Titles:** Accepted bin counts can make every histogram autotune candidate illegal | Launch geometry and tile dimensions are accepted without feasibility checks
- **Root cause:** Configuration accepts any positive K, while the kernels instantiate a dense BLOCK-by-KP tile. The smallest offered BLOCK is 128, and neither standalone nor compound dispatch bounds or tiles the bin axis.
- **Proof/repro:** At K=8193, KP=16384 and the smallest dense tile has 2,097,152 elements. Every listed candidate exceeds Triton's maximum tensor element count. Compound has the same dense tile shape at kernels/compound.py:172-188.

### `CL-37` (`SITE:compound.py:106-115:assume_constant_result`, n=2)
- **File / Lines:** `src/ace_kernels/compound.py` (106-114, 106-115)
- **Titles:** torch.compiler.assume_constant_result on config JSON serialization silently reuses stale config across calls in torch.compile | Compiled compound calls can retain stale configuration values
- **Root cause:** Wrapping _dump with torch.compiler.assume_constant_result instructs TorchDynamo to fold the returned JSON string as an unguarded constant in the compiled FX graph. Passing different CompoundLoss / ACEConfig instances (e.g., auxiliary vs main loss weights) through the same compiled function can silently execute with the first call's config.
- **Proof/repro:** Compile `fn = torch.compile(lambda crit, x, y: crit(x, y))` and invoke with `CompoundLoss(CompoundConfig(ace_weight=0.0, ce_weight=1.0))` followed by `CompoundLoss(CompoundConfig(ace_weight=1.0, ce_weight=0.0))`. Because _config_arg uses assume_constant_result, Dynamo does not guard on config fields and can bake the first JSON string into the graph.

### `CL-38` (`SITE:kernels/bins.py:91-95:default_dtype_inherited`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/bins.py` (91-94, 91-95)
- **Titles:** Cached bin tables inherit torch.get_default_dtype() instead of forcing float32 | Boundary-table dtype depends on global default dtype on a cache miss
- **Root cause:** edge_table and soft_tables call common.hard_edges and common.soft_half_boundaries, whose torch.linspace calls omit dtype=torch.float32. Under torch.set_default_dtype(torch.float16) or torch.float64, wrong-dtype tables are generated and permanently cached by @device_cache.
- **Proof/repro:** Call torch.set_default_dtype(torch.float16) before first invocation of v6_precise or CompoundLoss: edge_table and soft_tables cache fp16 tensors where 1.0 + EPS32 rounds to 1.0, breaking bin boundaries for p == 1.0 and persisting even after default dtype is restored to float32.

### `CL-39` (`SITE:kernels/compound.py:160-170:ce_inf_or_oob_label`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (160-170)
- **Titles:** CE label-logit extraction via y*x yields NaN for -inf logits in non-label channels | Out-of-range or ignore labels silently corrupt fused CE, Dice, ACE and gradients
- **Root cause:** x_label = tl.sum(y * x, axis=0) multiplies by the 0/1 mask instead of selecting; IEEE 0 * (-inf) = NaN, so any -inf (masked) logit in another class poisons the pixel's CE and the whole loss. F.cross_entropy (logsumexp + gather) stays finite; the fused softmax itself handles -inf correctly.
- **Proof/repro:** Derivation: pixel logits [0, -inf], label 0: y = [1, 0]; y*x = [0, NaN]; x_label = NaN; ce = m + log(s) - NaN = NaN, so the loss is NaN. compound_torch: cross_entropy gives -log(1) = 0.

### `CL-40` (`SITE:kernels/compound.py:168-170:ce_log_precision_or_cancellation`, n=2)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (168-170, 169-169)
- **Titles:** Catastrophic floating-point cancellation in CE loss (m + tl.log(s) - x_label) and approximate log under PRECISE=True | CE computation uses fast tl.log regardless of PRECISE flag
- **Root cause:** Adding small positive tl.log(s) to large max logit m before subtracting x_label loses precision whenever x_label == m (all correctly predicted pixels). Additionally, tl.log uses fast approximate log even when PRECISE=True, and y * x yields NaN if any non-label logit is +-inf.
- **Proof/repro:** For a pixel with m = x_label = 475.0 (cf. compound.py:50, fp32 ULP = 2^-15 ≈ 3.05e-5) and second logit 463.5 (log(s) ≈ 1.01e-5): fl(475.0 + 1.01e-5) = 475.0, so m + tl.log(s) - x_label = 0.0 (100% relative error), whereas (m - x_label) + log(s) = 1.01e-5.

### `CL-41` (`GT:B2+O2`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/epilogue.py` (68-75)
- **Titles:** NaN logits can produce a finite, even zero, soft ACE loss
- **Root cause:** In soft binning, a NaN probability goes to bin 0 with NaN weights, so sum_y there is NaN even where y=0. sum(sum_y) > 0 is then False and the class is treated as absent. The NaN bin also fails weight >= EMPTY_W.
- **Proof/repro:** One NaN logit makes every channel of that voxel NaN after softmax. All classes of that image get present=0, and f (finite from the other bins) times 0 is 0. Divergence is hidden from loss monitoring in the ACE-only loss.

### `CL-42` (`GT:B4+B5`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/cache.py` (18-43)
- **Titles:** maxsize=1 cache thrashes across bin counts or devices, forcing a thread spawn and stream sync per call
- **Root cause:** functools.lru_cache(maxsize=1) holds only the last (num_bins, device) or (weights, device) key. Any alternation evicts the entry. Each rebuild starts a thread, launches linspace/cat/tensor-copy kernels and calls current_stream.synchronize(). This is a blocking host sync, and it is illegal during CUDA graph capture.
- **Proof/repro:** Possible triggers: two loss heads with different num_bins, a compound loss (K=20) alongside a standalone ACE loss (K=15), single-process multi-GPU (DataParallel), or two weighted configs. Calls such as soft_tables(20, cuda:0) followed by soft_tables(15, cuda:0) then rebuild on every call, adding about 2 host syncs per step. Under torch.compile(mode='reduce-overhead') a rebuild after warm-up runs s

### `CL-43` (`OTHER:src/ace_kernels/compound.py:130-139`, n=1)
- **File / Lines:** `src/ace_kernels/compound.py` (130-147)
- **Titles:** Raw Triton launches do not establish the tensor's CUDA device and stream
- **Root cause:** Allocating a PyTorch tensor on x.device does not leave that device current for a subsequent direct Triton launch. These custom ops are not device-guarded. v6_triton.py:52–61 and 82–89 have the same omission, and neither wrapper checks that the target shares the input device.
- **Proof/repro:** Keep cuda:0 current while passing valid logits and labels on cuda:1. The direct Triton launcher takes its device and stream from the active CUDA context, not from the tensor argument. That can fail pointer validation or launch on a foreign device/stream, which is not ordered with the cuda:1 producer.

### `CL-44` (`OTHER:src/ace_kernels/compound.py:140-149`, n=1)
- **File / Lines:** `src/ace_kernels/compound.py` (142-149)
- **Titles:** A zero-weight component can still poison the compound loss with NaN
- **Root cause:** Both backends evaluate all loss terms and multiply by the configured weights afterward. In IEEE arithmetic, zero times NaN is NaN, so a weight of zero cannot reliably disable a component. Backward also evaluates disabled component expressions.
- **Proof/repro:** Set `ace_weight=0`, `empty_weight=2`, and use one finite labeled pixel with finite Dice and CE. No ACE bin can contain mass 2, so ACE reports NaN by its own empty-row convention. The combined loss is NaN instead of the enabled Dice and CE objective.

### `CL-45` (`OTHER:src/ace_kernels/impls/v6_triton.py:0-9`, n=1)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (7-9)
- **Titles:** Stale cross-references in documentation and registry metadata
- **Root cause:** The v6 docstring says v6_precise is 'Used by module.py', but no such module exists in the package. kernels/__init__.TRITON_IMPLS lists v3_triton and v4_triton, which are never registered. The hard_bwd and soft_bwd docstrings say probabilities come 'from the same torch.softmax', but the fused paths recompute the softmax in-kernel. The epilogue docstring claims the same semantics as reduce_classes, which BUG-03 contradicts.
- **Proof/repro:** Static check: impls/__init__.py imports only v2, v5 and v6, and get_impl('v3_triton') raises KeyError. No file named module.py is in src/ace_kernels.

### `CL-46` (`OTHER:src/ace_kernels/impls/v6_triton.py:160-169`, n=1)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (168-182)
- **Titles:** v6_backward custom op returns a view of an internal 3D buffer for 4D/5D fp32/fp16/bf16 inputs
- **Root cause:** _backward (line 90) returns dx.view(input.shape).to(input.dtype) where dx is allocated as 3D [B, C, N] in input.dtype by hard_input_grad_triton / soft_input_grad_triton. For any 4D/5D input in fp32/fp16/bf16, .to(input.dtype) is a no-op and the returned tensor has _base pointing to the unreturned 3D dx tensor. PyTorch torch.library.custom_op prohibits returning views of internal buffers (the exact constraint worked around on line 148-149 for v6_forward's reduction='none' loss).
- **Proof/repro:** For 4D input x = torch.randn(2, 4, 8, 8, device='cuda', dtype=torch.float32), dx = v6_backward(x, target, coef, d, jac, grad_out, cfg_json, True) satisfies dx._base is not None (its base is the 3D [2, 4, 64] buffer), which fails torch.library.opcheck / AOTAutograd functionalization checks on custom ops.

### `CL-47` (`OTHER:src/ace_kernels/impls/v6_triton.py:210-219`, n=1)
- **File / Lines:** `src/ace_kernels/impls/v6_triton.py` (219-233)
- **Titles:** Fused low-precision activation can change hard-bin loss substantially
- **Root cause:** v6 bins unrounded float32 activations. The supplied v2 reference activates in the input dtype and then promotes the rounded probabilities. This is a change in bin assignment, not merely a small error in the final reduction. v5 shares the same precision policy.
- **Proof/repro:** Use fp16, K=2, two classes, and two voxels. Give voxel 0 logits [2^-12,0] and label 0; give voxel 1 logits [0,0] and label 1. The class-0 probability at voxel 0 is about 0.500061 in float32, above the interior edge, but rounds to 0.5 in fp16. Reference class-0 ACE is zero; fused class-0 ACE is about 0.5 because the voxels occupy distinct bins.

### `CL-48` (`OTHER:src/ace_kernels/kernels/bins.py:30-39`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/bins.py` (35-47)
- **Titles:** The terminal insertion index is used as an in-range bin or table address
- **Root cause:** An insertion count of n is valid from sorted_count. Hard histogram silently drops index K, but hard backward loads it without an index mask. Soft assignment with h=2*K loads repl[h+2] from a length-(2*K+2) table. The non-direct comparison loops can also return these counts.
- **Proof/repro:** With activation='none', right=True, and p equal to the exactly representable final edge 1+EPS32, hard_backward reads one element beyond the final coefficient row (or another row for earlier channels). At the same p, soft_assign_tl reads beyond repl. The supplied PyTorch reference helpers also need a defined policy for this endpoint.

### `CL-49` (`OTHER:src/ace_kernels/kernels/bins.py:50-59`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/bins.py` (50-59)
- **Titles:** Three-way fp16 splitting does not preserve small fp32 probabilities
- **Root cause:** The stated relative-error bound ignores fp16 subnormal underflow. The smallest representable positive third component after rescaling is 2^-46. Values below half that magnitude can become zero in all three components, changing histogram sums and potentially sign-based ACE coefficients.
- **Proof/repro:** For v=2^-50, a=0 because v is below fp16 range, b=0 because v*2^11=2^-39, and c=0 because v*2^22=2^-28. join3 therefore returns zero rather than v. A sigmoid logit near -40 generates probabilities of this order. With an absent target class and ignore_empty_classes=False, the hard-bin sum changes from positive to zero, so its coefficient changes from positive to zero.

### `CL-50` (`OTHER:src/ace_kernels/kernels/compound.py:110-119`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (114-118)
- **Titles:** Concurrent host calls can race in shared autotune state and reset hooks
- **Root cause:** The module-global decorated kernel is invoked without serialization. Triton Autotuner implementations that store the current argument mapping on the instance use that mapping in benchmark/reset hooks; it is not private to the host call or CUDA stream.
- **Proof/repro:** On those Triton versions, interleave two cold calls: A sets the autotuner argument mapping and starts benchmarking; B replaces it with B's pointers. A's reset hook can then zero B's accumulators, possibly on the wrong stream, or encounter the mapping cleared by B. The reset-bearing backward and standalone histogram autotuners have the same exposure.

### `CL-51` (`OTHER:src/ace_kernels/kernels/compound.py:150-159`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (159-179)
- **Titles:** Single-channel compound ACE uses different activation semantics than its fallback
- **Root cause:** Compound always feeds a true softmax to ACE, while compound_torch calls v2 with activation='softmax', which common.activate intentionally treats as identity when C=1.
- **Proof/repro:** For one pixel, one class, logit 0.25, target 0 and one bin, torch ACE sees p=0.25 and y=0, since one-hot conversion is also skipped for C=1 in common.prepare. Its ACE error is 0.25. The fused ACE sees p=1 and y=1, yielding zero. Dice and CE need not change to resolve this discrepancy.

### `CL-52` (`OTHER:src/ace_kernels/kernels/compound.py:250-259`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (259-269)
- **Titles:** Rounded interpolation is missing the cast in its backward
- **Root cause:** ROUND downcasts the resized logits in forward, then the following math converts them back to FP32. The corresponding PyTorch cast backward rounds the full-resolution gradient to the low-precision intermediate dtype before the interpolation transpose. The fused kernel only casts the final low-resolution sum.
- **Proof/repro:** For round_input=True with FP16 input, the explicit FP32 resize followed by .half().float() scatters round_fp16(dx_full), not dx_full. Rounding after weighted accumulation is not equivalent; subnormal-sized full-resolution contributions can vanish in the former and survive after accumulation in the latter.

### `CL-53` (`OTHER:src/ace_kernels/kernels/compound.py:290-299`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (297-330)
- **Titles:** Raw Triton launch does not select the tensor's CUDA device
- **Root cause:** PyTorch allocations target x.device but do not leave it selected on the caller thread. The raw Triton launcher and autotuner use the active device and its stream. The constant-builder's device guard runs on a different thread and does not help the launch.
- **Proof/repro:** Leave CUDA device 0 current and call the fused loss with matched tensors on cuda:1. The output buffers and constants are allocated on cuda:1, but the launcher selects cuda:0. Depending on runtime and peer access, this can fail or run without ordering against the tensors' producer stream.

### `CL-54` (`OTHER:src/ace_kernels/kernels/compound.py:360-369`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/compound.py` (360-364)
- **Titles:** Missing `.float()` casts on `ce`, `g`, `dice`, `coef`, `d` in `compound_grad` causes underflow or `atomic_add` dtype failure for non-fp32 `grad_output`
- **Root cause:** Unlike `soft_input_grad_triton` (`soft_bwd.py:145-147`) and `hard_input_grad_triton` (`hard_bwd.py:134-135`), `compound_backward` and `compound_grad` do not cast `grad_output` or `ce`/`g`/`dice`/`coef`/`d` to `float32`. In `compound.py:185`, `ce = grad_output * (cfg.ce_weight / (b * height * width))` stays in `grad_output.dtype`. For `fp16` `grad_output` with large `B * H * W`, `ce` underflows to subnormal/zero; for `fp64` `grad_output`, `ce`/`g`/`dice` promote `dx` in `_compound_bwd_kernel` to `float64`, causing type mismatch / failure in `tl.atomic_add(dx_ptr, ...)` against `float32` `dx_ptr
- **Proof/repro:** Run `torch.autograd.grad(loss, x, grad_outputs=torch.tensor(1.0, dtype=torch.float16, device='cuda'))` with `B*H*W >= 1.1e7`: `ce = 0.33 / 1.1e7 = 3e-8 < 2^-24` rounds to `0.0` in fp16, silently zeroing the CE gradient. With `dtype=torch.float64` and `UPSAMPLE=True`, `_compound_bwd_kernel` promotes `dx` to `tl.float64` and attempts `tl.atomic_add` into `float32` `dx_ptr`.

### `CL-55` (`OTHER:src/ace_kernels/kernels/hard_bwd.py:0-9`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/hard_bwd.py` (9-11)
- **Titles:** Docstring says backward probabilities come from torch.softmax
- **Root cause:** The FROM_LOGITS path used by v5 and v6 recomputes softmax in Triton. The soft_bwd docstring (line 10) has the same stale claim.
- **Proof/repro:** Lines 60-63 call softmax_stats and activate_tl, which contradicts the stated reason for bin consistency.

### `CL-56` (`OTHER:src/ace_kernels/kernels/soft_bwd.py:20-29`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/soft_bwd.py` (29-29)
- **Titles:** Autotune cache key omits constexpr dispatch flags, causing collisions across distinct kernel variants
- **Root cause:** `@triton.autotune(configs=_CONFIGS, key=['N', 'C', 'K'])` in `soft_bwd.py:29` (and `hard_bwd.py:31`) omits `ACT`, `FROM_LOGITS`, `DIRECT`, and `USE_LABELS` from `key` (and `soft_hist.py:85` / `hard_hist.py:54` omit `ACT`, `DIRECT`, `USE_LABELS`). Triton's autotuner keys cache entries by `key` arguments plus tensor dtypes, not unlisted `tl.constexpr` parameters, so structurally different kernels (e.g., `activation='none'` vs `'softmax'`, `v5_triton` vs `v6_index`) collide and reuse suboptimal `BLOCK`/`num_warps` configs.
- **Proof/repro:** Run `v5_triton` (`DIRECT=False`) then `v6_index` (`DIRECT=True`) on identical `(N, C, K)` shape: the second call hits the autotuner cache entry selected for `DIRECT=False` instead of tuning for `DIRECT=True`.

### `CL-57` (`OTHER:src/ace_kernels/kernels/soft_hist.py:150-159`, n=1)
- **File / Lines:** `src/ace_kernels/kernels/soft_hist.py` (154-157)
- **Titles:** Raw floating-point atomics bypass PyTorch's deterministic-algorithms policy
- **Root cause:** Multiple CTAs atomically add to the same bin in unspecified order. Neither the standalone dispatch nor compound checks torch.are_deterministic_algorithms_enabled(). The hard histogram, compound statistics and resized compound backward have the same exposure.
- **Proof/repro:** The launch is unchanged under torch.use_deterministic_algorithms(True). For three nonnegative FP32 contributions 1, 2^-24 and 2^-24, adding the small values to 1 separately can give 1, while combining the small values first gives 1+2^-23. CTA scheduling can change the addition order; stream ordering does not serialize CTAs within a kernel.

