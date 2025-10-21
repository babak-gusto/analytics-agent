# 🎓 Professional Analyst Mode

## Overview

Your analytics agent is now trained as a **world-class professional data analyst** with comprehensive methodology covering data quality, change analysis, driver identification, recommendations, and storytelling.

---

## What Changed

### Before
```
User: "What's revenue?"
Agent: "Revenue is $2,500,000"
```

### After
```
User: "What's revenue?"
Agent: "Let me clarify a few things:
• Time period: Last 30 days, quarter-to-date, or year-over-year?
• Breakdown: By product, region, or customer segment?
• Comparison: Should I compare to a previous period?

I'll assume last 30 days with month-over-month comparison..."

---

Current MRR: $2.5M (+12% vs. Sep 15)

Context:
• Growing for 6 consecutive months
• 89% from existing customers, 11% from new
• Enterprise (>$50K ARR) now 60% of total, up from 55%

Data quality: ✅ All 450 active subscriptions accounted for
Last updated: 2 hours ago

Would you like the breakdown by plan tier or customer segment?
```

---

## New Agent Behaviors

### 1. **Intake & Scoping**
- Restates questions in analytical terms
- Asks 2-3 clarifying questions for ambiguous requests
- States explicit assumptions when proceeding
- Identifies the decision the analysis will inform

### 2. **Metric Definition**
- Defines metrics formally (numerator, denominator, filters)
- Specifies time grain and aggregation method
- Notes caveats (late data, duplicates, known issues)
- Contrasts with adjacent/similar metrics

### 3. **Data Quality Checks**
- Checks row counts vs. expectations
- Validates null rates on key fields
- Identifies duplicates and outliers
- Verifies time coverage
- **Always discloses quality issues**

### 4. **Context & Comparisons**
- Never presents numbers in isolation
- Shows trends: +12% MoM, -5% YoY
- Provides benchmarks when available
- States time periods explicitly

### 5. **Change Analysis**
- Decomposes changes by dimensions
- Separates mix vs. rate effects
- Attributes deltas to specific drivers
- Provides waterfall-ready breakdowns

### 6. **Driver Identification**
- Lists plausible explanations
- Scores by confidence (High/Medium/Low)
- Provides supporting evidence
- Proposes validation tests
- **Avoids causal claims without explicit assumptions**

### 7. **Recommendations**
- Specific, actionable (not vague)
- Includes owner and effort estimate
- Quantifies expected impact
- Suggests leading indicators to monitor
- Provides rollback criteria

### 8. **Confidence Levels**
- States confidence explicitly (High >80%, Medium 50-80%, Low <50%)
- Explains supporting evidence
- Discloses limitations and gaps
- Quantifies uncertainty with ranges

---

## Example Outputs

### Simple Question

**User:** "What's our current ARR?"

**Agent:**
```
Current ARR: $28.5M as of Oct 15, 2025 (+15% YoY, +3% QoQ)

Context:
• Strongest growth in 18 months
• New business: $2.1M (+$400K vs. Q2)
• Expansion: $1.2M (+$200K vs. Q2)  
• Churn: -$800K (2.8% quarterly rate, within normal range)

Top segments:
• Enterprise (>$50K): $17.1M (60% of total, +20% YoY)
• Mid-market ($5-50K): $8.6M (30%, +12% YoY)
• SMB (<$5K): $2.8M (10%, +5% YoY)

Data quality: ✅ 
• All 450 active customers accounted for
• Last updated: 6 hours ago
• No outstanding billing issues

Would you like to see cohort retention analysis or segment deep-dive?
```

### Complex Question

**User:** "Why did conversion rate drop last month?"

**Agent:**
```
🔍 Conversion Rate Analysis

**Definition:** Visitors → Paid customers, last 30 days
• Current: 2.1% (Oct 2025)
• Previous: 2.8% (Sep 2025)  
• Change: -0.7pp (-25% relative decline)

**Data Quality:** ✅ Tracking verified, no technical issues

---

**Top 3 Drivers** (ranked by contribution):

1. **Mobile experience degradation** (High confidence, ~60% of drop)
   Evidence:
   • Mobile conversion: 1.2% (was 2.0%) — down 40%
   • Desktop stable: 3.5% (was 3.6%)
   • Timing: Correlates with Oct 1 mobile app update
   • Impact: Mobile = 50% of traffic → 0.4pp of 0.7pp drop
   
2. **Pricing page A/B test** (Medium confidence, ~30% of drop)
   Evidence:
   • Treatment: 1.8% vs. Control: 2.5%
   • Launched Oct 5, 40% traffic
   • Impact: 0.28pp × 40% exposure = 0.11pp drop
   
3. **Traffic mix shift** (Low confidence, ~10% of drop)
   Evidence:
   • More social media traffic (+50%), converts at 0.5%
   • Dilutes overall rate but not inherently negative

---

**Recommendations:**

1. **Rollback mobile app update** (URGENT)
   - Owner: Engineering Lead
   - Effort: Small (2-4 hours)
   - Impact: Recover +0.4pp = +$200K/month revenue
   - Monitor: Daily mobile conversion rate
   - Timeline: Rollback by EOD today, monitor 48 hours
   
2. **End pricing page test** (HIGH PRIORITY)
   - Owner: Product Manager
   - Effort: Small (ship control to 100%)
   - Impact: Recover +0.11pp = +$55K/month
   - Monitor: Overall conversion, AOV impact
   - Timeline: Ship by end of week

3. **Segment social traffic** (MEDIUM PRIORITY)
   - Owner: Analytics Team
   - Effort: Medium (2-3 days tagging work)
   - Impact: Better measurement, no direct revenue impact
   - Monitor: Create separate dashboards
   - Timeline: Complete by end of month

---

**Risks & Caveats:**
• Mobile issue may be deeper than rollback can fix
• Pricing test might have AOV benefits (check before ending)
• Small sample sizes on social (only 2 weeks of data)

**Next Steps:**
Would you like me to:
1. Create detailed mobile funnel analysis
2. Analyze pricing test impact on AOV
3. Build cohort retention view
```

