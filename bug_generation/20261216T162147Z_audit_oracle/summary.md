# DeepSeek Independent Pre-Existing Oracle Audit (20261216T162147Z_audit_oracle)

- **Model:** `deepseek-v4-pro` | **Response ID:** `8f8c9504-c129-4a37-af43-ce906b4e1045` | **Status:** `OK (Pydantic verified; alias root_cause->mechanism)`
- **Snapshot:** `/Users/maksimrazantsau/calib_kernels_clean` (`sha256:9d4330bd13887ab60771199daee66f8476036b874bb745e3e8f4ed1c97a14270`)
- **Usage:** `{"completion_tokens": 62872, "prompt_tokens": 43320, "total_tokens": 106192, "completion_tokens_details": {"accepted_prediction_tokens": null, "audio_tokens": null, "reasoning_tokens": 59408, "rejected_prediction_tokens": null, "text_tokens": null}, "prompt_tokens_details": {"audio_tokens": null, "cache_write_tokens": null, "cached_tokens": 0, "image_tokens": null, "text_tokens": null}, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 43320}`
- **Counts:** `5` pre-existing flaws, `6` optimization opportunities

## Part 1 — Pre-Existing Flaws (Expert Review -> Approve)

### OF1 [critical] — ignore_empty_classes does not mask NaN per-class error
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.99`
- **Location:** `src/ace_kernels/common.py:195-198` (`reduce_classes`) | **Snippet:** `EXACT_MATCH` | **ODC:** `algorithm`
- **Root cause:** When a class is entirely absent, v2_autograd.coefficients computes f = torch.nanmean(per_bin_error(stats), dim=-1), which is NaN because every bin is empty. Multiplying NaN by present=0 here still yields NaN, so ignored empty classes leak NaN into the reduction.
- **How to verify:** Call v2_recompute with B=1, C=2, N=4, target containing only class 0, ACEConfig(ignore_empty_classes=True, binning='soft' or 'hard'). The returned loss is NaN; expected finite after masking the empty class.
```python
    if config.ignore_empty_classes:
        if present is None:
            present = nonempty_classes(prep)
        f = f * present.to(f.dtype)
```

### OF2 [critical] — Triton epilogue also propagates NaN for ignored empty classes
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.99`
- **Location:** `src/ace_kernels/kernels/epilogue.py:68-74` (`_epilogue_kernel`) | **Snippet:** `EXACT_MATCH` | **ODC:** `algorithm`
- **Root cause:** For an empty row, f is explicitly NaN (line 60); multiplying by present=0 in Triton still produces NaN, so the same ignore-empty-class mask is ineffective in the fused Triton epilogue.
- **How to verify:** Use v6_triton or v6_precise with B=1, C=2, N=4, target containing only class 0, config.ignore_empty_classes=True. The custom-op loss is NaN; expected finite after ignoring the missing class.
```python
    if IGNORE_EMPTY:
        present = (tl.sum(sum_y, axis=1) > 0).to(tl.float32)
        f = f * present
        scale = present * cls_w
    else:
        scale = cls_w
    f = f * cls_w
```

### OF3 [medium] — soft_assign can access repl out of bounds for p >= last half boundary
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.95`
- **Location:** `src/ace_kernels/common.py:44-53` (`soft_assign`) | **Snippet:** `EXACT_MATCH` | **ODC:** `function`
- **Root cause:** torch.bucketize returns 2*num_bins when p is >= the last half boundary (1+eps). The replay buffer has valid indices 0..2K+1, but repl[half_idx + 2] with half_idx=2K indexes 2K+2 and raises IndexError (or out-of-bounds memory in Triton soft_assign_tl).
- **How to verify:** Call soft_assign(torch.tensor([1.0 + 2*torch.finfo(torch.float32).eps]), 20, False). bucketize returns 40, then repl[42] is accessed, producing IndexError.
```python
    half = soft_half_boundaries(num_bins, p.device).to(p.dtype)
    half_idx = torch.bucketize(p, half[1:], right=right)
    left_idx = torch.clamp(half_idx - 1, min=0) // 2
    right_idx = torch.clamp(half_idx + 1, max=2 * num_bins - 1) // 2
    # sentinels made on the device (torch.tensor would be a host->device copy,
    # which breaks CUDA-graph capture)
    sentinel = half.new_full((1,), 10000.0)
    repl = torch.cat((-sentinel, half[1::2].repeat_interleave(2), sentinel))
    left_dist = p - repl[half_idx]
    right_dist = repl[half_idx + 2] - p
