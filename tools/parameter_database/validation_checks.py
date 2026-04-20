"""
Validation Checks

Automated consistency checks for the MPiRe2 parameter database.
Verifies physical bounds, cross-parameter consistency, and distribution
parameter correctness.

Usage:
    python -m tools.parameter_database.validation_checks
    python -m tools.parameter_database.validation_checks --verbose
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from tools.parameter_database.db_manager import ParameterDB
from tools.parameter_database.literature_search_config import METALS

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


# Physical bounds for each parameter
BOUNDS = {
    "Dm": (1e-11, 1e-8, "m2/s"),        # Molecular diffusion coefficient
    "Kd": (0, 1e7, "L/kg"),              # Partition coefficient
    "halfbio": (0, 1e11, "days"),         # Biodegradation half-life
    "Kvol": (0, 1e8, "1/d"),             # Volatilization rate
    "alfak": (0, 1e3, "1/s"),            # Kinetic sorption rate
    "cBack": (0, 1e3, "mg/L"),           # Background concentration
    "skBack": (0, 1e6, "mg/kg"),         # Soil background concentration
    "CPUmin": (0, 1e3, "mg/L"),          # Min plant uptake conc
    "Imax": (0, 1e6, "mg/kg/d"),         # Max plant uptake rate
    "Km": (0, 1e5, "mg/L"),             # Half-saturation constant
}


def check_physical_bounds(db, verbose=False):
    """Check all parameter values are within physical bounds."""
    issues = []
    for param, (lo, hi, units) in BOUNDS.items():
        subset = db.list_entries(parameter=param)
        for _, row in subset.iterrows():
            avg = row["avg"]
            if pd.isna(avg):
                continue
            if avg < lo or avg > hi:
                issues.append(
                    f"  OUT OF BOUNDS: {row['contaminant']}/{row['media']}/{param} "
                    f"= {avg} (expected [{lo}, {hi}] {units})"
                )

    print(f"\nPhysical bounds check: {len(issues)} issue(s)")
    if verbose or issues:
        for issue in issues:
            print(issue)
    return issues


def check_metal_constraints(db, verbose=False):
    """Verify metals have halfbio=~1e10 and Kvol=~0."""
    issues = []
    for contam in METALS:
        for media in ["Base", "Biochar", "GAC", "Iron Filings", "Wood Chip", "Zeolite"]:
            # halfbio should be very large (non-degradable)
            entry = db.get(contam, media, "halfbio")
            if entry and entry["avg"] < 1e7:
                issues.append(
                    f"  METAL halfbio too low: {contam}/{media}/halfbio "
                    f"= {entry['avg']:.2g} (expected >= 1e7)"
                )

            # Kvol should be zero (non-volatile)
            entry = db.get(contam, media, "Kvol")
            if entry and entry["avg"] > 1e-6:
                issues.append(
                    f"  METAL Kvol too high: {contam}/{media}/Kvol "
                    f"= {entry['avg']:.2g} (expected ~0)"
                )

    print(f"\nMetal constraints check: {len(issues)} issue(s)")
    if verbose or issues:
        for issue in issues:
            print(issue)
    return issues


def check_distribution_params(db, verbose=False):
    """Verify distribution parameters are consistent with avg."""
    issues = []

    for _, row in db.df.iterrows():
        dist = row.get("distribution")
        if pd.isna(dist):
            continue

        avg = row["avg"]
        p1 = row["param1"]
        p2 = row["param2"]
        contam = row["contaminant"]
        media = row["media"]
        param = row["parameter"]

        if pd.isna(p1) or pd.isna(p2):
            issues.append(
                f"  MISSING PARAMS: {contam}/{media}/{param} has "
                f"distribution={dist} but param1={p1}, param2={p2}"
            )
            continue

        if dist == "uniform":
            if p1 > p2:
                issues.append(
                    f"  UNIFORM BOUNDS: {contam}/{media}/{param} "
                    f"param1={p1} > param2={p2}"
                )
            # Check avg is between bounds (with tolerance)
            expected_avg = (p1 + p2) / 2
            if abs(avg) > 0 and abs(expected_avg - avg) / abs(avg) > 0.5:
                if verbose:
                    issues.append(
                        f"  UNIFORM AVG MISMATCH: {contam}/{media}/{param} "
                        f"avg={avg:.4g} but midpoint={expected_avg:.4g}"
                    )

        elif dist == "lognormal":
            if p2 < 0:
                issues.append(
                    f"  LOGNORMAL SIGMA: {contam}/{media}/{param} "
                    f"sigma_ln={p2} < 0"
                )
            if avg > 0 and p2 > 0:
                # Check: exp(mu + sigma^2/2) should approximate avg
                expected_mean = np.exp(p1 + p2 ** 2 / 2)
                ratio = expected_mean / avg if avg != 0 else float("inf")
                if ratio > 10 or ratio < 0.1:
                    if verbose:
                        issues.append(
                            f"  LOGNORMAL MEAN MISMATCH: {contam}/{media}/{param} "
                            f"avg={avg:.4g} but E[X]={expected_mean:.4g} "
                            f"(ratio={ratio:.2f})"
                        )

        elif dist == "normal":
            if p2 < 0:
                issues.append(
                    f"  NORMAL SIGMA: {contam}/{media}/{param} "
                    f"sigma={p2} < 0"
                )

    print(f"\nDistribution parameter check: {len(issues)} issue(s)")
    if verbose or issues:
        for issue in issues:
            print(issue)
    return issues


def check_media_ordering(db, verbose=False):
    """
    Check expected media ordering for Kd:
    Generally, GAC >= Biochar >= Base for organics (higher sorption on carbon).
    This is a soft check (warning, not error).
    """
    issues = []
    organics = set(db.df["contaminant"].unique()) - METALS

    for contam in sorted(organics):
        base = db.get(contam, "Base", "Kd")
        biochar = db.get(contam, "Biochar", "Kd")
        gac = db.get(contam, "GAC", "Kd")

        if base and biochar and gac:
            kd_base = base["avg"]
            kd_biochar = biochar["avg"]
            kd_gac = gac["avg"]

            if kd_base > kd_gac * 10:  # Allow order of magnitude tolerance
                issues.append(
                    f"  Kd ORDERING: {contam} Base Kd ({kd_base:.1f}) "
                    f">> GAC Kd ({kd_gac:.1f})"
                )
            if kd_base > kd_biochar * 10:
                issues.append(
                    f"  Kd ORDERING: {contam} Base Kd ({kd_base:.1f}) "
                    f">> Biochar Kd ({kd_biochar:.1f})"
                )

    print(f"\nMedia ordering check (soft): {len(issues)} warning(s)")
    if verbose or issues:
        for issue in issues:
            print(issue)
    return issues


def check_cross_parameter(db, verbose=False):
    """
    Check cross-parameter consistency:
    - Dm should be the same across all media for a given contaminant
    - cBack/skBack should be 0 for all media (clean media assumption)
    """
    issues = []
    all_media = ["Base", "Biochar", "GAC", "Iron Filings", "Wood Chip", "Zeolite"]

    for contam in sorted(db.df["contaminant"].unique()):
        # Dm should be constant across media
        dm_values = []
        for media in all_media:
            entry = db.get(contam, media, "Dm")
            if entry and pd.notna(entry["avg"]):
                dm_values.append(entry["avg"])

        if dm_values and len(set(dm_values)) > 1:
            dm_range = max(dm_values) / min(dm_values) if min(dm_values) > 0 else float("inf")
            if dm_range > 1.01:  # Allow 1% tolerance
                issues.append(
                    f"  Dm VARIES: {contam} Dm varies across media: "
                    f"{[f'{v:.2e}' for v in dm_values]}"
                )

        # cBack/skBack should be 0
        for param in ("cBack", "skBack"):
            for media in all_media:
                entry = db.get(contam, media, param)
                if entry and entry["avg"] != 0:
                    issues.append(
                        f"  NON-ZERO BACKGROUND: {contam}/{media}/{param} "
                        f"= {entry['avg']}"
                    )

    print(f"\nCross-parameter check: {len(issues)} issue(s)")
    if verbose or issues:
        for issue in issues:
            print(issue)
    return issues


def run_all_checks(verbose=False):
    """Run all validation checks."""
    print("=" * 70)
    print("PARAMETER DATABASE VALIDATION")
    print("=" * 70)

    db = ParameterDB()

    # Schema validation
    print("\n--- Schema Validation ---")
    schema_issues = db.validate()

    # Physical bounds
    print("\n--- Physical Bounds ---")
    bounds_issues = check_physical_bounds(db, verbose)

    # Metal constraints
    print("\n--- Metal Constraints ---")
    metal_issues = check_metal_constraints(db, verbose)

    # Distribution parameters
    print("\n--- Distribution Parameters ---")
    dist_issues = check_distribution_params(db, verbose)

    # Media ordering
    print("\n--- Media Ordering ---")
    ordering_issues = check_media_ordering(db, verbose)

    # Cross-parameter
    print("\n--- Cross-Parameter Consistency ---")
    cross_issues = check_cross_parameter(db, verbose)

    # Summary
    total = (len(schema_issues) + len(bounds_issues) + len(metal_issues)
             + len(dist_issues) + len(ordering_issues) + len(cross_issues))

    print("\n" + "=" * 70)
    print(f"TOTAL ISSUES: {total}")
    print(f"  Schema:        {len(schema_issues)}")
    print(f"  Bounds:        {len(bounds_issues)}")
    print(f"  Metal:         {len(metal_issues)}")
    print(f"  Distribution:  {len(dist_issues)}")
    print(f"  Media order:   {len(ordering_issues)}")
    print(f"  Cross-param:   {len(cross_issues)}")
    print("=" * 70)

    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate parameter database")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show all issues including soft warnings")
    args = parser.parse_args()
    run_all_checks(verbose=args.verbose)
