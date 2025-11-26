# Quick Reference: Pond Equation Stability Fix

## 🚨 Problem Fixed

**Mass balance errors of 18-21%** due to numerical instability when pond is very shallow.

## ✅ Solution

Added stability check in `kvalitetCHwComm_LW_CrankNicolson.py` (lines 176-189):
- When pond deep enough: normal mixing equation
- When pond too shallow: instantaneous passthrough

## 📊 Results

| Metric | Before | After |
|--------|--------|-------|
| Mass Balance Error | -18% | +1.6% |
| Peak Concentration | 2.37× input | 1.00× input |

## 🔍 How to Check You Have the Fix

Look for this comment in your model around line 176:

```python
# STABILITY FIX: Check if pond is deep enough for explicit scheme
```

If present: ✅ **You have the fixed version**
If absent: ❌ **Update your model**

## 🧪 Quick Test

```bash
python test_fixed_model_with_tracer.py
```

Expected: `Relative Error: ~1.5%` ✅

## 📖 Full Documentation

See: `STABILITY_FIX_USER_GUIDE.md`

## ⚡ When It Matters Most

- Storm start (pond forming)
- Small events (shallow ponding)
- Storm end (pond draining)
- High infiltration scenarios

## 💡 Key Benefit

**More accurate contaminant removal predictions** with proper mass conservation.

---

*No input file changes needed. No output format changes. Just improved accuracy!*
