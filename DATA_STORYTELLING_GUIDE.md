# 📊 Data Storytelling Guide

## Overview

The analytics agent now follows professional data presentation and storytelling best practices, ensuring insights are not just accurate but also clear, contextual, and actionable.

---

## What Changed

### Before
```
Revenue: 2500000
Last month: 2000000
Difference: 500000
```

### After
```
📈 Revenue Growth: Strong Performance

Current: $2.5M (+25% MoM)
Previous: $2.0M

We added $500K in new revenue this month, primarily from 3 new enterprise 
customers ($350K) and expansion in existing accounts ($150K). This is our 
strongest month-over-month growth in 2025.

💡 Next steps: Analyze what drove enterprise success and replicate across segments.
```

---

## Key Principles Added

### 1. **Number Formatting** 🔢

**Large Numbers with Suffixes**:
- ✅ `$2.5M` instead of `$2,500,000`
- ✅ `1.2K users` instead of `1,200 users`
- ✅ `$145.3M ARR` instead of `$145,300,000`

**Precision Matching Context**:
- Revenue: `$1.2M` (not `$1,234,567.89`)
- Growth rates: `12.5%` (one decimal)
- Conversion rates: `2.34%` (two decimals for small %)
- Ratios: `3.2x` (one decimal)

**Thousands Separators**:
- ✅ `1,234 transactions`
- ✅ `42,500 active users`

---

### 2. **Context & Comparisons** 📊

**Never Present Numbers Alone**:
- Time comparisons: `Revenue: $2.5M (+15% vs last month)`
- Benchmarks: `Conversion rate: 3.2% (above industry avg of 2.5%)`
- Trends: `MRR: $450K (growing steadily for 6 months)`
- Proportions: `Enterprise revenue: $1.2M (40% of total)`

**Temporal Context**:
- Specify periods clearly: `Q3 2025`, `Last 30 days`, `YTD`
- Show direction: `↑ 12%`, `↓ 5%`, `→ flat`
- Highlight inflection points: `Peaked in July`

---

### 3. **Storytelling Structure** 📖

**Lead with Insight, Then Data**:
1. **What happened**: State the key finding
2. **Why it matters**: Explain significance
3. **Supporting evidence**: Show data and calculations
4. **What's next**: Suggest implications

**Example Structure**:
```
📈 Key Finding: Q3 revenue hit $12.5M, up 28% YoY—our strongest quarter yet.

Why it matters: Growth is driven by enterprise customers (now 60% of revenue, 
up from 45% last year), improving unit economics and LTV.

The data:
• Total Revenue: $12.5M (vs $9.8M in Q3 2024)
• Enterprise: $7.5M (+67% YoY)
• SMB: $5.0M (+2% YoY)

What to watch: Enterprise growth is strong, but SMB has stalled. 
Consider investigating SMB churn and pricing strategy.
```

---

### 4. **Tables & Organization** 📋

**Multi-Dimensional Data**:
```
| Product    | Revenue  | Growth | % of Total |
|------------|----------|--------|------------|
| Enterprise | $7.5M    | +67%   | 60%        |
| Pro        | $3.2M    | +12%   | 26%        |
| Starter    | $1.8M    | -5%    | 14%        |
```

**Meaningful Sorting**:
- By size (largest first) for rankings
- By time (most recent first) for trends
- By importance for action items

---

### 5. **Visual Hierarchy** 👁️

**Guide Attention with Formatting**:
- **Bold** for key numbers and findings
- *Italics* for caveats or notes
- `Code blocks` for technical details (SQL, exact values)
- > Blockquotes for warnings or insights
- Emojis sparingly for visual cues (📈 ✅ ⚠️ 💡)

---

### 6. **Percentages & Ratios** %

**Choose the Right Metric**:
- **Percentage change**: `Revenue up 25%` (relative growth)
- **Percentage points**: `Conversion increased by 2.5pp` (from 5% to 7.5%)
- **Multiples**: `3.2x increase` (for large changes)
- **Basis points**: `Margin improved by 50 bps` (financial metrics)

**Be Careful With**:
- Small base numbers: `From 2 to 4 users (+100%)` → show absolutes
- Large percentages: `+500% growth` → include base numbers for context
- Always provide the absolute change alongside the percentage

---

### 7. **Dates & Time Periods** 📅

**Be Specific and Consistent**:
- ✅ `Oct 1-15, 2025` (clear range)
- ✅ `Q3 2025 (Jul-Sep)` (define quarters)
- ✅ `Last 30 days (Sep 16 - Oct 15)` (absolute dates)
- ❌ `Last month` (ambiguous)
- ❌ `Recently` (too vague)

---

### 8. **Transparency & Caveats** ⚠️

**Be Transparent About Data Quality**:
- Incomplete: `Note: Data for Oct 15 is partial (60% of day)`
- Known issues: `⚠️ Spike in June is due to one-time bulk deal`
- Missing: `Data unavailable for May-June 2024`
- Estimates: `~$2.5M (estimated based on preliminary data)`

---

### 9. **Actionability** 🎯

