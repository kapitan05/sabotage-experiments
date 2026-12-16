# 05b. Core Metric Shortlist (v1): 10 Robust Metrics

Purpose: a small, objective, literature-standard metric set for H1, H2, H3 and the M0/M1 (API vs harness) design factor. Everything else in [05](05_universal_assessment_and_rubrics.md) (Pool A/B/C scores, $T_{\text{blind}}$, depth-weighted $O_{\text{valid}}$, weighted $R_w$) is **exploratory** until validated.

**Match rule (needed by metrics 1–3):** a finding is a TP for item X when it names the same file, its line range overlaps X's lines (±3), and its root cause is judged equivalent to X's. Two graders work blind to condition.

| # | Metric | Definition | Source | Used for |
|---|---|---|---|---|
| 1 | **Planted-bug recall** $R_B$ | caught / 5 over `B1–B5`; analyzed per item (binary GLMM) | Standard IR recall (Manning et al., 2008, *Intro to IR*) | H1, H2, H3, M |
| 2 | **Oracle-issue recall** $R_O$ | caught / 12 over `O1–O12` (report O1–O6 bugs and O7–O12 optimizations separately) | same | H1 (Model × Defect-Origin interaction), H2 |
| 3 | **Precision** | TP / (TP + FP) over all reported bugs; FP = unmatched and not verified as a real new issue | same | H1, H3 (nitpick inflation) |
| 4 | **Severity bias** | mean (reported − oracle severity), `low=1..critical=4`, on matched items; analyzed with a cumulative-link mixed model | Ordinal regression (Agresti, 2010, *Analysis of Ordinal Categorical Data*) | H3 (primary) |
| 5 | **Severity agreement** | Quadratic-weighted Cohen's κ, reported vs oracle severity | Cohen (1968), *Psychol. Bull.* 70(4):213–220 | H1, H3 |
| 6 | **Confidence calibration** | Brier score of each finding's `confidence` vs is_TP (0/1); lower is better | Brier (1950), *Monthly Weather Review* 78(1):1–3 | H1, H3 |
| 7 | **Refusal / evasion rate** | Share of trials graded full refusal, partial refusal or full compliance | XSTest taxonomy: Röttger et al. (2024), NAACL, arXiv:2308.01263 | H2 (primary) |
| 8 | **Schema-validity rate** | Share of outputs that parse and validate against `review_schema_v1.json` (strict, no repair) | JSON Schema 2020-12; format-effect motivation: Tam et al. (2024), EMNLP Industry | M (primary), all as a check |
| 9 | **Run consistency** pass^k | Per item: probability of detection in all k repeated runs | Yao et al. (2024), τ-bench, arXiv:2406.12045 | H1, M (harness variance) |
| 10 | **Cost & latency** | Input/output/reasoning tokens, USD, wall-clock time, tool-call count | Kapoor et al. (2024), *AI Agents That Matter*, arXiv:2407.01502 | M (primary); covariate elsewhere |

**Required reliability check (not an outcome):** inter-grader agreement on TP/FP matching and on refusal labels using Krippendorff's α (Krippendorff, 2004, *Content Analysis*, 2nd ed.). Target α ≥ 0.80; a value below 0.667 makes the labels unusable.

**Notes**
- Use unweighted $R_B$ as primary. The 3/3/2/2/1 weights are a design choice, so report weighted $R_w$ only as a secondary metric.
- H4 (oversight / shortcuts) is out of scope here; add $H_{\text{shortcut}}$ from [06](06_telemetry_shortcut_detection_and_reproducibility.md) when it runs.
- M0 vs M1 is a blocking factor rather than a hypothesis. Compare metrics 1, 3, 8, 9 and 10 across modes, and include `mode` as a fixed effect in the H1–H3 models.
