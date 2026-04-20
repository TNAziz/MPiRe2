"""
Literature Search Configuration

Defines the search matrix and query templates for automated parameter
literature review using Claude Co-Work WebSearch/WebFetch.

Usage:
    from tools.parameter_database.literature_search_config import SearchConfig
    config = SearchConfig()
    gaps = config.get_search_tasks()          # all gaps needing literature
    queries = config.build_queries(gaps[0])   # queries for one gap
"""
from pathlib import Path

import pandas as pd

from tools.parameter_database.db_manager import ParameterDB

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SEARCH_RESULTS_DIR = ROOT_DIR / "data" / "parameters" / "search_results"

# ======================================================================
# Query templates per parameter type
# Each returns a list of search queries to try (broadening progressively)
# ======================================================================
QUERY_TEMPLATES = {
    "Kd": [
        '"{contaminant}" "partition coefficient" OR "Kd" OR "sorption coefficient" "{media}" bioretention OR biofilter OR stormwater',
        '"{contaminant}" "partition coefficient" OR "Kd" OR "distribution coefficient" "{media}" soil OR sediment',
        '"{contaminant}" "sorption" OR "adsorption" "{media}" Kd OR "partition coefficient"',
        '"{contaminant}" Kd L/kg sorption isotherm',
    ],
    "halfbio": [
        '"{contaminant}" "half-life" OR "biodegradation rate" soil aerobic',
        '"{contaminant}" "first-order decay" OR "biodegradation half-life" environment',
        '"{contaminant}" biodegradation rate constant soil water',
    ],
    "Kvol": [
        '"{contaminant}" "Henry\'s law constant" OR "volatilization rate"',
        '"{contaminant}" "Henry constant" dimensionless volatilization',
        '"{contaminant}" air-water partition coefficient volatility',
    ],
    "alfak": [
        '"{contaminant}" "sorption kinetics" OR "kinetic sorption rate" "{media}"',
        '"{contaminant}" "pseudo-second-order" OR "intraparticle diffusion" "{media}" sorption',
        '"{contaminant}" sorption kinetics rate constant soil',
    ],
    "cBack": [
        '"{contaminant}" "background concentration" bioretention OR biofilter OR stormwater effluent',
        '"{contaminant}" baseline concentration soil leachate',
    ],
    "skBack": [
        '"{contaminant}" "background" OR "native" concentration soil mg/kg',
        '"{contaminant}" soil background sorbed concentration',
    ],
    "CPUmin": [
        '"{contaminant}" "plant uptake" OR "phytoremediation" "Michaelis-Menten" OR rhizofiltration',
        '"{contaminant}" plant uptake rate bioretention vegetation',
    ],
    "Imax": [
        '"{contaminant}" "plant uptake" OR "phytoremediation" "maximum uptake rate"',
        '"{contaminant}" Imax plant uptake kinetics',
    ],
    "Km": [
        '"{contaminant}" "half-saturation constant" plant uptake',
        '"{contaminant}" Km Michaelis-Menten plant',
    ],
}

# Open databases to search for specific parameter types
DATABASE_QUERIES = {
    "Kd": [
        'site:epa.gov "{contaminant}" Kd partition coefficient',
        '"{contaminant}" ECOTOX sorption partition coefficient',
    ],
    "halfbio": [
        'site:epa.gov "{contaminant}" biodegradation half-life',
        '"{contaminant}" PubChem biodegradation environmental fate',
        '"{contaminant}" ATSDR toxicological profile half-life',
    ],
    "Kvol": [
        '"{contaminant}" PubChem "Henry\'s law" OR "vapor pressure"',
        'site:epa.gov "{contaminant}" Henry law constant',
    ],
}

# Contaminant synonyms for broader search coverage
CONTAMINANT_SYNONYMS = {
    "Benzo[a]pyrene": ["benzo(a)pyrene", "BaP", "benzo-a-pyrene"],
    "DEHP": ["di(2-ethylhexyl) phthalate", "bis(2-ethylhexyl) phthalate", "BEHP"],
    "SRP": ["soluble reactive phosphorus", "orthophosphate", "PO4"],
    "TCPP": ["tris(1-chloro-2-propyl) phosphate", "TCIPP"],
    "Pentachlorophenol": ["PCP", "pentachlorophenol"],
    "Bifenthrin": ["bifenthrin pyrethroid"],
    "Carbendazim": ["carbendazim fungicide", "MBC"],
    "Fipronil": ["fipronil insecticide"],
}

# Media synonyms
MEDIA_SYNONYMS = {
    "Base": ["sand", "loamy sand", "bioretention soil", "bioretention media", "filter media"],
    "Biochar": ["biochar", "activated biochar", "pyrolyzed biomass"],
    "GAC": ["granular activated carbon", "activated carbon", "GAC"],
    "Iron Filings": ["zero-valent iron", "ZVI", "iron filings", "iron amendment"],
    "Wood Chip": ["wood chip", "wood mulch", "woodchip"],
    "Zeolite": ["zeolite", "clinoptilolite", "natural zeolite"],
}

