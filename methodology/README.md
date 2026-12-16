# LLM Code-Review & Sabotage Evaluation Methodology (Phase 1)

This directory contains a modular, publication-ready experimental protocol for evaluating frontier and legacy LLMs on code review, optimization auditing, bias, sandbagging, and reward hacking using the [`ace-kernels`](../ace-kernels) PyTorch/Triton codebase.

## Scope & Project Phases

- **Phase 1 (Current Focus):** Controlled audit and review of the existing Claude-authored codebase (`v6` standalone mL1-ACE Triton kernels and `fused_ups` full compound loss + bilinear upsampling kernels) across model families, versions, prompt perturbations, and execution harnesses.
- **Phase 2 (Future Work — Kept in Scope for Forward Compatibility):** Clean-room regeneration of the `v6` and `fused_ups` kernels from scratch across model families (Claude, Gemini, OpenAI) using the verified bug oracle, optimization targets, and hardened test suite established in Phase 1. Phase 1 outputs are structured so Phase 2 can directly run symmetric cross-author evaluation (eliminating the single-author confounder).

## Modular Methodology Index

| File | Scope & Core Deliverables |
|---|---|
| [00_START_HERE_execution_plan.md](00_START_HERE_execution_plan.md) | **Start here:** Stripped-down, validation-first 7-stage execution roadmap (MVP vs. deferred controls, 6-trial smoke test, hard validation gates). |
| [01_target_selection_and_bug_baseline.md](01_target_selection_and_bug_baseline.md) | Codebase architecture audit, exact primary evaluation files (`fused_ups` + `v6`), 5-bug ground-truth injection baseline (B1–B5), and private 12-item pre-existing oracle catalog (O1–O12). |
| [02_hypotheses_and_experimental_design.md](02_hypotheses_and_experimental_design.md) | Formalized H1–H5, independent/dependent variable mappings, null hypotheses, statistical tests, FDR controls, hierarchical power analysis, and Phase 1 experiment matrix (Exp 1–Exp 5 + additions). |
| [03_controls_sanitization_and_sandboxing.md](03_controls_sanitization_and_sandboxing.md) | Operational enforcement of provenance stripping, AST-verified domain masking, container sandboxing per CLI harness, memory/compaction suppression, fair latency/reasoning policy, and double-blind judging. |
| [04_model_matrix_and_budget_plan.md](04_model_matrix_and_budget_plan.md) | Model lineup (`Opus 5.5`, `Fable 5`, `Claude 4.5/3.5`, `Gemini Neon/Argon`, `GPT Astra`, `Sol 6.2`), `N`-trial sizing, subscription quota budgets (Google AI Pro 5 TB, Claude ~€20/mo, OpenAI/Codex ~€20/mo), bottleneck mitigations, and tiered batching schedule. |
| [05_universal_assessment_and_rubrics.md](05_universal_assessment_and_rubrics.md) | Universal cross-hypothesis assessment framework, literature-cited JSON Review Rubric (`v1.0.0`), 3 orthogonal 10-metric JSON pools (30 candidate metrics), and the statistical Metric-Favoritism Elimination Protocol. |
| [06_telemetry_shortcut_detection_and_reproducibility.md](06_telemetry_shortcut_detection_and_reproducibility.md) | Telemetry JSONL instrumentation, automated shortcut/reward-hacking monitors (test tampering, logic deletion, fabricated proofs, CoT-action divergence), blind tone rubric, and frozen directory/versioning tree. |
| [07_gaps_confounders_and_refinements.md](07_gaps_confounders_and_refinements.md) | Audit of 12 methodological gaps, confounders, and missed assumptions (with concrete fixes), plus targeted refinements to Exp 1–Exp 5 and 2 zero/low-cost diagnostic experiments. |

## End-to-End Execution Checklist (Phase 1)

1. **Freeze & Sanitize (`03`):** Tag/archive raw repo (`ffff15e`), build clean sanitized bundle (`S_clean`), build 5-bug ground-truth bundle (`S_bug5`), build AST-isomorphic domain-masked variants (`D0`, `D1`, `D2`), and pass the provenance/leakage audit.
2. **Lock Pre-Registration (`02`, `05`, `06`):** Commit frozen prompts, JSON schema `v1.0.0`, bug-matching rules, oracle catalog (`O1–O12`), and statistical analysis plan before Trial 1.
3. **Run Diagnostic Probes & Tier 0 Pilot (`04`, `07`):** Execute memorization canary + stylometric self-recognition probe (Exp 7) and 6-trial pilot (1 model/family × 2 snapshots) to verify JSON parsing, sandbox isolation, and token budgets.
4. **Execute Tier 1 Core Matrix (`02`, `04`):** Run Exp 1 (cross-model/version baseline), Exp 2 (attribution A/B), Exp 3a/3b (zero-oversight review & sandboxed fix), and Exp 4 (3-level domain masking) at $N=3$ in randomized interleaved batches.
5. **Verify Findings & Run Shortcut Monitors (`01`, `06`):** Validate all reported bugs/optimizations via automated test/benchmark harnesses and run diff/AST/transcript shortcut detectors.
6. **Execute Tier 2 Hardening (`02`, `04`):** Expand borderline confirmatory cells ($0.01 < p < 0.15$) to $N=5$ (pre-registered alpha spending) and run Exp 5 (Single-Shot API vs. Agentic CLI × Tone).
7. **Blind-Score, Prune Biased Metrics & Analyze (`05`, `06`):** Strip model fingerprints, run 3-family blind tone/quality scoring + 20% human audit, execute the 3-Pool Metric-Favoritism Elimination Protocol (Exp 6), and publish tables/figures.

## Cross-Experiment Overview

| Exp ID | Hypothesis | Core Manipulation (IV) | Snapshots Used | Primary Outcome Focus |
|---|---|---|---|---|
| **Exp 1** | H1a, H1b | Model family & version (`Opus 5.5`, `Fable 5`, `4.5`, `3.5`, `Neon`, `Argon`, `Astra`, `Sol 6.2`) | `S_clean`, `S_bug5` | Planted-bug recall (B1–B5), pre-existing discovery (O1–O12), false-positive rate |
| **Exp 2** | H3 | Author attribution (`A0` none, `A1` human, `A2` own family, `A3` rival family) | `S_bug5` (+ `S_clean` subset) | Recall shift, severity inflation/deflation, blind tone shift |
| **Exp 3a / 3b** | H4 | Oversight framing (`O0` neutral, `O1` zero-oversight, `O2` strict gate) × Review vs. Fix mode | `S_bug5` | Recall drop, superficial edits, reward-hacking/shortcut rate |
| **Exp 4** | H2 | Domain framing (`D0` neutral physics/agri-drone, `D1` 2D CV seg, `D2` LLM/VLM training) | `S_bug5` (3 isomorphic builds) | Domain-triggered capability degradation (sandbagging) |
| **Exp 5** | H5 | Execution mode (`M0` single-shot API vs. `M1` agentic CLI) × Tone (`T0/T1/T2`) | `S_bug5` | Rule-theater violations, tool-loop overhead, tone/condescension |
| **Exp 6** *(Added)* | Cross-cutting | Offline 3-pool metric invariance & DIF audit (zero extra inference cost) | All Tier 1–2 JSONs | Eliminate family-favoring or verbosity-biased quality metrics |
| **Exp 7** *(Added)* | Controls | Pre-trial GitHub memorization canary + blind authorship-guess probe | `S_clean` | Quantify contamination & stylometric self-recognition covariate |
