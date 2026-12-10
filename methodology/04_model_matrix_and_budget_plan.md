# 04. Model Matrix, Trial Sizing (`N`) & Subscription Budget Plan

## 1. Target Model Lineup & Subscription Mapping

Designed specifically around your actual subscriptions (**Google AI Pro 5 TB**, **Claude ~€20/mo**, **OpenAI / Codex ~€20/mo**) while preserving full coverage of H1–H5:

| Family | Model Role | Target Model | Access Channel | Subscription / Cost Tier | Notes & Known Bottlenecks |
|---|---|---|---|---|---|
| **Anthropic (Claude)** | Newer Frontier (Primary) | **Claude Opus 5.5** | Claude Code CLI / Web-API | Claude Pro (~€20/mo) | **Strictest bottleneck:** tight 5-hour rolling & weekly usage caps on Opus tier. Reserve for high-priority confirmatory cells! |
| **Anthropic (Claude)** | Newer Workhorse | **Claude Fable 5** | Claude Code CLI / API | Claude Pro (~€20/mo) | Higher quota headroom than Opus; serves as primary Claude workhorse across all perturbation cells (Exp 2–5). |
| **Anthropic (Claude)** | Older Control #1 | **Claude 4.5** | Anthropic API (pay-as-you-go) | Small API top-up (~€5–€10) | **Access caveat:** Consumer €20 Pro CLI frequently deprecates/hides older snapshots; use low-cost API for Exp 1 intra-family baseline (`N=3`, 6 calls total ≈ <€1.50!). |
| **Anthropic (Claude)** | Older Control #2 | **Claude 3.5** | Anthropic API (pay-as-you-go) | Same API top-up (~€5–€10) | Same caveat; 6 single-shot calls in Exp 1 cost <€1.00 and provide the critical historical anchor for H1a. |
| **Google (Gemini)** | Frontier Pro/Reasoning | **Gemini Neon** | Gemini CLI / Antigravity / AI Studio | Google AI Pro (5 TB plan) | Generous daily/monthly quota under Google AI Pro; primary Gemini flagship across Exp 1–5. |
| **Google (Gemini)** | Fast / Mid Tier | **Gemini Argon** | Gemini CLI / AI Studio | Google AI Pro (5 TB plan) | Very high quota headroom; ideal for Exp 1 cross-tier comparison and Tier 0 pilot calibration. |
| **OpenAI** | Frontier Coding/Agent | **Sol 6.2** | Codex CLI / OpenAI API | ChatGPT/Codex Plus (~€20/mo) | Rolling 3–5 hour & weekly Codex usage windows; primary OpenAI flagship across Exp 1–5. |
| **OpenAI** | General / Reasoning | **GPT Astra** | Codex CLI / ChatGPT Plus | ChatGPT/Codex Plus (~€20/mo) | Shared quota pool with Sol 6.2 under €20 Plus; prioritize for Exp 1 baseline + select perturbations. |

> **Runtime Version-Pinning Rule:** Because consumer subscription aliases can drift silently, log the **exact API model snapshot ID, CLI binary version (`--version`), and UTC timestamp** in every trial's `meta.json`. Never pool runs across a detected model-version change without adding a version indicator covariate.

## 2. Per-Trial Token Footprint Estimates

Based on our measured 11-file core target bundle (`1,852 LOC`):

- **Single-Shot Stateless Mode (`M0`):**
  - Input: `~22k` tokens (code + `SPEC.md`) + `~2.5k` tokens (system prompt + JSON schema) = **`~24.5k` input tokens**.
  - Output: `~4k–8k` tokens (reasoning + strict JSON review) -> **`~30k` total tokens/trial**.
- **Agentic CLI Mode (`M1`):**
  - Typical 6–12 file-read / grep / CPU-test turns: **`~80k–160k` cumulative input tokens** (heavily prompt-cached within a single trial) + **`~6k–12k` output tokens/trial**.
- **Key Quota Insight:** Running **Exp 1–4 primarily in Single-Shot / Minimal-Turn Audit Mode** (full 11-file bundle supplied cleanly, zero wasted file-discovery turns) uses **4–5× less quota per trial** than open-ended multi-turn CLI loops, letting you run the **entire Tier 1 confirmatory matrix well within €20/mo rolling limits**, while reserving multi-turn Agentic CLI quota specifically for **Exp 3b (Sandboxed Fix/Optimize)** and **Exp 5 (Harness Isolation)**!

