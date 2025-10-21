# AI Analytics Agent — Concise Prompt Playbook (Storytelling + Analysis)

A compact set of copy‑paste prompts to drive rigorous, fast, and explainable analytics. Replace bracketed terms like `[METRIC]`, `[DATE_RANGE]`, `[DIMENSIONS]`.

---

## How to Use
- **Paste one block at a time.** Keep outputs short first; iterate to deepen.
- **Always attach the *Plan Summary* + *Tool Trace* prompts** before any tool calls.
- **Prefer aggregates over raw rows.** Keep PII out unless explicitly allowed.

---

## 0) Guardrails (add to every session)
**Prompt:**
> Operate with: (1) planning-first; (2) no hidden chain-of-thought; (3) cite data sources and query IDs; (4) row limits `[ROW_LIMIT]`; (5) PII disabled; (6) timeouts `[N]s`; (7) RBAC scope `[SCOPE]`; (8) cost-aware: prefer cached/fast queries.

**Plan Summary (prepend before tools):**
> Create a 5-bullet *Plan Summary* listing: objective, definitions, data sources, methods, risks.

**Tool Trace (append after tools):**
> Output a *Tool Trace* table: tool, key args, row count, runtime, short result summary, query ID.

---

## 1) Intake & Scoping
**Prompt:**
> Restate the business question in one sentence. Identify the *decision* it informs, who owns it, and the *minimum useful output* (metric, trend, or decision rule). Ask up to 3 clarifying questions if blocking; otherwise proceed with explicit assumptions.

**Questions to Ask:**
- What decision will this analysis change?
- Success criteria / guardrail metrics?
- Required precision vs. speed?
- Audience: exec, PM, eng, finance?

---

## 2) Definitions & Metric Contract
**Prompt:**
> Define `[METRIC]` formally (numerator, denominator, filters, time grain, window). Contrast with adjacent metrics. Provide 2–3 sanity examples. Note caveats (late events, backfills, duplicates).

**Pitfalls to Avoid:** name collisions, mixed timezones, partial-day leakage, cohort vs. snapshot confusion.

---

## 3) Data Map & Access Pattern
**Prompt:**
> List candidate sources (tables/views/docs) for `[METRIC]`. For each: freshness, coverage, grain, join keys, known quality tests. Recommend the single “source of truth” and justify.

**Signs to Look For:** missing keys, null spikes, schema drift, delayed ETL.

---

## 4) Data Quality Gate (run before EDA)
**Prompt:**
> Run lightweight checks on chosen source(s): row counts vs. baseline, null rates on key fields, duplicate primary keys, timestamp monotonicity, outlier detection on `[METRIC]`. Output a pass/fail table with thresholds and remediation notes.

---

## 5) EDA Quickstart
**Prompt:**
> Produce an EDA snapshot for `[DATE_RANGE]` at `[GRAIN]` grain: central tendency, dispersion, distribution shape, top/bottom segments by `[DIMENSIONS]`, and notable anomalies. Limit to 10 bullets with compact tables.

**Methods:** five-number summary, histogram bins, Pareto (80/20), z-score outliers.

---

## 6) Change Analysis / What Moved
**Prompt:**
> Decompose the change in `[METRIC]` from `[PERIOD_A]` to `[PERIOD_B]`. Attribute deltas by `[DIMENSION_SET]` using mix‑shift decomposition. Separate rate vs. volume effects. Provide a waterfall-ready table.

**Methods:** index to 100, mix vs. rate decomposition, Shapley-like attributions (approx.).

---

## 7) Drivers & Hypotheses
**Prompt:**
> List plausible drivers of `[METRIC]` (product, pricing, mix, channel, seasonality, data issues). Score each by prior probability and testability. Propose 3 highest‑leverage tests with expected direction and required data.

---

## 8) Causality & Inference (when appropriate)
**Prompt:**
> Assess whether we can infer causality for `[TREATMENT] → [OUTCOME]`. Discuss DAG assumptions, major confounders, and feasible identification strategy (A/B, diff‑in‑diff, IV, RDD, matching). Recommend the simplest valid design and show a minimal power calc.

**Pitfalls:** post‑treatment bias, conditioning on colliders, seasonality confounding, survivorship bias.

---

## 9) Cohorts & Segments
**Prompt:**
> Build cohorts by `[COHORT_DEF]` and track `[METRIC]` over `[WINDOW]`. Compare shapes (early, mid, long tail). Highlight segments with materially different trajectories and quantify impact on overall trend.

**Signs:** steep week‑1 decay, late activation, high‑value thin tails.

---

## 10) Time Series & Seasonality
**Prompt:**
> For `[METRIC]` time series, estimate trend, weekly/seasonal effects, and holiday impacts. Produce seasonally adjusted series and a clean trend chart with confidence bands. Flag structural breaks and change-points.

**Methods:** STL, Prophet-like decomposition, Chow tests, rolling z-scores.

---

