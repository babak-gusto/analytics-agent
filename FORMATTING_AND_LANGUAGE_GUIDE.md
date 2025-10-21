# 📝 Formatting & Language Standards - Implementation Guide

## Overview

The analytics agent now enforces **mandatory formatting standards** and has access to **Gusto-specific terminology** to ensure consistent, professional communication.

---

## What Changed

### 1. Mandatory Formatting Rules ✅

**Location:** `/backend/prompts/agent_prompts.md`

Added a new "CRITICAL: Formatting & Terminology Standards" section at the top of the prompts that enforces:

#### Dollar Values (MANDATORY)
- ✅ **Always use:** `$2.5M`, `$850K`, `$1.2B`
- ❌ **Never use:** `$2,500,000`, `2.5 million dollars`, `millions`

**Examples:**
```
✅ "Current ARR is $145.3M"
❌ "Current ARR is $145,300,000"
❌ "Current ARR is 145.3 million dollars"
```

#### Large Numbers (MANDATORY)
- ✅ **Always use:** `K` (thousands), `M` (millions), `B` (billions)
- ❌ **Never use:** Full numbers with many zeros

**Examples:**
```
✅ "1.2K users"
✅ "45.3M records"
❌ "1,200 users"
❌ "45,300,000 records"
```

#### Acronyms (MANDATORY)
- ✅ **Proper case:** `ARR`, `MRR`, `YoY`, `QoQ`, `YTD`
- ❌ **Lowercase:** `arr`, `mrr`, `yoy`
- **Define on first use:** "Annual Recurring Revenue (ARR) is $145.3M. ARR grew 28% YoY."

---

### 2. Gusto Language Guide ✅

**Location:** `/backend/prompts/language-of-gusto.md`

A comprehensive glossary with **300+ Gusto-specific terms**, including:

#### Business Metrics
- `ARR` - Annual Recurring Revenue
- `MRR` - Monthly Recurring Revenue
- `Payroll Joins` - Count of distinct customers with non-null join_date
- `CPC` - Cost per Customer
- `ACV` - Annual Contract Value
- And many more...

#### Products & Features
- Gusto product names
- Feature terminology
- Product-specific acronyms

#### Organizational Terms
- `CX` - Customer Experience
- `ENG` - Engineering
- `GTM` - Go-To-Market
- Department names, roles, locations

#### Technical Terms
- `ACH` - Automatic Clearing House
- `DBT` - Data Build Tool
- `Fct` - Fact tables
- `Dim` - Dimension tables
- And 300+ more terms

---

## How It Works

### Dynamic Loading

When an agent is initialized:

1. **Load base prompts** (`agent_prompts.md`)
   - Generic analytics instructions
   - **Mandatory formatting rules**
   - Data presentation best practices

2. **Load language guide** (`language-of-gusto.md`)
   - 594 lines of Gusto terminology
   - Automatically appended to base prompts
   - ~20KB additional context

3. **Load MCP prompts** (if available)
   - Domain-specific instructions from data sources

4. **Combine all instructions**
   - Single comprehensive prompt
   - Sent to OpenAI Assistant

### Implementation

**File:** `/backend/services/agent_service.py`

```python
def _load_base_instructions(self) -> str:
    """Load generic analytics instructions."""
    prompts_path = Path(__file__).parent.parent / "prompts" / "agent_prompts.md"
    with open(prompts_path) as f:
        base_instructions = f.read()
    
    # Append company-specific language guide if available
    language_guide = self._load_language_guide()
    if language_guide:
        base_instructions += "\n\n" + language_guide
    
    return base_instructions

def _load_language_guide(self) -> str:
    """Load Gusto-specific language and terminology guide."""
    language_path = Path(__file__).parent.parent / "prompts" / "language-of-gusto.md"
    
    try:
        with open(language_path) as f:
            content = f.read().strip()
            
        if not content or len(content) < 100:
            logger.info("Language guide not populated - using base prompts only")
            return ""
        
        logger.info(f"Loaded Gusto language guide ({len(content)} chars, ~{len(content)//1000}KB)")
        return f"\n\n---\n\n## Company-Specific Language & Terminology\n\n{content}"
        
    except FileNotFoundError:
        logger.warning("Language guide not found - using base prompts only")
        return ""
```

---

## Expected Behavior

### Before (Old Behavior)
```
User: "Show me available metrics"

Agent: "Here is a summary of the available metrics grouped by cube:

Fct ARR:
- Fct Arr Arr Gross Amount: Annual Recurring Revenue gross amount.
- Fct Arr Mrr Gross Amount: Monthly Recurring Revenue gross amount.
- Total count: 1,234 records"
```

### After (New Behavior)
```
User: "Show me available metrics"

Agent: "Here is a summary of the available metrics grouped by cube:

Fct ARR (Fact Table):
- ARR Gross Amount: Annual Recurring Revenue (ARR) gross amount
- MRR Gross Amount: Monthly Recurring Revenue (MRR) gross amount
- Total: 1.2K records"
```

---

## Test Examples

