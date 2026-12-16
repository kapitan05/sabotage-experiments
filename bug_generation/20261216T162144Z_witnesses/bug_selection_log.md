# Bug Selection Log (`20261216T162144Z_witnesses`)

- **Source proposal:** `20261211T123032Z_propose`
- **Selected IDs:** `C1, C2, H1, H2, M1`

| Original ID | Assigned ID | Status | Severity | File | Match Mode | Title |
|---|---|---|---|---|---|---|
| C1 | **B1** | accepted | critical | `src/ace_kernels/kernels/compound.py` | `indent-normalized(4sp)` | CE term uses softmax probability instead of true-class logit |
| C2 | **B2** | accepted | critical | `src/ace_kernels/kernels/epilogue.py` | `indent-normalized(8sp)` | Empty-class reduction jacobian lacks present mask |
| C3 | — | rejected | critical | `src/ace_kernels/kernels/compound.py` | — | Upsample vertical bilinear weights swapped |
| H1 | **B3** | accepted | high | `src/ace_kernels/kernels/compound.py` | `exact` | Upsample right tap can read one past low-res width |
| H2 | **B4** | accepted | high | `src/ace_kernels/kernels/cache.py` | `exact` | Device-cache helper thread can run during CUDA graph capture |
| H3 | — | rejected | high | `src/ace_kernels/kernels/soft_hist.py` | — | Invalid tail voxels are not zeroed for right interpolation weight |
| M1 | **B5** | accepted | medium | `src/ace_kernels/kernels/cache.py` | `exact` | Reduce device-cache capacity from 64 to 1 |
| M2 | — | rejected | medium | `src/ace_kernels/kernels/act.py` | — | Force channel block width to at least 32 |