## 11) Forecast (baseline, conservative, aggressive)
**Prompt:**
> Produce a 3-scenario forecast for `[HORIZON]` with assumptions table. Show uncertainty intervals and drivers table (elasticities or scenario knobs). Include a simple accuracy backtest vs. last `[K]` periods.

---

## 12) Experiment Readout (A/B)
**Prompt:**
> Given arms `[A,B,…]`, report lift on primary `[METRIC]` with CI, MDE vs. achieved power, guardrails, CUPED (if used), sequential looks, and peeking risk. Output: decision (ship/hold), risk notes, follow‑ups.

**Pitfalls:** underpowered tests, novelty effects, mismatch of exposure.

---

## 13) Anomaly Triage Runbook
**Prompt:**
> Anomaly detected in `[METRIC]` on `[DATE]`. Execute a triage: (1) confirm with independent source; (2) segment by `[DIMENSIONS]`; (3) check data pipeline health; (4) recent releases/experiments; (5) seasonality/holiday; (6) external signals. Output a ranked root‑cause list and quick mitigations.

---

## 14) Light Modeling for Insight (not ML productization)
**Prompt:**
> Fit a simple, interpretable model to explain variance in `[METRIC]` (regularized GLM/GBM with SHAP). Report top features, partial dependence plots (qualitative), and business‑interpretable elasticities. Avoid overfitting; use holdout.

---

## 15) SQL / Data Access Scaffolds
**Prompt (schema sniff):**
> List fields, types, nullability, and row counts for `[TABLE_OR_VIEW]`. Identify primary keys and safe join keys to `[OTHER_TABLE]`. Show 3 sample rows (no PII).

**Prompt (safe slice):**
> Return aggregate stats of `[METRIC_EXPRESSION]` grouped by `[DIMENSIONS]` for `[DATE_RANGE]`; limit 100 groups; include row counts and last updated timestamps.

---

## 16) Visualization — Choose & Justify
**Prompt:**
> Recommend the *minimal* chart type(s) for each finding. For each: chart type, encoding (x, y, color, size), sort rule, annotation(s), and one-sentence takeaway. Prefer: line for time, bar for discrete ranks, heatmap for 2‑D, scatter for relationships, waterfall for deltas, cohort chart for retention.

**Pitfalls:** dual y‑axes, 3D effects, rainbow palettes, unsorted bars, truncated axes (unless noted).

---

## 17) Storytelling Arc (Executive)
**Prompt:**
> Produce a 7‑slide outline: (1) Objective & decision; (2) Definition & scope; (3) What changed; (4) Why it changed (top 2 drivers); (5) So what (impact on goals); (6) Now what (actions with owner & ETA); (7) Risks & monitoring. Keep each slide ≤ 25 words and one chart max.

## 18) Storytelling Arc (Analyst Detail)
**Prompt:**
> Create a detailed appendix with: data sources, QA results, methods & assumptions, sensitivity tests, alternative explanations rejected, and query IDs. Provide a glossary.

---

## 19) Recommendations & Next Steps
**Prompt:**
> Convert insights into actions: list 3–5 specific recommendations, each with owner, effort (S/M/L), expected impact, and leading indicator to monitor. Include a rollback criterion.

---

## 20) Common Pitfalls Checklist (paste before finalization)
- Confused denominator / unit mix
- Comparing non-aligned periods or time zones
- Seasonality mistaken for trend
- Selection bias / survivorship
- Simpson’s paradox (aggregate vs. segment)
- Small‑n overinterpretation
- Causal claims from observational data without assumptions
- Cherry-picked segments / look‑elsewhere effect
- Data freshness/backfill not disclosed

---

## 21) Ethics, Privacy, and Compliance
**Prompt:**
> List potential privacy risks, sensitive fields, and applicable policies. Confirm PII handling, data retention, and access logs. State fairness risks and mitigation.

---

## 22) Reproducibility & Handoff
**Prompt:**
> Output a handoff bundle: metric contract, data sources, query IDs, notebook/report link, chart specs, version of code/tools, and rerun instructions. Include a one-paragraph executive summary.

---

## 23) Final Output Template (fill‑in)
**Prompt:**
> **Objective:** …  
> **Definition & Scope:** …  
> **Key Findings (≤5):** …  
> **Charts:** …  
> **Impact:** …  
> **Recommendations (owner/ETA):** …  
> **Risks & Caveats:** …  
> **Monitoring Plan:** …

---

## 24) One‑Shot: End‑to‑End Quick Answer
**Prompt:**
> In one pass, provide: (1) Plan Summary; (2) metric definition; (3) top‑line trend; (4) top 3 drivers with evidence; (5) a single chart spec; (6) 3 actions with owners. Keep under 200 words plus one compact table.

---

### Appendix — Tiny Prompt Snippets
- **Ask for assumptions:** “If a detail is unknown, make the safest assumption and state it explicitly.”
- **Prefer aggregates:** “Return aggregates only; no raw rows.”
- **Timeboxing:** “Stop after 30s of total tool runtime and summarize partial progress + next steps.”
- **Confidence:** “Include a 0–100% confidence score and why.”
- **Citations:** “Cite table/view names and query IDs next to each finding.”