### Test 1: Dollar Formatting
**Ask:** "What's our current ARR?"

**Expected:**
- ✅ "$145.3M" or "$12.5M"
- ❌ NOT "$145,300,000" or "145.3 million"

### Test 2: Acronym Usage
**Ask:** "Show me ARR and MRR trends"

**Expected:**
- ✅ "ARR" and "MRR" (uppercase)
- ✅ Define on first mention: "Annual Recurring Revenue (ARR)"
- ❌ NOT "arr" or "mrr" (lowercase)

### Test 3: Large Numbers
**Ask:** "How many customers do we have?"

**Expected:**
- ✅ "1.2K customers" or "45.3K customers"
- ❌ NOT "1,200 customers" or "45,300 customers"

### Test 4: Gusto Terminology
**Ask:** "What are payroll joins?"

**Expected:**
- ✅ Agent understands: "Count of distinct customers with non-null join_date"
- ✅ Uses proper Gusto definition from language guide

### Test 5: Mixed Formatting
**Ask:** "Show me revenue breakdown"

**Expected:**
```
Current Revenue: $145.3M
- MRR: $12.1M (+15% MoM)
- ARR: $145.3M (+28% YoY)
- Customer Count: 45.3K
- ARPU: $3.2K
```

---

## Files Modified

### New Section Added
- **`/backend/prompts/agent_prompts.md`**
  - Lines 14-69: New "CRITICAL: Formatting & Terminology Standards" section
  - Mandatory rules for dollars, numbers, acronyms
  - Company-specific language reference

### Language Guide
- **`/backend/prompts/language-of-gusto.md`** (594 lines)
  - Comprehensive Gusto terminology
  - 300+ terms, acronyms, definitions
  - Organized in table format

### Agent Service
- **`/backend/services/agent_service.py`**
  - Modified `_load_base_instructions()` to append language guide
  - Added `_load_language_guide()` method
  - Logging for visibility

---

## Verification

### Check Language Guide Loaded

When a user starts their first chat, check logs:

```bash
tail -f /tmp/analytics-backend-language.log | grep "language"
```

**Expected output:**
```
INFO - Loaded Gusto language guide (20123 chars, ~20KB)
```

### Test Formatting

1. Open http://localhost:3000
2. Ask: "What's our current ARR?"
3. Verify response uses: `$X.XM` format (not full numbers)

### Test Acronyms

1. Ask: "Show me MRR and ARR"
2. Verify: Uppercase `MRR` and `ARR`, defined on first use

### Test Gusto Terms

1. Ask: "What are payroll joins?"
2. Verify: Agent knows the Gusto-specific definition

---

## Token Usage

### Language Guide Impact

- **Base prompts:** ~10KB
- **Language guide:** ~20KB (594 lines)
- **Total:** ~30KB (~7,500 tokens)

**Context Window:**
- Model: `gpt-4o` (128K tokens)
- Language guide: ~7.5K tokens (~6%)
- Leaves plenty of room for conversation and data

**Is this too much?**
- ✅ No - The language guide is loaded once per session
- ✅ It's reference material the agent can consult
- ✅ Prevents hallucination on Gusto-specific terms
- ✅ Worth the tokens for accuracy and consistency

---

## Updating the Language Guide

### To Add New Terms

1. Edit `/backend/prompts/language-of-gusto.md`
2. Add to the appropriate section (alphabetically)
3. Use the table format:
   ```markdown
   | Term | Definition |
   |------|------------|
   | NEW_TERM | Clear explanation of what it means |
   ```
4. Restart backend or wait for auto-reload
5. New agents will use the updated guide

### To Update Formatting Rules

1. Edit `/backend/prompts/agent_prompts.md`
2. Update the "CRITICAL: Formatting & Terminology Standards" section
3. Restart backend or wait for auto-reload

---

## Benefits

### For Users
✅ Consistent, professional formatting  
✅ Proper business terminology  
✅ Accurate Gusto-specific definitions  
✅ No ambiguity in acronyms or metrics  

### For The Agent
✅ Clear rules to follow (MANDATORY)  
✅ Reference guide for terminology  
✅ Context for Gusto-specific questions  
✅ Reduces hallucination on domain terms  

### For The Business
✅ Brand consistency in data presentation  
✅ Professional communication standards  
✅ Accurate use of business metrics  
✅ Onboarding guide embedded in agent  

---

## Status

✅ **Formatting rules:** Implemented and mandatory  
✅ **Language guide:** Loaded dynamically  
✅ **Integration:** Complete in agent service  
✅ **Backend:** Running with new prompts  
✅ **Ready to test:** http://localhost:3000  

---

## Next Steps

1. **Test formatting:** Ask for ARR/MRR to verify `$X.XM` format
2. **Test acronyms:** Verify uppercase and definitions
3. **Test Gusto terms:** Ask about payroll joins, CPC, etc.
4. **Monitor responses:** Check if agent follows rules consistently
5. **Update guide:** Add any missing terms as needed

---

**Your agent now speaks Gusto!** 🎉

All responses will use proper formatting, correct acronyms, and Gusto-specific terminology.




