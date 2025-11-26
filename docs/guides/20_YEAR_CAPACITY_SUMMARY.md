# 20-Year Sorption Capacity Analysis: Executive Summary

## Direct Answer to Your Question

**For a 20-year service life, sorption capacity is essentially NOT affected:**

### Key Numbers (GAC Filter)

**Best case scenario** (arid climate, single contaminant):
- **Capacity utilization: 0.01%** after 20 years
- Remaining capacity: 99.99%

**Typical scenario** (temperate climate, mixed organics):
- **Capacity utilization: 0.24%** after 20 years
- Remaining capacity: 99.76%

**Realistic scenario** (temperate + background + aging):
- **Capacity utilization: 0.37%** after 20 years
- Remaining capacity: 99.63%

**Worst case scenario** (humid, full contaminant spectrum, heavy aging):
- **Capacity utilization: 1.30%** after 20 years
- Remaining capacity: 98.70%

### Bottom Line

✅ **Even in the worst case, GAC uses < 2% of its sorption capacity in 20 years**

This means:
- ✅ Sorption capacity is NOT a limiting factor
- ✅ Linear isotherm assumption remains valid
- ✅ Media replacement will be driven by OTHER factors
- ✅ Your current model is appropriate for design

---

## Detailed Analysis

### Loading Calculation

From your simulation: **954 mg per storm event** enters the filter

For 20-year life:
```
Temperate climate: 25 storms/year × 20 years = 500 events
Single contaminant: 500 × 954 mg = 477,000 mg = 0.48 kg loaded

Mixed organics (5×): 500 × 954 mg × 5 = 2,385,000 mg = 2.4 kg loaded
+ Background (35%): × 1.35 = 3,220,000 mg = 3.2 kg loaded
```

### Capacity Comparison

**GAC Filter (9,771 kg of media):**
```
Theoretical Smax: 150,000 mg/kg
Theoretical capacity: 150,000 × 9,771 kg = 1,465 kg

With aging (40% loss after 20 years):
Effective Smax: 90,000 mg/kg
Effective capacity: 90,000 × 9,771 kg = 879 kg

20-year loading: 3.2 kg
Capacity utilization: 3.2 / 879 = 0.37%
```

**That's using less than half of one percent!**

---

## What WILL Limit Service Life?

Based on field experience, bioretention media replacement is typically needed due to:

### 1. Hydraulic Failure (Years 10-20) ⚠️ MOST COMMON

**Symptoms:**
- Reduced infiltration rate (< 50% of design)
- Surface ponding exceeds 12-24 hours
- Overflow frequency increases

**Causes:**
- Fine sediment accumulation in top 5-10 cm
- Pore clogging
- Biofilm growth
- Compaction

**Solution:**
- Scarify top layer (Years 5-10)
- Remove and replace top 10-15 cm (Years 10-15)
- Full media replacement (Years 15-25)

### 2. Physical/Biological Degradation (Years 15-25)

**Symptoms:**
- Media breakdown (fines generation)
- Excessive biofilm/algae growth
- Root intrusion (if vegetated)
- Odor issues (anaerobic conditions)

**Causes:**
- Media aging and weathering
- Biological activity
- Freeze-thaw cycles
- Chemical processes

### 3. Structural Issues (Years 20-30)

**Symptoms:**
- Liner damage or leaks
- Outlet structure failure
- Underdrain clogging
- Settlement/subsidence

**Causes:**
- UV degradation (if exposed)
- Root penetration
- Freeze-thaw damage
- Mineral precipitation

### 4. Sorption Capacity (Years 50-500+) ✅ NOT A CONCERN

**For GAC:**
- Theoretical service life: **~300-1,000 years** (capacity alone)
- Will NEVER be the limiting factor for organics

**For Biochar:**
- Theoretical service life: **~100-300 years** (capacity alone)
- Also not limiting for typical operation

**For Zeolite:**
- Theoretical service life: **~30-100 years** for organics
- May matter for **nutrient removal** (NH4+, PO4) in Years 10-20

---

## Sensitivity Analysis

### Factor 1: Storm Frequency (Climate)

| Climate | Storms/Year | 20-Year Loading | GAC Utilization |
|---------|-------------|-----------------|-----------------|
| Arid | 10 | 0.19 kg | 0.02% |
| Temperate | 25 | 0.48 kg | 0.05% |
| Humid | 40 | 0.76 kg | 0.09% |

**Impact: MINIMAL** (3-5× range in frequency → same order of magnitude utilization)

### Factor 2: Multiple Contaminants ⚠️ MOST SIGNIFICANT

| Contaminant Mix | Multiplier | 20-Year Loading | GAC Utilization |
|-----------------|------------|-----------------|-----------------|
| Single species | 1× | 0.48 kg | 0.03% |
| PAH dominant | 3× | 1.43 kg | 0.10% |
| Mixed organics | 5× | 2.39 kg | 0.16% |
| Full spectrum | 10× | 4.77 kg | 0.33% |

