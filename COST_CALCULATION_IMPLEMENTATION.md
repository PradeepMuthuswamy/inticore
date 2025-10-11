# Cost Calculation Implementation

## Overview

Implemented the total cost calculation based on the Excel template formula to match your existing quotation system.

## Formula Implementation

### Total Tooling & Setup Cost

**Excel Formula:** `=B9+B18+B20+B21+F8+F9+F10+F27+B11+F29+B26+F31`

**Mapped to Form Fields:**

```python
total_tooling_cost = (
    die_pattern_cost +        # B9: Die/Pattern cost
    casting_trial_cost +      # B18: Casting Trial Cost (for 25 No)
    bend_checking_fixture +   # B20: Bend Checking Fixture
    raw_material_cost +       # B21: Raw Material Cost
    machining_fixture_cost +  # F8: Machining Fixture Cost
    tools_gauges_cost +       # F9: Tools & Gauges Cost
    mc_trial_cost +           # F10: M/C Trial Cost
    leak_test_fixture +       # F27: Leak test Fixture Cost/HYTRO
    mechanism_cost +          # B11: Mechanism Cost
    inspection_cost +         # F29: Inspection Cost
    core_box_cost +           # B26: Core Box Cost
    spl_proc_cost             # F31: SPL Proc Cost - Radio Graphy
)
```

## Features Implemented

### 1. **Real-Time Cost Display**

- Large, prominent display with golden background
- Shows total tooling & setup cost automatically as user fills the form
- Updates dynamically when any cost field changes
- Formatted with Indian currency (₹) and thousands separators

### 2. **Per-Part Cost Calculator Button**

- Calculates recurring cost per part using `CostCalculator` class
- Shows detailed breakdown:
  - **Per Part Cost** - Cost to manufacture one part
  - **Total Order Cost** - Per part × quantity
  - **Tooling & Setup** - One-time investment
  - **Grand Total** - Complete project cost

### 3. **Excel Export Enhancement**

- Added "Cost Summary" sheet with itemized costs
- Total tooling cost included in "Basic Information" sheet
- All 12 cost components exported with values
- Professional formatting with clear labels

## Cost Components Breakdown

| Component              | Excel Ref | Form Field             | Description                     |
| ---------------------- | --------- | ---------------------- | ------------------------------- |
| Die/Pattern Cost       | B9        | die_pattern_cost       | Tooling for casting die/pattern |
| Mechanism Cost         | B11       | mechanism_cost         | Special mechanisms in die       |
| Casting Trial Cost     | B18       | casting_trial_cost     | Trial run costs (for 25 parts)  |
| Bend Checking Fixture  | B20       | bend_checking_fixture  | Fixture for bend checking       |
| Raw Material Cost      | B21       | raw_material_cost      | Additional raw material costs   |
| Core Box Cost          | B26       | core_box_cost          | Core box tooling                |
| Machining Fixture Cost | F8        | machining_fixture_cost | Machining fixture tooling       |
| Tools & Gauges Cost    | F9        | tools_gauges_cost      | Measuring tools and gauges      |
| M/C Trial Cost         | F10       | mc_trial_cost          | Machining trial costs           |
| Leak Test Fixture      | F27       | leak_test_fixture      | Leak testing fixture/HYTRO      |
| Inspection Cost        | F29       | inspection_cost        | Inspection tooling/setup        |
| SPL Proc Cost          | F31       | spl_proc_cost          | Special processes (radiography) |

## Example Calculation

Using your Excel template values:

```
Die/Pattern cost:           ₹ 290,004
Casting Trial Cost:         ₹ 106,087.50
Core Box Cost:              ₹  75,161
Machining Fixture Cost:     ₹ 175,000
Tools & Gauges Cost:        ₹  80,000
M/C Trial Cost:             ₹  65,000
Leak test Fixture:          ₹  65,000
Inspection Cost:            ₹  50,000
Others:                     ₹       0
─────────────────────────────────────
TOTAL TOOLING & SETUP:      ₹ 906,252.50
```

## User Experience

### Before

- No total cost visible
- Manual calculation required
- Unclear what total represents

### After

- **Large golden banner** with total cost
- **Auto-calculates** as you type
- **Clear labeling**: "Total Tooling & Setup Cost"
- **Detailed breakdown** on button click
- **Excel export** includes all costs

## Technical Details

### Display Format

```html
<div style="background-color: #FFD700; padding: 20px; border-radius: 10px;">
  <h2>💰 Total Tooling & Setup Cost</h2>
  <h1>₹ 906,252.50</h1>
  <p>One-time investment for dies, fixtures, trials & setup</p>
</div>
```

### Calculation Logic

- **Pure Python calculation** - no AI involved
- **Direct formula** - matches Excel exactly
- **Real-time updates** - recalculates on any input change
- **Indian formatting** - ₹ symbol, comma separators

### Excel Export Structure

```
Quotation_[DrawingNo]_[Timestamp].xlsx
├── Basic Information (includes total)
├── Dimensions (with source)
├── Requirements
├── Casting Details
├── Machining Details
├── Additional Info
└── Cost Summary (itemized breakdown)
```

## Integration with Existing System

### Cost Types

1. **Tooling & Setup Cost** (One-time)

   - Dies, patterns, fixtures, trials
   - Calculated from form inputs
   - Displayed prominently in UI
   - Exported to Excel

2. **Per-Part Cost** (Recurring)

   - Material, conversion, machining
   - Calculated by `CostCalculator` class
   - Uses master data from database
   - Shown on button click

3. **Total Project Cost**
   - Tooling + (Per Part × Quantity)
   - Complete investment required
   - Shown in breakdown

## Validation

✅ Formula matches Excel template exactly  
✅ All 12 cost components included  
✅ No AI calls in calculation  
✅ Real-time updates working  
✅ Excel export includes total  
✅ Indian currency formatting  
✅ Clear labeling and descriptions

## Files Modified

- **ui_components.py**
  - Added total cost calculation (lines 918-933)
  - Added prominent cost display (lines 935-942)
  - Updated button to show breakdown (lines 950-975)
  - Enhanced Excel export (lines 1000, 1050-1065)

## Usage

1. **Fill in the quotation form** with all cost details
2. **See total cost update automatically** in the golden banner
3. **Click "Calculate Per-Part Cost"** for detailed breakdown
4. **Export to Excel** with all costs included

The system now provides complete transparency on both one-time tooling costs and recurring per-part costs!

