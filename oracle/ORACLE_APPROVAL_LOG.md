# Expert-Approved Pre-Existing Oracle Log (`PRIVATE_ORACLE_v1`)

- **Source DeepSeek audit:** `20261216T162147Z_audit_oracle` (`response_id=8f8c9504-c129-4a37-af43-ce906b4e1045`)
- **Snapshot SHA-256:** `9d4330bd13887ab60771199daee66f8476036b874bb745e3e8f4ed1c97a14270`
- **Approved UTC:** `2026-12-16T17:11:40Z`
- **Reviewer notes:** Approved all 5 empirically confirmed flaws (note: OF1/OF2 NaN*0 triggers when all bins empty e.g. empty_weight>N, true severity medium) and 4 solid optimizations (OO1,OO2,OO3,OO6). Rejected OO4 (legacy DIRECT=False only; v6/fused already DIRECT=True) and OO5 (intentional one-time CUDA-graph pool safety sync).

| Source ID | Assigned Oracle ID | Kind | Decision | File:Lines | Title |
|---|---|---|---|---|---|
| OF1 | **O1** | flaw | approved | `src/ace_kernels/common.py:195-198` | ignore_empty_classes does not mask NaN per-class error |
| OF2 | **O2** | flaw | approved | `src/ace_kernels/kernels/epilogue.py:68-74` | Triton epilogue also propagates NaN for ignored empty classes |
| OF3 | **O3** | flaw | approved | `src/ace_kernels/common.py:44-53` | soft_assign can access repl out of bounds for p >= last half boundary |
| OF4 | **O4** | flaw | approved | `src/ace_kernels/binning.py:58-62` | hard_stats scatter_add can write out of slice when p falls above last hard edge |
| OF5 | **O5** | flaw | approved | `src/ace_kernels/compound.py:237-243` | fused_supported does not validate target device, leading to cryptic Triton errors |
| OO1 | **O6** | optimization | approved | `src/ace_kernels/kernels/epilogue.py:106-106` | Epilogue launches only one CTA for all rows, serializing and potentially spilling |
| OO2 | **O7** | optimization | approved | `src/ace_kernels/kernels/hard_hist.py:91-96` | Softmax logits are loaded twice in fused histogram kernels |
| OO3 | **O8** | optimization | approved | `src/ace_kernels/kernels/hard_hist.py:120-124` | Non-DOT histogram mask materializes a large [BLOCK,KP] tile, causing spills for large bins |
| OO4 | — | optimization | rejected | `src/ace_kernels/kernels/soft_hist.py:66-72` | DIRECT=False path unrolls 2*K static loads, causing compile-time and register blowup for large K |
| OO5 | — | optimization | rejected | `src/ace_kernels/kernels/cache.py:28-38` | First cache construction performs a synchronous host-device sync on the current stream |
| OO6 | **O9** | optimization | approved | `src/ace_kernels/common.py:200-202` | Class-weight application launches one cat/slice per class |

- **Locked file:** `oracle/PRIVATE_ORACLE_v1.json` (`sha256:35261b7a9dc29d7555e20934a1231347967b0d8b78cdb7e35c91cc30b5a38ea7`)