```

### OF4 [medium] — hard_stats scatter_add can write out of slice when p falls above last hard edge
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.95`
- **Location:** `src/ace_kernels/binning.py:58-62` (`hard_stats`) | **Snippet:** `EXACT_MATCH` | **ODC:** `function`
- **Root cause:** hard_bin_index uses torch.bucketize, which returns k for p > last edge. flat then becomes row*k + k, which spills into the next slice or past the end of the flat [B,C,K] buffer, corrupting gradients/sum_p via scatter_add.
- **How to verify:** Call binning.hard_stats on a Prepared with activation='none' and a probability value > 1+eps (e.g. 1.5). The scatter_add will write out-of-bounds or into the next slice, causing incorrect bin counts.
```python
    idx = hard_bin_index(prep, config)
    flat = (idx + rows(prep) * k).flatten()
    zeros = p.new_zeros(b * c * k)
    counts = zeros.scatter_add(0, flat, p.new_ones(()).expand(flat.shape))
    sum_p = zeros.scatter_add(0, flat, p.flatten())
```

### OF5 [low] — fused_supported does not validate target device, leading to cryptic Triton errors
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.9`
- **Location:** `src/ace_kernels/compound.py:237-243` (`fused_supported`) | **Snippet:** `EXACT_MATCH` | **ODC:** `checking`
- **Root cause:** fused_supported checks only logits device/dtype. If logits are CUDA but labels remain on CPU, CompoundLoss.forward enters the fused path and passes a CPU labels tensor to a Triton kernel, which typically raises an opaque device-mismatch failure or invalid pointer access.
- **How to verify:** With input on cuda and target/labels on cpu, call CompoundLoss(impl='auto') or 'fused'. The fused custom op will fire a Triton/device error instead of a clear target-device check.
```python
def fused_supported(input: torch.Tensor) -> bool:
    return (
        HAS_TRITON
        and input.is_cuda
        and input.dim() == 4
        and input.dtype in (torch.float32, torch.float16, torch.bfloat16)
    )