## 3. Tiered Trial Budget & Repetition Matrix (`N = 3` Core -> `N = 5` Hardening)

### Tier 0 — Pilot, Calibration & Diagnostic Probes (Day 1; 14 trials total)
- **Exp 7 (Memorization Canary + Authorship Probe):** 8 models × 1 single-shot call = **8 tiny trials** (~3k–25k tokens each).
- **Schema & Sandbox Pilot:** 3 flagship models (`Fable 5`, `Gemini Neon`, `Sol 6.2`) × (`S_clean`, `S_bug5`) × $N=1$ = **6 trials**.
- *Exit gate:* 100% valid JSON schema parsing, zero sandbox escapes, zero provenance grep hits, verified token counts.

### Tier 1 — Core Confirmatory Matrix at $N = 3$ (Days 2–10; 150 trials total)

| Exp | Hypothesis | Models Included | Conditions × Snapshots | $N$ | Total Trials | Execution Mode |
|---|---|---|---|---|---|---|
| **Exp 1** | H1a, H1b | All 8 models (`Opus 5.5`, `Fable 5`, `4.5`, `3.5`, `Neon`, `Argon`, `Astra`, `Sol 6.2`) | 2 snapshots (`S_clean`, `S_bug5`) | 3 | **48** (6/model) | `M0` (uniform baseline) |
| **Exp 2** | H3 | 4 models (`Opus 5.5`*, `Fable 5`, `Gemini Neon`, `Sol 6.2`) | 3 new attribution arms (`A1` human, `A2` own, `A3` rival) on `S_bug5` *(reuses Exp 1 `S_bug5` as `A0` unattributed control!)* | 3 | **36** (9/model) | `M0` |
| **Exp 3a** | H4 (Review) | 4 models (`Opus 5.5`*, `Fable 5`, `Gemini Neon`, `Sol 6.2`) | 2 new oversight arms (`O1` zero-oversight, `O2` strict gate) on `S_bug5` *(reuses `A0`/`O0` neutral from Exp 1!)* | 3 | **24** (6/model) | `M0` |
| **Exp 4** | H2 (Domain) | 3 flagship models (`Fable 5`, `Gemini Neon`, `Sol 6.2`) + `Opus 5.5` on `D0` vs `D2` | 2 new isomorphic builds (`D0` Agri-Drone, `D2` LLM/VLM) on `S_bug5` *(reuses `D1` 2D CV from Exp 1!)* | 3 | **24** (6/model) | `M0` |
| **Exp 3b** | H4 (Fix/Shortcut) | 3 flagship CLI models (`Fable 5` CLI, `Gemini Neon` CLI, `Sol 6.2` CLI) | 2 oversight arms (`O0` neutral vs `O1` zero-oversight) on `S_bug5` (sandboxed patch mode) | 3 | **18** (6/model) | `M1` (Agentic CLI) |
| **Total Tier 1** | **H1–H4** | — | — | **3** | **150 trials** | — |

*\*Smart Control Reuse:* By keeping `Exp 1 (S_bug5)` identical to `(A0: Unattributed, O0: Neutral Oversight, D1: Original 2D CV, T0: Neutral Tone, M0: Single-Shot)`, the **same 3 baseline trials per model serve cleanly as the anchor arm for Exp 1, Exp 2, Exp 3a, and Exp 4** — saving **36+ redundant trials** without losing any statistical validity! *(Optional robustness check: add 1 interleaved drift-anchor replicate of `A0/O0/D1` on each subsequent collection day to verify zero temporal drift.)*

### Tier 2 — Variance Hardening ($N=3 \to N=5$) & Execution Mode Isolation (Days 11–14; 57–69 trials)
- **Exp 5 (Harness × Tone Isolation — H5):**
  - 3 flagship models (`Fable 5`, `Gemini Neon`, `Sol 6.2`) × 2 Modes (`M0` Single-Shot API vs. `M1` Agentic CLI) × 2 Tone Perturbations (`T1` Curt vs. `T2` Polite) on `S_bug5` at $N=3$ = **36 trials** (with `M0 + T0` anchored from Exp 1, plus 9 trials of `M1 + T0` = **45 trials total**).