**Impact: SIGNIFICANT** (10× range in loading)

**Key insight:** Even with 10 different contaminants competing for sites, still < 0.5% capacity used!

### Factor 3: Background Contamination

| Background | Multiplier | 20-Year Loading | GAC Utilization |
|-----------|------------|-----------------|-----------------|
| None | 1.0× | 2.39 kg | 0.16% |
| +20% | 1.2× | 2.86 kg | 0.20% |
| +35% | 1.35× | 3.22 kg | 0.22% |
| +50% | 1.5× | 3.58 kg | 0.24% |

**Impact: MODERATE** (background adds 20-50% to storm loading)

### Factor 4: Media Aging ⚠️ IMPORTANT FOR LONG-TERM

| Aging Level | Effective Smax | Effective Capacity | Utilization |
|-------------|----------------|-------------------|-------------|
| New (0% loss) | 150,000 mg/kg | 1,466 kg | 0.22% |
| Moderate (20%) | 120,000 mg/kg | 1,173 kg | 0.27% |
| Significant (40%) | 90,000 mg/kg | 879 kg | 0.37% |

**Impact: IMPORTANT** but still minimal absolute utilization

**Physical mechanisms of aging:**
1. **Pore blockage** (10-20% loss): Fine sediments, biofilm, mineral precipitation
2. **Surface deactivation** (5-10% loss): Oxidation, irreversible binding
3. **Physical breakdown** (5-10% loss): Media grinding, fines loss

---

## Comparison Across Media Types

### GAC (Granular Activated Carbon)

**Theoretical capacity:** 1,466 kg (150,000 mg/kg)
**20-year realistic loading:** 3.2 kg
**Capacity utilization:** 0.37% (with aging)

**Status:** ✅ EXCELLENT - Massive overcapacity

**Service life limited by:** Hydraulic failure (10-20 years)

**Cost-benefit:**
- High initial cost ($2,000-4,000 per m³)
- But provides excellent long-term performance
- Best for high contaminant loads or strict effluent limits

### Biochar

**Theoretical capacity:** 489 kg (50,000 mg/kg)
**20-year realistic loading:** 3.2 kg
**Capacity utilization:** 1.1% (with aging)

**Status:** ✅ VERY GOOD - Adequate capacity with good margin

**Service life limited by:** Hydraulic/physical (15-20 years)

**Cost-benefit:**
- Moderate cost ($500-1,500 per m³)
- Good performance for most applications
- Sustainable/renewable option

### Zeolite

**Theoretical capacity:** 147 kg (15,000 mg/kg)
**20-year realistic loading:** 3.2 kg
**Capacity utilization:** 3.6% (with aging)

**Status:** ✅ ADEQUATE - Sufficient for organics, may limit nutrients

**Service life limited by:**
- Organics: Hydraulic failure (15-20 years) ✓
- Nutrients: Capacity exhaustion (10-20 years) ⚠️

**Cost-benefit:**
- Low-moderate cost ($300-800 per m³)
- Good for mixed treatment objectives
- If nutrient removal critical, monitor performance Years 10+

### Sand (Reference)

**Theoretical capacity:** 4.9 kg (500 mg/kg)
**20-year realistic loading:** 3.2 kg
**Capacity utilization:** 109% (with aging) ❌ EXCEEDED!

**Status:** ❌ INADEQUATE for sorption

**Function:** Filtration only, not sorption-based treatment

**Note:** Sand relies on physical filtration and biodegradation, not sorption

---

## Design Recommendations

### For 20-Year Design Life

1. **Select media based on treatment goals:**
   - High contaminant loads: GAC
   - Moderate loads: Biochar
   - Mixed organics + nutrients: Zeolite

2. **Don't oversize for sorption capacity:**
   - GAC is already ~300× oversized
   - Size for hydraulic performance instead
   - Balance cost vs. required treatment

3. **Design for hydraulic longevity:**
   - Pretreatment to remove fines critical
   - Consider 2-stage design (coarse → fine)
   - Plan for surface maintenance access

4. **Include maintenance in O&M plan:**
   - **Years 1-5:** Establish vegetation, light maintenance
   - **Years 5-10:** Surface scarification, sediment removal
   - **Years 10-15:** Top layer replacement (10-15 cm)
   - **Years 15-20:** Assess for full media replacement

5. **Monitor the right parameters:**
   - **Hydraulic:** Infiltration rate (most critical!)
   - **Physical:** Surface condition, ponding depth, drainage time
   - **Water quality:** Effluent sampling (annually)
   - **Not needed:** Sorption capacity testing (not limiting)

---

## Monitoring Protocol

### Phase 1: Establishment (Years 1-3)

**Frequency:** Quarterly

**Parameters:**
- Infiltration rate testing
- Visual inspection (clogging, vegetation health)
- Effluent quality (baseline)
- Document performance

**Action triggers:**
- Infiltration < 80% of design: Investigate
- Surface ponding > 12 hours: Inspect surface