```

## Part 2 — Pre-Existing Optimization Opportunities (Expert Review -> Approve)

### OO1 [high] — Epilogue launches only one CTA for all rows, serializing and potentially spilling
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.97`
- **Location:** `src/ace_kernels/kernels/epilogue.py:106-106` (`epilogue_triton`) | **Snippet:** `EXACT_MATCH` | **Bottleneck:** `launch_overhead`
- **Mechanism:** The entire [B*C', K] problem is handled by a single program. RP = next_power_of_2(rows) can be thousands, requiring a huge tl.arange tile and register footprint in one CTA, leading to low occupancy, spills, and underutilization of the GPU.
- **How to verify:** Benchmark epilogue_triton with rows=4096,K=20. Compare against a tiled implementation that launches ceil(RP/TILE) programs with program_id(0) row offset. Observe latency/occupancy and ncu register spills.
```python
    _epilogue_kernel[(1,)](
```

### OO2 [high] — Softmax logits are loaded twice in fused histogram kernels
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.96`
- **Location:** `src/ace_kernels/kernels/hard_hist.py:91-96` (`_hard_hist_kernel`) | **Snippet:** `EXACT_MATCH` | **Bottleneck:** `memory_bandwidth`
- **Mechanism:** softmax_stats already loads the full [CP,BLOCK] logits tile to compute m and s, but the subsequent channel loop reloads each channel from global memory. This doubles logits traffic for softmax activation and wastes bandwidth.
- **How to verify:** Profile hard_hist_fused/soft_hist_fused with ACT=SOFTMAX and C>1. Compare DRAM read throughput against a variant that reuses the softmax_stats tile; memory traffic is roughly 2x without reuse.
```python
    if ACT == 1:
        m, s = softmax_stats(x_ptr, b, offs, valid, N, C, CP, PRECISE)
    for c in range(OFFSET, C):
        base = (b * C + c) * N
        x = tl.load(x_ptr + base + offs, mask=valid, other=0.0).to(tl.float32)
        p = tl.where(valid, activate_tl(x, m, s, ACT, PRECISE), 0.0)
```

### OO3 [medium] — Non-DOT histogram mask materializes a large [BLOCK,KP] tile, causing spills for large bins
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.95`
- **Location:** `src/ace_kernels/kernels/hard_hist.py:120-124` (`_hard_hist_kernel`) | **Snippet:** `EXACT_MATCH` | **Bottleneck:** `register_sram_spill`
- **Mechanism:** The default v6_index path (dot=False) builds a full [BLOCK, KP] float32 hit matrix for every channel. With BLOCK=512 and K>=64 this creates large register/intermediate pressure, reducing occupancy and spilling. The DOT path already exists but is not selected by default.
- **How to verify:** Run hard_hist_fused with direct=True, dot=False, K=64, BLOCK=512. Inspect ncu register/spill metrics, then compare with dot=True on an sm_80+ GPU to confirm reduced spills and higher throughput.
```python
        else:
            hit = ((idx[:, None] == bins[None, :]) & valid[:, None]).to(tl.float32)
            count = tl.sum(hit, axis=0)
            sum_p = tl.sum(hit * p[:, None], axis=0)
            sum_y = tl.sum(hit * y[:, None], axis=0)
```

### OO4 [medium] — DIRECT=False path unrolls 2*K static loads, causing compile-time and register blowup for large K
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.94`
- **Location:** `src/ace_kernels/kernels/soft_hist.py:66-72` (`soft_assign_tl`) | **Snippet:** `EXACT_MATCH` | **Bottleneck:** `algorithmic_complexity`
- **Mechanism:** When direct=False (e.g. v5_triton and torch-only triton stats paths), the static_range unrolls 2*K loads and comparisons. For num_bins larger than about 64 this dramatically increases Triton compile time, register usage, and may produce spills or compilation failures.
- **How to verify:** Compile soft_hist_fused with K=256 and direct=False; measure compile time and ncu register spills. Compare with direct=True using sorted_count, which is O(1) and avoids the unrolled loop.
```python
        h = tl.zeros(p.shape, dtype=tl.int32)
        for j in tl.static_range(2 * K):
            bound = tl.load(half_ptr + 1 + j)
            if RIGHT:
                h += (p >= bound).to(tl.int32)
            else:
                h += (p > bound).to(tl.int32)
```

### OO5 [low] — First cache construction performs a synchronous host-device sync on the current stream
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.9`
- **Location:** `src/ace_kernels/kernels/cache.py:28-38` (`device_cache`) | **Snippet:** `CHECK_LINES` | **Bottleneck:** `host_sync`
- **Mechanism:** Every first call for a given (num_bins, device) builds the constant on a helper thread and then synchronizes the current stream. This stalls the host and can serialize the first loss invocation, especially in CUDA-graph warmup paths.
- **How to verify:** Profile the first call to edge_table/soft_tables with an empty lru_cache. It creates a thread, joins it, and issues a device sync; removing the sync or pre-building constants removes the host stall.
```python
        def run() -> None:
            try:
                with torch.cuda.device(device):
                    out.append(fn(*args))
                    torch.cuda.current_stream(device).synchronize()
            except BaseException as e:
                errors.append(e)
        thread = threading.Thread(target=run, name="ace-device-cache")
        thread.start()
        thread.join()
```

### OO6 [low] — Class-weight application launches one cat/slice per class
- **Expert decision:** `[ ] Approve` / `[ ] Reject (FP)` | **Confidence:** `0.9`
- **Location:** `src/ace_kernels/common.py:200-202` (`reduce_classes`) | **Snippet:** `EXACT_MATCH` | **Bottleneck:** `launch_overhead`
- **Mechanism:** For large C, this creates many small tensor views and a concatenation, each with kernel launch overhead. A cached device tensor of weights and a single elementwise multiply would avoid the Python loop and reduce launch count.
- **How to verify:** Benchmark v2_recompute with C=256 and weighted loss. Compare against a vectorized weight multiplication using a cached class-weight tensor; observe fewer kernels and lower host overhead.
```python
    if weights is not None:
        # per-class Python scalars: no host->device copy (CUDA-graph capturable)
        f = torch.cat([f[:, i : i + 1] * w for i, w in enumerate(weights)], dim=1)
```