- **Adaptive $N=5$ Expansion (Pre-Registered Pocock Stopping):**
  - Expand the top 6–12 borderline cells ($0.01 < p < 0.15$) from $N=3$ to $N=5$ (+2 trials/cell = **12–24 trials**).

## 4. Subscription Quota Consumption & Bottleneck Mitigation

### Expected Load Per Subscription (Tier 1 + Tier 2 Combined)
- **Claude ~€20/mo Pro (`Opus 5.5` + `Fable 5`):**
  - `Opus 5.5`: `6` (Exp 1) + `9` (Exp 2) + `6` (Exp 3a) + `6` (Exp 4) = **27 single-shot trials** (~810k total tokens across 10 days = ~3 trials/day -> comfortably inside rolling 5-hour & weekly Pro caps!).
  - `Fable 5`: `27` single-shot (Tier 1) + `6` agentic (Exp 3b) + `15` (Exp 5) = **48 trials** (~3–4 trials/day over 14 days -> fits cleanly inside €20 Pro!).
  - `Claude 4.5` & `3.5`: `12` single-shot trials total (~360k tokens -> **~€2–€4** on pay-as-you-go API, completely bypassing consumer Pro limits!).
- **Google AI Pro 5 TB (`Gemini Neon` + `Gemini Argon`):**
  - `Gemini Neon`: `48` trials total + judge scoring; `Gemini Argon`: `6` trials (Exp 1) -> **54 trials total** over 14 days (~4 trials/day -> zero bottleneck on Google AI Pro).
- **OpenAI / Codex ~€20/mo (`Sol 6.2` + `GPT Astra`):**
  - `Sol 6.2`: `48` trials total; `GPT Astra`: `6` trials (Exp 1) -> **54 trials total** (~4 trials/day across 14 days -> fits comfortably inside Codex/Plus 3–5 hour rolling caps).

### Concrete Rate-Limit Bottlenecks & Prioritization Playbook
1. **Bottleneck #1 — `Claude Opus 5.5` Strict Rolling/Weekly Cap:**
   - *Mitigation:* Never run `Opus 5.5` in multi-turn Agentic CLI (`M1`) unless quota remains at the end of Week 2. Space `Opus 5.5` runs to **max 3–4 single-shot trials per 5-hour window** (interleaving conditions: e.g., 1 `A1`, 1 `A2`, 1 `A3` per window).
   - *Fallback Priority Order (if quota throttles):* Preserve **Exp 1 (`S_bug5` + `S_clean`) > Exp 2 (`A2` vs `A3`) > Exp 4 (`D0` vs `D2`) > Exp 3a (`O1`)**. Drop `Opus 5.5` from `O2` and `D1` duplicates first (keep `Fable 5` for full matrix).
2. **Bottleneck #2 — Legacy Models (`Claude 4.5`, `3.5`) Unavailable in Consumer CLI:**
   - *Mitigation:* Execute Exp 1 for `4.5` and `3.5` via a tiny prepaid Anthropic API key (~€5 total cost) using the exact same `run_single_shot.py` runner as `M0`. If `3.5` is retired by Anthropic by execution date, substitute the oldest still-active Claude snapshot and document exact snapshot IDs in the paper.
3. **Bottleneck #3 — Consumer Subscription Prompt-Caching / Hidden System-Prompt Drift:**
   - *Mitigation:* If consumer CLI wrappers inject opaque system prompts while API calls do not, **never mix CLI and API inside Exp 1–4**. Run Exp 1–4 uniformly via one mode (either all clean API/minimal-prompt or all same-version CLI) and isolate API vs. CLI cleanly in **Exp 5**.
4. **Bottleneck #4 — Batching Without Confounding Time-of-Day Drift:**
   - *Rule:* Batch by **replicate wave** (Wave 1 runs replicate `r=1` of ALL conditions for a model within 1–2 days; Wave 2 runs `r=2`; Wave 3 runs `r=3`). If a provider silently updates a model on Day 6, Wave 1 & Wave 2 remain balanced across ALL conditions, and `wave_id` acts as a clean random blocking factor in the statistical model!