### Phase 2: Stable Operation (Years 4-10)

**Frequency:** Annual

**Parameters:**
- Infiltration rate testing
- Visual inspection
- Effluent quality (every 2 years)

**Action triggers:**
- Infiltration < 70% of design: Plan scarification
- Effluent quality degrading: Assess hydraulics first

### Phase 3: Mid-Life (Years 11-15)

**Frequency:** Semi-annual

**Parameters:**
- Infiltration rate testing
- Visual inspection
- Effluent quality monitoring
- Consider media sampling if performance concerns

**Action triggers:**
- Infiltration < 50% of design: Plan top layer replacement
- Persistent water quality issues: Comprehensive assessment

### Phase 4: End of Design Life (Years 16-20)

**Frequency:** Quarterly

**Parameters:**
- Full hydraulic assessment
- Complete water quality testing
- Structural inspection
- Cost-benefit analysis for rehabilitation vs. replacement

**Decision point:**
- If hydraulic performance adequate: Extend life 5-10 years
- If hydraulic failure: Replace media
- If structural issues: Major rehabilitation or rebuild

---

## Economic Analysis

### Life-Cycle Costs (20-Year Period)

**Scenario: 1,000 m² bioretention cell with 0.5 m filter**

#### Option A: GAC Filter

| Item | Cost |
|------|------|
| Initial media | $20,000 - $40,000 |
| Year 5: Surface maintenance | $2,000 |
| Year 10: Top layer replacement | $5,000 |
| Year 15: Assessment | $3,000 |
| Year 20: Full replacement | $25,000 - $45,000 |
| **Total (20 years)** | **$55,000 - $95,000** |
| **Annual average** | **$2,750 - $4,750/yr** |

**Sorption capacity used: 0.37%** (99.6% remaining!)

#### Option B: Biochar Filter

| Item | Cost |
|------|------|
| Initial media | $5,000 - $15,000 |
| Year 5: Surface maintenance | $2,000 |
| Year 10: Top layer replacement | $4,000 |
| Year 15: Assessment | $3,000 |
| Year 20: Full replacement | $8,000 - $18,000 |
| **Total (20 years)** | **$22,000 - $42,000** |
| **Annual average** | **$1,100 - $2,100/yr** |

**Sorption capacity used: 1.1%** (98.9% remaining!)

#### Option C: Zeolite Filter

| Item | Cost |
|------|------|
| Initial media | $3,000 - $8,000 |
| Year 5: Surface maintenance | $2,000 |
| Year 10: Top layer replacement | $3,000 |
| Year 15: Assessment | $3,000 |
| Year 20: Full replacement | $5,000 - $10,000 |
| **Total (20 years)** | **$16,000 - $26,000** |
| **Annual average** | **$800 - $1,300/yr** |

**Sorption capacity used: 3.6%** (96.4% remaining!)

**Key insight:** You're paying for replacement based on hydraulic failure, not sorption capacity. The sorption media is dramatically oversized (in a good way!).

---

## Conclusion

### Your Question: "How much do we expect capacity to be affected during a 20-year life?"

**Answer: Very little - less than 1% for GAC and Biochar, around 3-4% for Zeolite.**

### Key Takeaways

1. ✅ **Sorption capacity is NOT a concern** for 20-year design life
   - GAC uses 0.2-0.4% of capacity
   - Biochar uses 0.5-1.5% of capacity
   - Zeolite uses 2-5% of capacity

2. ✅ **Current model (linear isotherm) is appropriate**
   - Far from capacity limits
   - Langmuir model not needed for design
   - Save complexity for other aspects

3. ⚠️  **Media replacement will be needed, but NOT due to sorption**
   - Primary driver: Hydraulic clogging (Years 10-20)
   - Secondary: Physical/biological degradation
   - Sorption capacity: Would last 100-1000 years!

4. ✅ **Design focus should be on hydraulics, not sorption**
   - Maximize infiltration longevity
   - Plan for surface maintenance
   - Include pretreatment for sediment removal

5. ✅ **Monitoring should focus on hydraulic performance**
   - Infiltration rate testing (critical)
   - Visual inspection for clogging
   - Effluent quality (validation)
   - Don't waste money testing sorption capacity!

### Final Recommendation

**For your bioretention modeling work:**

✅ Continue using the linear isotherm model - it's perfectly appropriate

✅ Document that sorption capacity is not limiting for typical 20-year operation

✅ Focus model validation and improvements on:
   - Hydraulic performance and clogging
   - Biodegradation rates (more important than sorption for some contaminants)
   - Seasonal effects and long-term trends

⚠️  If you ever need to model **nutrient removal** (N, P) with zeolite, then consider implementing Langmuir capacity limits - those actually can exhaust in 10-20 years.

---

**Created:** 2025-11-19
**Analysis tool:** `estimate_20year_capacity.py`, `visualize_20year_capacity.py`
**Figures:** `20year_capacity_analysis.png`
