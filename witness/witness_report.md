# Kaggle T4 GPU Witness Verification Report

- **GPU:** `Tesla T4` (`sm_75`) | **Driver:** `Tesla T4, 580.178.04, 15360 MiB
Tesla T4, 580.178.04, 15360 MiB`
- **Stack:** Python `3.13.16`, PyTorch `2.11.0+cu130` (CUDA `13.0`), Triton `3.6.0`
- **UTC:** `2026-12-16T17:24:53Z`
- **Clean SHA-256:** `9d4330bd13887ab60771199daee66f8476036b874bb745e3e8f4ed1c97a14270`
- **Bug5 SHA-256:** `bfc962fb69282b6434c87037da36bd0ad5575a9f13582d85cbcdb77b176c09f3`

| Run | Exit | test_b1 | test_b2 | test_b3 | test_b4 | test_b5 | Summary |
|---|---:|---|---|---|---|---|---|
| `clean` | `0` | PASSED | PASSED | PASSED | PASSED | PASSED | 5 passed, 0 failed |
| `bug5` | `1` | FAILED | FAILED | FAILED | FAILED | FAILED | 0 passed, 5 failed |
| `iso_B1_C1` | `1` | FAILED | PASSED | PASSED | PASSED | PASSED | 4 passed, 1 failed |
| `iso_B2_C2` | `1` | PASSED | FAILED | PASSED | PASSED | PASSED | 4 passed, 1 failed |
| `iso_B3_H1` | `1` | PASSED | PASSED | FAILED | PASSED | PASSED | 4 passed, 1 failed |
| `iso_B4_H2` | `1` | PASSED | PASSED | PASSED | FAILED | PASSED | 4 passed, 1 failed |
| `iso_B5_M1` | `1` | PASSED | PASSED | PASSED | PASSED | FAILED | 4 passed, 1 failed |
