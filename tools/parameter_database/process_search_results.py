"""
Search Results Processor

Automated pipeline: search results CSV -> filter by relevance -> group by
contaminant-media-parameter -> fit distribution -> update parameter_database.csv

Implements the Phase 4 pipeline from the project plan.

Usage:
    # Preview what would be updated (dry run):
    python -m tools.parameter_database.process_search_results --preview

    # Process and update database:
    python -m tools.parameter_database.process_search_results --apply

    # Process a single contaminant:
    python -m tools.parameter_database.process_search_results --apply --contaminant Copper

    # Generate fitting report:
    python -m tools.parameter_database.process_search_results --report

    # Set cBack/skBack to zero (clean media assumption):
    python -m tools.parameter_database.process_search_results --apply-clean-media
"""
import argparse
import csv
import warnings
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from tools.parameter_database.db_manager import ParameterDB
from tools.parameter_database.distribution_fitter import (
    CLASS_AVERAGE_CV,
    DistributionFitter,
    FitResult,
)
from tools.parameter_database.literature_search_config import (
    MEDIA_SYNONYMS,
    METALS,
    METAL_TRIVIAL,
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SEARCH_RESULTS_DIR = ROOT_DIR / "data" / "parameters" / "search_results"
LITERATURE_REVIEWS_DIR = ROOT_DIR / "data" / "parameters" / "literature_reviews"

# Minimum relevance score to include in fitting
MIN_RELEVANCE = 3

# Media mapping: search result media_reported -> database media type
# Populated dynamically from MEDIA_SYNONYMS + some additional mappings
MEDIA_MAP = {
    # Direct matches
    "Base": "Base",
    "Biochar": "Biochar",
    "GAC": "GAC",
    "Iron Filings": "Iron Filings",
    "Wood Chip": "Wood Chip",
    "Zeolite": "Zeolite",
    # Common synonyms (lowercase -> DB media)
    "sand": "Base",
    "sandy soil": "Base",
    "loamy sand": "Base",
    "bioretention soil": "Base",
    "bioretention media": "Base",
    "filter media": "Base",
    "soil": "Base",
    "sandy loam": "Base",
    "loam": "Base",
    "biochar": "Biochar",
    "activated biochar": "Biochar",
    "granular activated carbon": "GAC",
    "activated carbon": "GAC",
    "gac": "GAC",
    "zero-valent iron": "Iron Filings",
    "zvi": "Iron Filings",
    "iron filings": "Iron Filings",
    "wood chip": "Wood Chip",
    "wood chips": "Wood Chip",
    "wood mulch": "Wood Chip",
    "woodchip": "Wood Chip",
    "zeolite": "Zeolite",
    "clinoptilolite": "Zeolite",
    "natural zeolite": "Zeolite",
}

# Unit conversion factors to normalize to database units
# Format: (from_unit_pattern, to_unit, multiplier)
UNIT_CONVERSIONS = {
    # Kd: target L/kg
    ("mL/g", "L/kg"): 1.0,     # mL/g == L/kg
    ("cm3/g", "L/kg"): 1.0,
    ("L/g", "L/kg"): 1000.0,
    # cBack: target mg/L
    ("ug/L", "mg/L"): 0.001,
    ("ng/L", "mg/L"): 1e-6,
    ("g/L", "mg/L"): 1000.0,
    ("mg/L", "mg/L"): 1.0,
    # skBack: target mg/kg
    ("ug/kg", "mg/kg"): 0.001,
    ("ug/g", "mg/kg"): 1.0,
    ("mg/g", "mg/kg"): 1000.0,
    ("mg/kg", "mg/kg"): 1.0,
    # halfbio: target days
    ("hours", "days"): 1 / 24,
    ("h", "days"): 1 / 24,
    ("weeks", "days"): 7.0,
    ("years", "days"): 365.0,
    ("days", "days"): 1.0,
    ("d", "days"): 1.0,
    # Dm: target m2/s
    ("cm2/s", "m2/s"): 1e-4,
    ("m2/s", "m2/s"): 1.0,
    # alfak: target 1/s
    ("1/s", "1/s"): 1.0,
    ("1/min", "1/s"): 1 / 60,
    ("1/h", "1/s"): 1 / 3600,
    ("1/d", "1/s"): 1 / 86400,
    # Kvol: target 1/d
    ("1/d", "1/d"): 1.0,
    ("1/s", "1/d"): 86400.0,
    ("1/h", "1/d"): 24.0,
}

# Database expected units per parameter
DB_UNITS = {
    "Kd": "L/kg",
    "halfbio": "days",
    "Kvol": "1/d",
    "alfak": "1/s",
    "cBack": "mg/L",
    "skBack": "mg/kg",
    "Dm": "m2/s",
    "CPUmin": "mg/L",
    "Imax": "mg/kg/d",
    "Km": "mg/L",
}


def load_all_search_results(contaminant=None):
    """Load and concatenate all search result CSVs."""
    csv_files = sorted(SEARCH_RESULTS_DIR.glob("*_results.csv"))
    dfs = []

    for f in csv_files:
        try:
            df = pd.read_csv(f, on_bad_lines="skip")
            if len(df) > 0:
                dfs.append(df)
        except Exception as e:
            print(f"  Warning: could not read {f.name}: {e}")

    if not dfs:
        return pd.DataFrame()

    combined = pd.concat(dfs, ignore_index=True)

    if contaminant:
        combined = combined[combined["contaminant"] == contaminant]

    return combined


def map_media(media_reported):
    """Map a reported media type to a database media type."""
    if pd.isna(media_reported):
        return None

    media_str = str(media_reported).strip()

    # Try exact match first
    if media_str in MEDIA_MAP:
        return MEDIA_MAP[media_str]

    # Try case-insensitive match
    media_lower = media_str.lower()
    for key, val in MEDIA_MAP.items():
        if key.lower() == media_lower:
            return val

    # Try substring matching (e.g., "urban stormwater dissolved median" -> None)
    for key, val in MEDIA_MAP.items():
        if key.lower() in media_lower:
            return val

    # For stormwater/effluent/runoff data, map to Base (influent concentrations)
    stormwater_keywords = ["stormwater", "runoff", "effluent", "urban", "highway"]
    if any(kw in media_lower for kw in stormwater_keywords):
        return "Base"

    return None


def normalize_value(value, units_from, parameter):
    """
    Convert a value from reported units to database units.

    Returns (converted_value, target_units) or (None, None) if conversion unknown.
    """
    if pd.isna(value) or pd.isna(units_from):
        return None, None

    try:
        value = float(value)
    except (ValueError, TypeError):
        return None, None

    target_units = DB_UNITS.get(parameter)
    if target_units is None:
        return value, str(units_from)

    units_str = str(units_from).strip()

    # Try exact conversion
    key = (units_str, target_units)
    if key in UNIT_CONVERSIONS:
        return value * UNIT_CONVERSIONS[key], target_units

    # Try case-insensitive
    for (uf, ut), factor in UNIT_CONVERSIONS.items():
        if uf.lower() == units_str.lower() and ut == target_units:
            return value * factor, target_units

    # If units already match target
    if units_str.lower() == target_units.lower():
        return value, target_units

    # Unknown conversion - return as-is with warning
    return value, units_str


def filter_and_group(results_df):
    """
    Filter results by relevance and group by (contaminant, parameter, media).

    Returns:
        dict of (contaminant, parameter, media) -> list of float values
        Also returns metadata dict with source info per group.
    """
    if results_df.empty:
        return {}, {}

    # Filter by relevance
    filtered = results_df[
        results_df["relevance_score"].fillna(0).astype(float) >= MIN_RELEVANCE
    ].copy()

    groups = defaultdict(list)
    metadata = defaultdict(list)

    for _, row in filtered.iterrows():
        contam = row["contaminant"]
        param = row["parameter"]
        media_reported = row.get("media_reported", "")

        # Map to database media
        db_media = map_media(media_reported)
        if db_media is None:
            db_media = "Base"  # Default: generic soil/stormwater -> Base

        # Normalize value
        value, units = normalize_value(row["value"], row.get("units"), param)
        if value is None:
            continue

        # Skip obviously wrong values (negative concentrations, etc.)
        if param in ("Kd", "Dm", "cBack", "skBack") and value < 0:
            continue

        key = (contam, param, db_media)
        groups[key].append(value)
        metadata[key].append({
            "value": value,
            "units": units,
            "source": row.get("source_title", ""),
            "year": row.get("year", ""),
            "relevance": row.get("relevance_score", 3),
            "media_reported": media_reported,
        })

    return dict(groups), dict(metadata)


def process_parameter_group(contam, param, media, values, fitter, db):
    """
    Process a group of values for one contaminant-parameter-media combo.

    Returns:
        dict of database update fields, or None if no update needed.
    """
    # Check if this entry exists in the database
    entry = db.get(contam, media, param)
    if entry is None:
        return None  # No DB entry to update

    # Skip metals' trivial parameters
    if contam in METALS and param in METAL_TRIVIAL:
        return None

    # Skip cBack/skBack (handled separately by apply_clean_media)
    if param in ("cBack", "skBack"):
        return None

    # Fit distribution
    result = fitter.fit(values, parameter_type=param)

    # Only update if we have meaningful data
    if result.n_values == 0:
        return None

    # Determine reliability score
    if result.n_values >= 5:
        reliability = 3  # Literature synthesis, good coverage
    elif result.n_values >= 3:
        reliability = 3  # Literature synthesis
    elif result.n_values >= 2:
        reliability = 4  # Limited data
    else:
        reliability = 4  # Single literature value

    # Don't downgrade reliability if existing is better
    existing_reliability = entry.get("reliability_score")
    if existing_reliability and existing_reliability < reliability:
        reliability = existing_reliability

    return {
        "avg": float(result.avg),
        "param1": float(result.param1),
        "param2": float(result.param2),
        "distribution": result.distribution,
        "cv": float(result.cv),
        "sample_size": str(result.n_values),
        "reliability_score": float(reliability),
        "estimation_method": str(result.method),
        "estimation_tool": "process_search_results.py",
        "review_status": "draft",
    }


def apply_clean_media(db, dry_run=False):
    """
    Set cBack and skBack to 0 for all clean engineered media.

    This implements the design decision: clean media have no background
    contamination. The literature search stormwater values represent influent
    concentrations, not media background.
    """
    print("\n" + "=" * 70)
    print("APPLYING CLEAN MEDIA ASSUMPTION (cBack/skBack = 0)")
    print("=" * 70)

    updated = 0
    for param in ("cBack", "skBack"):
        entries = db.list_entries(parameter=param)
        for _, row in entries.iterrows():
            contam = row["contaminant"]
            media = row["media"]

            # Set to 0 with narrow uniform distribution
            # uniform(0, epsilon) where epsilon is very small
            update = {
                "avg": 0.0,
                "param1": 0.0,
                "param2": 0.0,
                "distribution": None,  # Fixed at zero
                "cv": 0.0,
                "reliability_score": 4.0,
                "estimation_method": "Clean media assumption (zero background)",
                "estimation_tool": "process_search_results.py",
                "review_status": "draft",
                "notes": "Clean engineered media; no background contamination assumed",
            }

            if dry_run:
                print(f"  Would set {contam}/{media}/{param} = 0.0")
            else:
                db.update_entry(contam, media, param, **update)

            updated += 1

    if not dry_run:
        db.save()

    print(f"\n{'Would update' if dry_run else 'Updated'} {updated} cBack/skBack entries to 0")
    return updated


def apply_metal_trivials(db, dry_run=False):
    """
    Set metal halfbio=1e10 and Kvol=0 (metals don't biodegrade/volatilize).
    """
    print("\n" + "=" * 70)
    print("APPLYING METAL TRIVIAL VALUES")
    print("=" * 70)

    updated = 0
    for contam in METALS:
        for param, value in METAL_TRIVIAL.items():
            entry = db.get(contam, "Base", param)  # Check any media
            if entry is None:
                continue

            for media in ["Base", "Biochar", "GAC", "Iron Filings", "Wood Chip", "Zeolite"]:
                entry = db.get(contam, media, param)
                if entry is None:
                    continue

                update = {
                    "avg": float(value),
                    "param1": float(value * 0.9) if value > 0 else 0.0,
                    "param2": float(value * 1.1) if value > 0 else 0.0,
                    "distribution": "uniform" if value > 0 else None,
                    "cv": 0.1 if value > 0 else 0.0,
                    "reliability_score": 1.0,
                    "estimation_method": "Physical property (metals non-degradable/non-volatile)",
                    "estimation_tool": "process_search_results.py",
                    "review_status": "reviewed",
                }

                if dry_run:
                    print(f"  Would set {contam}/{media}/{param} = {value}")
                else:
                    db.update_entry(contam, media, param, **update)

                updated += 1

    if not dry_run:
        db.save()

    print(f"\n{'Would update' if dry_run else 'Updated'} {updated} metal trivial entries")
    return updated


def process_all(contaminant=None, dry_run=True, apply_trivials=True,
                apply_clean=True):
    """
    Main processing pipeline.

    Args:
        contaminant: filter to one contaminant (None = all)
        dry_run: if True, print what would change but don't modify DB
        apply_trivials: also apply metal trivial values
        apply_clean: also apply clean media assumption for cBack/skBack
    """
    print("=" * 70)
    print("SEARCH RESULTS PROCESSING PIPELINE")
    print(f"Mode: {'DRY RUN (preview)' if dry_run else 'APPLY (writing to DB)'}")
    if contaminant:
        print(f"Contaminant: {contaminant}")
    print("=" * 70)

    # Load data
    results = load_all_search_results(contaminant)
    print(f"\nLoaded {len(results)} search results")

    if results.empty:
        print("No results to process.")
        return

    # Filter and group
    groups, metadata = filter_and_group(results)
    print(f"After filtering (relevance >= {MIN_RELEVANCE}): "
          f"{sum(len(v) for v in groups.values())} values in {len(groups)} groups")

    # Initialize
    db = ParameterDB()
    fitter = DistributionFitter()

    # Process each group
    updates = []
    skipped = []

    for (contam, param, media), values in sorted(groups.items()):
        result = process_parameter_group(contam, param, media, values, fitter, db)

        if result is None:
            skipped.append((contam, param, media, len(values)))
            continue

        updates.append((contam, param, media, values, result))

    # Report
    print(f"\nUpdates to apply: {len(updates)}")
    print(f"Skipped (no DB entry, trivial, or cBack/skBack): {len(skipped)}")

    if updates:
        print(f"\n{'PREVIEW' if dry_run else 'APPLYING'} updates:")
        print(f"  {'Contaminant':<22s} {'Media':<15s} {'Parameter':<10s} "
              f"{'n':>3s} {'Distribution':<12s} {'Avg':>10s} {'CV':>6s}")
        print("  " + "-" * 80)

        for contam, param, media, values, upd in updates:
            print(f"  {contam:<22s} {media:<15s} {param:<10s} "
                  f"{upd['sample_size']:>3s} {upd['distribution']:<12s} "
                  f"{upd['avg']:10.4g} {upd['cv']:6.2f}")

            if not dry_run:
                # Build references string from metadata
                sources = metadata.get((contam, param, media), [])
                ref_titles = list(set(
                    s["source"] for s in sources if s.get("source")
                ))
                ref_str = "; ".join(ref_titles[:5])  # Max 5 references

                upd["references"] = ref_str
                upd["ref_type"] = "L"  # Literature

                db.update_entry(contam, media, param, **upd)

    # Handle proxy values (media with no direct data -> use Base with doubled CV)
    if not dry_run:
        _apply_proxy_values(db, groups, fitter)

    # Apply trivial values
    if apply_trivials:
        apply_metal_trivials(db, dry_run=dry_run)

    # Apply clean media
    if apply_clean:
        apply_clean_media(db, dry_run=dry_run)

    if not dry_run and updates:
        db.save()
        print(f"\nDatabase saved with {len(updates)} literature-based updates.")

    return updates


def _apply_proxy_values(db, groups, fitter):
    """
    For media types that have no direct search results, use the Base value
    as a proxy with doubled CV.
    """
    print("\n--- Applying proxy values for missing media ---")
    all_media = ["Base", "Biochar", "GAC", "Iron Filings", "Wood Chip", "Zeolite"]
    proxy_params = ["Kd", "halfbio", "Kvol", "alfak"]  # Parameters that vary by media

    proxied = 0

    # Get all contaminant-parameter combos that have Base data
    base_combos = {
        (c, p) for (c, p, m) in groups if m == "Base"
    }

    for contam, param in sorted(base_combos):
        if param not in proxy_params:
            continue

        base_values = groups.get((contam, param, "Base"), [])
        if not base_values:
            continue

        # Fit Base distribution first
        base_fit = fitter.fit(base_values, parameter_type=param)

        for media in all_media:
            if media == "Base":
                continue

            # Skip if we already have direct data for this media
            if (contam, param, media) in groups:
                continue

            # Check if DB entry exists
            entry = db.get(contam, media, param)
            if entry is None:
                continue

            # Skip if entry already has a good distribution
            if (pd.notna(entry.get("distribution"))
                    and entry.get("reliability_score", 5) <= 3):
                continue

            # Use Base value with doubled CV
            proxy_fit = fitter.fit(base_values, parameter_type=param, is_proxy=True)

            update = {
                "avg": float(proxy_fit.avg),
                "param1": float(proxy_fit.param1),
                "param2": float(proxy_fit.param2),
                "distribution": proxy_fit.distribution,
                "cv": float(proxy_fit.cv),
                "sample_size": str(proxy_fit.n_values),
                "reliability_score": 5.0,
                "estimation_method": f"Proxy from Base media (doubled CV); {proxy_fit.method}",
                "estimation_tool": "process_search_results.py",
                "review_status": "draft",
                "notes": f"No direct {media} data; using Base values with doubled uncertainty",
            }

            db.update_entry(contam, media, param, **update)
            proxied += 1

    print(f"  Applied {proxied} proxy values (Base -> other media with doubled CV)")


def generate_fitting_report(contaminant=None):
    """
    Generate a markdown report of distribution fitting results.
    """
    LITERATURE_REVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    results = load_all_search_results(contaminant)
    if results.empty:
        print("No results to report on.")
        return

    groups, metadata = filter_and_group(results)
    fitter = DistributionFitter()

    # Group by contaminant for reporting
    by_contam = defaultdict(list)
    for (contam, param, media), values in sorted(groups.items()):
        by_contam[contam].append((param, media, values))

    for contam, entries in sorted(by_contam.items()):
        safe_name = contam.replace("[", "").replace("]", "").replace(" ", "_")
        report_path = LITERATURE_REVIEWS_DIR / f"{safe_name}_fitting_report.md"

        lines = [
            f"# Distribution Fitting Report: {contam}",
            f"",
            f"Generated: {date.today().isoformat()}",
            f"",
            f"## Summary",
            f"",
            f"| Parameter | Media | n | Distribution | Avg | CV | KS p-value |",
            f"|-----------|-------|---|-------------|-----|----|-----------:|",
        ]

        for param, media, values in entries:
            result = fitter.fit(values, parameter_type=param)
            ks_str = f"{result.ks_pvalue:.3f}" if result.ks_pvalue else "-"
            lines.append(
                f"| {param} | {media} | {result.n_values} | "
                f"{result.distribution} | {result.avg:.4g} | "
                f"{result.cv:.2f} | {ks_str} |"
            )

        lines.extend([
            "",
            "## Details",
            "",
        ])

        current_param = None
        for param, media, values in entries:
            if param != current_param:
                current_param = param
                lines.append(f"### {param}")
                lines.append("")

            result = fitter.fit(values, parameter_type=param)
            meta = metadata.get((contam, param, media), [])

            lines.append(f"**{media}** (n={result.n_values})")
            lines.append(f"- Distribution: {result.distribution}")
            lines.append(f"- Avg: {result.avg:.4g}")
            lines.append(f"- param1: {result.param1:.6g}, param2: {result.param2:.6g}")
            lines.append(f"- CV: {result.cv:.3f}")
            lines.append(f"- Method: {result.method}")

            if result.ks_pvalue is not None:
                lines.append(f"- KS p-value: {result.ks_pvalue:.4f}")
            if result.bootstrap_ci_param1:
                lines.append(f"- Bootstrap 95% CI param1: {result.bootstrap_ci_param1}")
            if result.bootstrap_ci_param2:
                lines.append(f"- Bootstrap 95% CI param2: {result.bootstrap_ci_param2}")
            if result.warnings:
                for w in result.warnings:
                    lines.append(f"- Warning: {w}")

            # Sources
            if meta:
                lines.append(f"- Sources:")
                for m in meta[:5]:
                    src = m.get("source", "")[:60]
                    yr = m.get("year", "")
                    rel = m.get("relevance", "")
                    lines.append(f"  - {src} ({yr}) [relevance={rel}]")

            lines.append("")

        report_path.write_text("\n".join(lines))
        print(f"  Report: {report_path.name}")

    print(f"\nReports written to {LITERATURE_REVIEWS_DIR}")


def print_statistics():
    """Print summary statistics of all search results."""
    results = load_all_search_results()
    if results.empty:
        print("No search results found.")
        return

    print("=" * 70)
    print("SEARCH RESULTS STATISTICS")
    print("=" * 70)

    print(f"\nTotal results: {len(results)}")
    print(f"Contaminants: {results['contaminant'].nunique()}")
    print(f"Parameters: {results['parameter'].nunique()}")

    print(f"\nBy relevance score:")
    for score in sorted(results["relevance_score"].dropna().unique()):
        n = (results["relevance_score"] == score).sum()
        print(f"  Score {int(score)}: {n:4d} ({100*n/len(results):.0f}%)")

    filtered = results[results["relevance_score"].fillna(0) >= MIN_RELEVANCE]
    print(f"\nAfter filtering (relevance >= {MIN_RELEVANCE}): {len(filtered)}")

    groups, _ = filter_and_group(results)
    print(f"\nUnique contaminant-parameter-media groups: {len(groups)}")

    # Sample size distribution
    sizes = [len(v) for v in groups.values()]
    if sizes:
        print(f"\nValues per group:")
        print(f"  Mean: {np.mean(sizes):.1f}")
        print(f"  Median: {np.median(sizes):.1f}")
        print(f"  Range: {min(sizes)}-{max(sizes)}")
        print(f"  Groups with n>=10: {sum(1 for s in sizes if s >= 10)}")
        print(f"  Groups with 3<=n<10: {sum(1 for s in sizes if 3 <= s < 10)}")
        print(f"  Groups with n==2: {sum(1 for s in sizes if s == 2)}")
        print(f"  Groups with n==1: {sum(1 for s in sizes if s == 1)}")

    print(f"\nBy parameter:")
    for param in sorted(results["parameter"].dropna().unique()):
        n = (results["parameter"] == param).sum()
        n_relevant = ((results["parameter"] == param)
                      & (results["relevance_score"].fillna(0) >= MIN_RELEVANCE)).sum()
        print(f"  {param:10s}: {n:4d} total, {n_relevant:4d} relevant (>={MIN_RELEVANCE})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Process literature search results into parameter distributions"
    )
    parser.add_argument("--preview", action="store_true",
                        help="Preview changes without modifying database")
    parser.add_argument("--apply", action="store_true",
                        help="Apply changes to the parameter database")
    parser.add_argument("--contaminant", type=str, default=None,
                        help="Process only one contaminant")
    parser.add_argument("--report", action="store_true",
                        help="Generate fitting reports")
    parser.add_argument("--stats", action="store_true",
                        help="Print search result statistics")
    parser.add_argument("--apply-clean-media", action="store_true",
                        help="Set cBack/skBack to 0 for all media")
    parser.add_argument("--apply-metal-trivials", action="store_true",
                        help="Set metal halfbio/Kvol to trivial values")
    parser.add_argument("--no-trivials", action="store_true",
                        help="Skip metal trivial values when using --apply")
    parser.add_argument("--no-clean", action="store_true",
                        help="Skip clean media when using --apply")

    args = parser.parse_args()

    if args.stats:
        print_statistics()
    elif args.report:
        generate_fitting_report(args.contaminant)
    elif args.apply_clean_media:
        db = ParameterDB()
        apply_clean_media(db, dry_run=False)
    elif args.apply_metal_trivials:
        db = ParameterDB()
        apply_metal_trivials(db, dry_run=False)
    elif args.preview:
        process_all(contaminant=args.contaminant, dry_run=True,
                    apply_trivials=not args.no_trivials,
                    apply_clean=not args.no_clean)
    elif args.apply:
        process_all(contaminant=args.contaminant, dry_run=False,
                    apply_trivials=not args.no_trivials,
                    apply_clean=not args.no_clean)
    else:
        parser.print_help()
