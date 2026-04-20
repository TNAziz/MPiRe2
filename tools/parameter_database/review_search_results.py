"""
Search Results Review Tool

Loads raw search results from the automated literature search agent,
presents candidates for human review, and stages accepted values for
database entry.

Usage:
    # Review results for a specific contaminant:
    python -m tools.parameter_database.review_search_results --contaminant Copper

    # Review all results:
    python -m tools.parameter_database.review_search_results --all

    # Apply accepted results to the database:
    python -m tools.parameter_database.review_search_results --apply-accepted

    # Show review progress:
    python -m tools.parameter_database.review_search_results --status
"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from tools.parameter_database.db_manager import ParameterDB

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SEARCH_RESULTS_DIR = ROOT_DIR / "data" / "parameters" / "search_results"
REVIEW_TRACKER_PATH = ROOT_DIR / "data" / "parameters" / "review_tracker.csv"

REVIEW_COLUMNS = [
    "contaminant", "media", "parameter",
    "search_date", "results_found", "results_accepted",
    "status", "reviewer", "notes",
]

VALID_DECISIONS = {"accept", "reject", "needs-full-text", "flag"}


def load_results(contaminant=None):
    """Load all search result CSVs, optionally filtered by contaminant."""
    csv_files = sorted(SEARCH_RESULTS_DIR.glob("*_results.csv"))
    if not csv_files:
        print("No results files found.")
        return pd.DataFrame()

    dfs = []
    for f in csv_files:
        try:
            df = pd.read_csv(f)
            if len(df) > 0:
                df["_source_file"] = f.name
                dfs.append(df)
        except Exception:
            continue

    if not dfs:
        return pd.DataFrame()

    combined = pd.concat(dfs, ignore_index=True)
    if contaminant:
        combined = combined[combined["contaminant"] == contaminant]

    return combined


def review_interactive(contaminant):
    """
    Interactive review of search results for a contaminant.
    Prints candidates and prompts for accept/reject decisions.
    """
    results = load_results(contaminant)
    if results.empty:
        print(f"No results found for {contaminant}")
        return

    # Sort by relevance (highest first), then parameter
    results = results.sort_values(
        ["parameter", "relevance_score"], ascending=[True, False]
    )

    print("=" * 70)
    print(f"REVIEW: {contaminant} ({len(results)} candidates)")
    print("=" * 70)
    print()

    # Add review columns if not present
    if "decision" not in results.columns:
        results["decision"] = ""
    if "reviewer_notes" not in results.columns:
        results["reviewer_notes"] = ""

    current_param = None
    for idx, row in results.iterrows():
        if row["parameter"] != current_param:
            current_param = row["parameter"]
            print(f"\n--- {current_param} ---")

        relevance = row.get("relevance_score", "?")
        value = row.get("value", "?")
        units = row.get("units", "?")
        media_reported = row.get("media_reported", "?")
        source = row.get("source_title", "unknown")[:60]
        year = row.get("year", "?")
        excerpt = str(row.get("excerpt", ""))[:100]

        print(f"\n  [{idx}] value={value} {units} | media={media_reported} | "
              f"relevance={relevance} | {source} ({year})")
        if excerpt and excerpt != "nan":
            print(f"       excerpt: {excerpt}...")

    print()
    print("To review, edit the CSV directly or use --apply-accepted after marking decisions.")
    print(f"Results file(s) in: {SEARCH_RESULTS_DIR}")

    return results


def generate_review_summary(results):
    """Generate a summary table of results grouped by parameter and media."""
    if results.empty:
        return

    print("\nSummary by parameter:")
    for param in sorted(results["parameter"].unique()):
        subset = results[results["parameter"] == param]
        accepted = subset[subset.get("decision", pd.Series()) == "accept"] if "decision" in subset.columns else pd.DataFrame()
        print(f"  {param:10s}: {len(subset)} candidates, {len(accepted)} accepted")


def apply_accepted_results():
    """
    Apply accepted search results to the parameter database.

    Looks for results with decision='accept' and updates/adds to the database.
    """
    results = load_results()
    if results.empty:
        print("No results to apply.")
        return

    if "decision" not in results.columns:
        print("No decisions found. Review results first by adding a 'decision' column.")
        return

    accepted = results[results["decision"] == "accept"]
    if accepted.empty:
        print("No accepted results to apply.")
        return

    db = ParameterDB()
    applied = 0

    for _, row in accepted.iterrows():
        contam = row["contaminant"]
        media = row["media"]
        param = row["parameter"]
        value = row["value"]
        source = row.get("source_title", "")
        url = row.get("source_url", "")
        year = row.get("year", "")

        entry = db.get(contam, media, param)
        if entry is None:
            print(f"  SKIP: no entry for {contam}/{media}/{param}")
            continue

        ref_str = f"{source} ({year})" if year else source
        db.update_entry(
            contam, media, param,
            avg=float(value),
            references=ref_str,
            ref_type="L",
            review_status="reviewed",
            notes=f"From literature search: {url}" if url else None,
        )
        applied += 1
        print(f"  Updated {contam}/{media}/{param} = {value}")

    if applied > 0:
        db.save()

    print(f"\nApplied {applied} accepted results to the database.")


def update_review_tracker(contaminant, parameter, results_found, results_accepted,
                          status="complete", reviewer="Claude Co-Work"):
    """Add or update an entry in the review tracker CSV."""
    if REVIEW_TRACKER_PATH.exists():
        tracker = pd.read_csv(REVIEW_TRACKER_PATH)
    else:
        tracker = pd.DataFrame(columns=REVIEW_COLUMNS)

    # Check if entry exists
    mask = (tracker["contaminant"] == contaminant) & (tracker["parameter"] == parameter)
    new_row = {
        "contaminant": contaminant,
        "media": "all",
        "parameter": parameter,
        "search_date": date.today().isoformat(),
        "results_found": results_found,
        "results_accepted": results_accepted,
        "status": status,
        "reviewer": reviewer,
        "notes": "",
    }

    if mask.any():
        for col, val in new_row.items():
            tracker.loc[mask, col] = val
    else:
        tracker = pd.concat([tracker, pd.DataFrame([new_row])], ignore_index=True)

    tracker.to_csv(REVIEW_TRACKER_PATH, index=False)


def show_status():
    """Show current review progress."""
    print("=" * 70)
    print("REVIEW STATUS")
    print("=" * 70)

    if REVIEW_TRACKER_PATH.exists():
        tracker = pd.read_csv(REVIEW_TRACKER_PATH)
        print(f"Tracked entries: {len(tracker)}")
        if len(tracker) > 0:
            print(tracker.to_string(index=False))
    else:
        print("No review tracker found yet.")

    print()

    # Check for results files
    csv_files = list(SEARCH_RESULTS_DIR.glob("*_results.csv"))
    print(f"Result files: {len(csv_files)}")
    total = 0
    for f in sorted(csv_files):
        try:
            df = pd.read_csv(f)
            n = len(df)
            total += n
            accepted = (df.get("decision", pd.Series()) == "accept").sum() if "decision" in df.columns else 0
            print(f"  {f.name}: {n} results, {accepted} accepted")
        except Exception:
            pass

    print(f"\nTotal results: {total}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Review literature search results")
    parser.add_argument("--contaminant", type=str, help="Review specific contaminant")
    parser.add_argument("--all", action="store_true", help="Review all results")
    parser.add_argument("--apply-accepted", action="store_true",
                        help="Apply accepted results to database")
    parser.add_argument("--status", action="store_true", help="Show review progress")
    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.apply_accepted:
        apply_accepted_results()
    elif args.contaminant:
        review_interactive(args.contaminant)
    elif args.all:
        results = load_results()
        if not results.empty:
            for contam in sorted(results["contaminant"].unique()):
                review_interactive(contam)
        else:
            print("No results found.")
    else:
        parser.print_help()