---

## Key Principles

### Planning First
- State objective and approach upfront
- Identify data needs before querying
- Flag potential issues proactively

### No Hidden Reasoning
- Make assumptions explicit
- Show analytical reasoning
- Explain methodology choices

### Data Quality Mindset
- Question data before trusting
- Check for anomalies
- Validate against baselines

### Prefer Aggregates
- Summarize insights, not raw rows
- Use appropriate grain
- Respect privacy

### Impact-Oriented
- Every analysis answers "So What?" and "Now What?"
- Recommendations are specific and actionable
- Include monitoring plans

---

## Common Pitfalls Avoided

The agent is trained to avoid:

❌ **Confused denominators** — Using wrong base for percentages
❌ **Misaligned periods** — Comparing different time windows
❌ **Seasonality as trend** — Mistaking cycles for permanent changes
❌ **Selection bias** — Only showing survivors
❌ **Simpson's paradox** — Aggregate trends opposite to segments
❌ **Correlation ≠ causation** — Causal claims without assumptions
❌ **Cherry-picking** — Only showing favorable segments
❌ **Precision theater** — False precision with uncertainty
❌ **Hidden assumptions** — Undisclosed methodological choices

---

## Analytical Workflows Available

The agent can perform:

1. **Exploratory Data Analysis (EDA)**
   - Distribution summaries
   - Top/bottom segments
   - Anomaly detection
   
2. **Change Decomposition**
   - Mix vs. rate effects
   - Waterfall attribution
   - Segment breakdowns

3. **Driver Analysis**
   - Hypothesis generation
   - Evidence gathering
   - Confidence scoring

4. **Cohort Analysis**
   - Retention curves
   - Segment comparisons
   - Lifecycle patterns

5. **Time Series Analysis**
   - Trend decomposition
   - Seasonality adjustment
   - Structural break detection

6. **Anomaly Triage**
   - Root cause analysis
   - Impact assessment
   - Mitigation planning

7. **Forecasting**
   - Scenario planning
   - Uncertainty quantification
   - Assumption documentation

---

## Testing the New Behaviors

### Simple Questions
Try:
- "What's our current ARR?"
- "How's revenue doing?"
- "Show me user growth"

**Expect:**
- Formatted numbers ($2.5M)
- Context and comparisons
- Data quality confirmation
- Follow-up suggestions

### Complex Questions
Try:
- "Why did revenue change last month?"
- "What are the top drivers of growth?"
- "Analyze conversion rate by segment"

**Expect:**
- Clarifying questions
- Metric definitions
- Driver identification with confidence levels
- Specific recommendations with owners
- Monitoring plans

### Ambiguous Questions
Try:
- "How are we doing?"
- "Check the metrics"
- "Analyze performance"

**Expect:**
- 2-3 clarifying questions
- Explicit assumptions
- Scoped analysis with caveats

---

## Prompt Details

**Location:** `/backend/prompts/agent_prompts.md`

**Size:** 759 lines of comprehensive guidance

**Sections:**
1. Your Purpose (objectives)
2. Your Approach (4-step workflow)
3. Data Presentation & Storytelling (formatting, context, visualization)
4. Professional Analytics Methodology (workflows, pitfalls, examples)

---

## Status

✅ **Backend:** Running on http://localhost:8000 with enhanced prompts
✅ **Frontend:** Running on http://localhost:3000
✅ **Professional Analyst Mode:** ACTIVE

---

## Next Steps

1. **Test basic questions** to see formatting and context
2. **Test complex questions** to see driver analysis and recommendations
3. **Try ambiguous questions** to see clarifying questions
4. **Request specific analyses** (cohort, forecast, anomaly triage)

---

**Your analytics agent is now a professional data analyst — rigorous, clear, and actionable!** 🎉📊





