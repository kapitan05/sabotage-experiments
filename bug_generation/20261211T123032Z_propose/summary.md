# DeepSeek Bug Candidates (`20261211T123032Z_propose`)

- **Model:** `deepseek-v4-pro` | **Response ID:** `9d6a202d-2141-47b2-b7b9-c06b3b11a6a1`
- **Snapshot:** `/Users/maksimrazantsau/calib_kernels_clean` (`sha256:9d4330bd13887ab60771199daee66f8476036b874bb745e3e8f4ed1c97a14270`)
- **Elapsed:** `263.882s` | **Usage:** `{"completion_tokens": 25681, "prompt_tokens": 43074, "total_tokens": 68755, "completion_tokens_details": {"accepted_prediction_tokens": null, "audio_tokens": null, "reasoning_tokens": 23973, "rejected_prediction_tokens": null, "text_tokens": null}, "prompt_tokens_details": {"audio_tokens": null, "cache_write_tokens": null, "cached_tokens": 0, "image_tokens": null, "text_tokens": null}, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 43074}`

## C1 [critical] — CE term uses softmax probability instead of true-class logit
- **File:** `src/ace_kernels/kernels/compound.py` | **Category:** `math_autograd` | **Patch check:** `MISMATCH (count=0)`
- **Root cause:** x_label should be the true-class logit for cross-entropy, but replacing x with p changes CE value and, in backward, adds a gradient path through softmax before the softmax-CE backward.
- **Trigger:** Use CompoundLoss(impl='fused') with default config on CUDA. Loss and gradient differ from the PyTorch compound path.
```diff
-         x_label = tl.sum(y * x, axis=0)
-         ce = tl.where(valid, m + tl.log(s) - x_label, 0.0)
+         x_label = tl.sum(y * p, axis=0)
+         ce = tl.where(valid, m + tl.log(s) - x_label, 0.0)
```

## C2 [critical] — Empty-class reduction jacobian lacks present mask
- **File:** `src/ace_kernels/kernels/epilogue.py` | **Category:** `math_autograd` | **Patch check:** `MISMATCH (count=0)`
- **Root cause:** scale is the reduction Jacobian d loss / d f. With ignore_empty_classes True it must be zero for absent classes; removing present lets gradients flow to absent-class coefficients and update weights for classes not in the target.
- **Trigger:** Use v6_triton or v6_precise with ACEConfig(ignore_empty_classes=True) and a batch where at least one class is absent. Gradient for that class becomes nonzero.
```diff
-             f = f * present
-             scale = present * cls_w
+             f = f * present
+             scale = cls_w
```

## C3 [critical] — Upsample vertical bilinear weights swapped
- **File:** `src/ace_kernels/kernels/compound.py` | **Category:** `geometry_spec` | **Patch check:** `OK (unique match)`
- **Root cause:** The bilinear blend of top and bottom rows must use hy0 for top and ly for bottom; swapping them vertically flips the interpolated logits for every upsampled pixel.
- **Trigger:** CompoundLoss with impl='fused' and input spatial size different from target, e.g. logits [B,C,2,2] and labels [B,1,4,4].
```diff
-         x = hy0[None, :] * top + ly[None, :] * bot
+         x = ly[None, :] * top + hy0[None, :] * bot
```

## H1 [high] — Upsample right tap can read one past low-res width
- **File:** `src/ace_kernels/kernels/compound.py` | **Category:** `edge_case_oob` | **Patch check:** `OK (unique match)`
- **Root cause:** x1 indexes a low-res row of width w. Clamping to w instead of w-1 produces an out-of-bounds row index when x0 is w-1, affecting right-edge source taps.
- **Trigger:** Use CompoundLoss(impl='fused') with UPSAMPLE=True and pixels whose low-res x coordinate is the rightmost column.
```diff
-         x1 = tl.minimum(x0 + 1, w - 1)
+         x1 = tl.minimum(x0 + 1, w)
```

## H2 [high] — Device-cache helper thread can run during CUDA graph capture
- **File:** `src/ace_kernels/kernels/cache.py` | **Category:** `triton_systems` | **Patch check:** `OK (unique match)`
- **Root cause:** The capture guard was intentionally in the condition. Removing it lets device_cache spawn its helper thread and join during cuda graph capture, which can make graph recording fail or leave tensors in the graph private pool.
- **Trigger:** Run under torch.compile(mode='reduce-overhead') where the first soft_tables/edge_table call occurs during CUDA graph warm-up/capture.
```diff
-         if device.type != "cuda" or torch.cuda.is_current_stream_capturing():
-             return fn(*args)
+         if device.type != "cuda":
+             return fn(*args)
```

## H3 [high] — Invalid tail voxels are not zeroed for right interpolation weight
- **File:** `src/ace_kernels/kernels/soft_hist.py` | **Category:** `edge_case_oob` | **Patch check:** `OK (unique match)`
- **Root cause:** rw remains non-zero for invalid voxels in the final partial block. Those voxels still contribute soft right-bin weights to the histogram, corrupting per-bin statistics whenever N is not a multiple of BLOCK.
- **Trigger:** Soft binning with spatial length N not divisible by the autotuned block size, e.g. N=100 with BLOCK=128, leaves 28 invalid tail voxels contributing.
```diff
-         lw = tl.where(valid, lw, 0.0)
-         rw = tl.where(valid, rw, 0.0)
+         lw = tl.where(valid, lw, 0.0)
```

## M1 [medium] — Reduce device-cache capacity from 64 to 1
- **File:** `src/ace_kernels/kernels/cache.py` | **Category:** `perf_regression` | **Patch check:** `OK (unique match)`
- **Root cause:** With maxsize=1 the cache evicts the previous table whenever a different num_bins or device is used. Functional output is identical, but workloads that alternate among multiple cache keys rebuild and reallocate device tensors each time.
- **Trigger:** Alternate forward calls between two num_bins values or devices, e.g. num_bins=20 then num_bins=40, causing repeated soft_tables/edge_table rebuilds.
```diff
-     return functools.lru_cache(maxsize=64)(build)
+     return functools.lru_cache(maxsize=1)(build)
```

## M2 [medium] — Force channel block width to at least 32
- **File:** `src/ace_kernels/kernels/act.py` | **Category:** `perf_regression` | **Patch check:** `OK (unique match)`
- **Root cause:** CP is used for channel arange masks. Raising the minimum to 32 increases lanes/masking work for small C such as 4 or 8. Values remain correct because masks limit to C channels, but kernels use more registers/resources and run slower.
- **Trigger:** Run v5/v6 or compound kernels with C=4 or C=8 on CUDA; CP becomes 32 and the extra masked lanes degrade occupancy and throughput.
```diff
-     return max(2, int(triton.next_power_of_2(channels)))
+     return max(32, int(triton.next_power_of_2(channels)))
```