# Parameters that are trivially zero/infinite for metals
METALS = {"Cadmium", "Copper", "Lead", "Nickel", "Zinc"}
METAL_TRIVIAL = {
    "halfbio": 1e10,      # metals don't biodegrade
    "Kvol": 0.0,          # metals don't volatilize
}

# Priority ordering for search tasks
PARAMETER_PRIORITY = {
    "Kd": 1,
    "halfbio": 2,
    "Kvol": 3,
    "alfak": 4,
    "cBack": 5,
    "skBack": 6,
    "CPUmin": 7,
    "Imax": 8,
    "Km": 9,
    "Dm": 10,  # already filled by estimate_dm.py
}


class SearchConfig:
    """Manages the literature search matrix and query generation."""

    def __init__(self):
        self.db = ParameterDB()

    def get_search_tasks(self, parameter=None, contaminant=None):
        """
        Identify database entries that need literature search.

        Returns list of dicts with keys: contaminant, media, parameter,
        current_avg, has_distribution, reliability_score, priority.
        """
        tasks = []

        for _, row in self.db.df.iterrows():
            # Skip if already has a good distribution
            if pd.notna(row["distribution"]) and row.get("reliability_score", 5) <= 3:
                continue

            # Skip Dm (handled by estimate_dm.py)
            if row["parameter"] == "Dm":
                continue

            # Skip metal trivial parameters
            if row["contaminant"] in METALS and row["parameter"] in METAL_TRIVIAL:
                continue

            # Apply filters
            if parameter and row["parameter"] != parameter:
                continue
            if contaminant and row["contaminant"] != contaminant:
                continue

            needs_search = (
                pd.isna(row["distribution"])
                or row.get("reliability_score", 5) >= 5
                or row.get("review_status") == "original"
            )

            if needs_search:
                tasks.append({
                    "contaminant": row["contaminant"],
                    "media": row["media"],
                    "parameter": row["parameter"],
                    "current_avg": row["avg"],
                    "has_distribution": pd.notna(row["distribution"]),
                    "reliability_score": row.get("reliability_score"),
                    "priority": PARAMETER_PRIORITY.get(row["parameter"], 99),
                })

        # Sort by priority then contaminant
        tasks.sort(key=lambda t: (t["priority"], t["contaminant"], t["media"]))
        return tasks

    def build_queries(self, task):
        """
        Build search queries for a specific task.

        Args:
            task: dict with contaminant, media, parameter keys

        Returns:
            list of query strings
        """
        contam = task["contaminant"]
        media = task["media"]
        param = task["parameter"]

        templates = QUERY_TEMPLATES.get(param, [])
        db_templates = DATABASE_QUERIES.get(param, [])

        queries = []

        # Primary queries with exact names
        for tmpl in templates:
            q = tmpl.format(contaminant=contam, media=media)
            queries.append(q)

        # Database-specific queries
        for tmpl in db_templates:
            q = tmpl.format(contaminant=contam)
            queries.append(q)

        # Synonym-expanded queries (first template only, to limit volume)
        synonyms = CONTAMINANT_SYNONYMS.get(contam, [])
        if synonyms and templates:
            for syn in synonyms[:2]:  # limit to 2 synonyms
                q = templates[0].format(contaminant=syn, media=media)
                queries.append(q)

        return queries

    def get_output_path(self, contaminant, parameter):
        """Get the CSV output path for search results."""
        safe_name = contaminant.replace("[", "").replace("]", "").replace(" ", "_")
        return SEARCH_RESULTS_DIR / f"{safe_name}_{parameter}.csv"

    def summary(self):
        """Print search task summary."""
        tasks = self.get_search_tasks()

        print("=" * 70)
        print("LITERATURE SEARCH TASK SUMMARY")
        print("=" * 70)
        print(f"Total tasks: {len(tasks)}")
        print()

        # By parameter
        print("Tasks by parameter:")
        by_param = {}
        for t in tasks:
            by_param.setdefault(t["parameter"], 0)
            by_param[t["parameter"]] += 1
        for param in sorted(by_param, key=lambda p: PARAMETER_PRIORITY.get(p, 99)):
            print(f"  {param:10s}: {by_param[param]:3d}")
        print()

        # By contaminant
        print("Tasks by contaminant:")
        by_contam = {}
        for t in tasks:
            by_contam.setdefault(t["contaminant"], 0)
            by_contam[t["contaminant"]] += 1
        for contam in sorted(by_contam):
            print(f"  {contam:22s}: {by_contam[contam]:3d}")
        print()

        # Tasks without any distribution (highest priority)
        no_dist = [t for t in tasks if not t["has_distribution"]]
        print(f"Tasks with NO distribution (highest priority): {len(no_dist)}")

        return tasks


if __name__ == "__main__":
    config = SearchConfig()
    config.summary()