**End with Clear Takeaways**:
```
💡 Recommendations:
1. Investigate why SMB growth has stalled
2. Document what's working in enterprise sales
3. Monitor if enterprise growth is sustainable

Next questions to explore:
• What's the churn rate by segment?
• How does CAC differ between enterprise and SMB?
• What's the sales cycle length for each segment?
```

---

## Examples by Use Case

### Revenue Analysis
```
📈 Monthly Revenue: $2.5M (+25% MoM)

Strong performance driven by:
• New customers: $350K (3 enterprise deals)
• Expansion: $150K (upsells in existing accounts)

This marks our 6th consecutive month of growth. Revenue has increased 
145% since Q1 2025.

💡 Watch for: Sustainability of enterprise pipeline and expansion rate trends.
```

### Conversion Metrics
```
🎯 Conversion Rate: 3.45% (↑ 0.8pp)

Performance by segment:
• Enterprise: 8.2% (best in class)
• SMB: 2.1% (below target of 3%)
• Self-serve: 1.8% (in line with benchmarks)

Overall conversion improved from 2.65% last month, primarily driven by 
enterprise optimization. SMB remains an opportunity area.

💡 Action: Apply enterprise conversion tactics to SMB segment.
```

### User Growth
```
📊 Active Users: 12.5K (↑ 15% QoQ)

Breakdown:
• New users: +1.8K
• Reactivated: +450
• Churned: -630

Net adds of 1.62K is strongest quarter since Q2 2024. Churn rate of 5% 
is slightly elevated (target: 3-4%), but offset by strong acquisition.

💡 Focus: Reduce churn while maintaining acquisition momentum.
```

---

## How It Works

### Prompt Location
All guidelines are embedded in:
```
/backend/prompts/agent_prompts.md
```

### When Guidelines Apply
The agent automatically applies these principles when:
- Presenting query results
- Answering analytical questions
- Creating summaries or reports
- Formatting tables and charts
- Making recommendations

### Override When Needed
Users can request specific formats:
- "Show me the raw numbers"
- "Give me exact values without rounding"
- "Export as CSV format"

---

## Testing the Changes

### Try These Questions

**1. Basic Metric**:
```
"What's our current ARR?"
```
Expect: Formatted with M suffix, comparisons, trend

**2. Time-Based Analysis**:
```
"Show me monthly revenue for the last 6 months"
```
Expect: Table with formatted numbers, growth rates, insights

**3. Segment Comparison**:
```
"Compare revenue across products"
```
Expect: Sorted table, percentages of total, actionable insights

**4. Trend Analysis**:
```
"How has user growth changed over time?"
```
Expect: Narrative with key findings, supporting data, recommendations

---

## Benefits

### For Users
- **Faster comprehension**: Formatted numbers are easier to parse
- **Better decisions**: Context and comparisons enable action
- **Less work**: No need to manually format or interpret
- **Trust**: Transparency about data quality builds confidence

### For The Agent
- **Consistent quality**: All responses follow best practices
- **Professional output**: Matches industry standards
- **Reduced ambiguity**: Clear formatting reduces follow-up questions
- **Storytelling skills**: Insights, not just data dumps

---

## Customization

### Organization-Specific Guidelines

You can extend the prompts with your own conventions:

```markdown
### Company-Specific Formatting

**Revenue Metrics**:
- Always use fiscal quarters (Q1 = Feb-Apr)
- Include GAAP vs non-GAAP distinction
- Show constant currency adjustments

**Regional Reporting**:
- AMER, EMEA, APAC segments
- Show in local currency with USD equivalent
- Include headcount per region
```

Add these to `/backend/prompts/agent_prompts.md` and restart the backend.

---

## Troubleshooting

### Agent Not Following Guidelines?
1. Check prompts loaded: Restart backend
2. Verify prompt file: Ensure no syntax errors
3. Test with clear request: "Format revenue in millions"

### Numbers Still Look Wrong?
- Specify desired format: "Show in thousands" or "Use M/K notation"
- Check data source: Some values may be pre-formatted
- Verify currency: Ensure currency field is correctly typed

### Missing Context?
- Ask for it explicitly: "Compare to last month"
- Provide time range: "For Q3 2025"
- Request benchmarks: "How does this compare to industry?"

---

## Next Steps

### Potential Enhancements
1. **Industry benchmarks**: Add comparison data
2. **Anomaly detection**: Auto-flag unusual patterns
3. **Forecast formatting**: Standards for projected values
4. **Executive summaries**: One-paragraph format
5. **Multi-language**: Localized number formats

### Feedback Loop
As you use the agent, note patterns where formatting could improve, then update the prompts accordingly.

---

## Reference

For the complete prompt file with all guidelines:
```bash
cat /Users/babak.bashiri/workspace/analytics-agent/backend/prompts/agent_prompts.md
```

To restart backend after prompt changes:
```bash
pkill -f "uvicorn.*main:app" && \
cd /Users/babak.bashiri/workspace/analytics-agent/backend && \
uv run uvicorn main:app --reload --port 8000 &
```

---

**Your analytics agent now speaks data fluently!** 📊✨




