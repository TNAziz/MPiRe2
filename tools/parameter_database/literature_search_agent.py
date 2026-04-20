"""
Automated Literature Search Agent

Searches for parameter values using web search and fetches accessible
content from open-access papers, EPA databases, and PubChem.

Designed to be run by Claude Co-Work agents via WebSearch/WebFetch tools.
Can also be run standalone to generate search task files for manual execution.

Usage:
    # Generate task files for Claude Co-Work agents:
    python -m tools.parameter_database.literature_search_agent --generate-tasks

    # Generate tasks for a single contaminant:
    python -m tools.parameter_database.literature_search_agent --generate-tasks --contaminant Copper

    # Process results after agent completes:
    python -m tools.parameter_database.literature_search_agent --summarize
"""
import argparse
import csv
import json
from datetime import date
from pathlib import Path

import pandas as pd

from tools.parameter_database.literature_search_config import (
    METALS,
    METAL_TRIVIAL,
    SearchConfig,
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SEARCH_RESULTS_DIR = ROOT_DIR / "data" / "parameters" / "search_results"
TASKS_DIR = SEARCH_RESULTS_DIR / "tasks"

# CSV columns for search results
RESULT_COLUMNS = [
    "contaminant",
    "media",
    "parameter",
    "value",
    "units",
    "media_reported",
    "pH",
    "temperature_C",
    "method",
    "source_title",
    "source_url",
    "year",
    "relevance_score",
    "excerpt",
    "search_date",
]


def generate_agent_prompt(contaminant, tasks, queries_per_task):
    """
    Generate a prompt for a Claude Co-Work agent to execute literature searches
    for a specific contaminant.

    Args:
        contaminant: contaminant name
        tasks: list of task dicts for this contaminant
        queries_per_task: dict of {(contaminant, media, parameter): [queries]}

    Returns:
        str: prompt text for the agent
    """
    # Group tasks by parameter
    by_param = {}
    for t in tasks:
        by_param.setdefault(t["parameter"], []).append(t)

    output_dir = SEARCH_RESULTS_DIR

    prompt = f"""You are a research assistant performing a systematic literature search for
transport/fate parameters of **{contaminant}** in bioretention (stormwater treatment) systems.

## Your Task

For each parameter listed below, use WebSearch to find published values, then use
WebFetch to read accessible pages and extract numerical parameter values.

## Output Format

For EACH value you find, record it as a row in a CSV file at:
`{output_dir}/{contaminant.replace('[','').replace(']','').replace(' ','_')}_results.csv`

CSV columns: {', '.join(RESULT_COLUMNS)}

Relevance scoring:
- 5 = Exact match (same contaminant, same media type, bioretention context)
- 4 = Same contaminant, analogous media (e.g., "sandy soil" for Base media)
- 3 = Same contaminant, different media but relevant conditions
- 2 = Related contaminant class, similar conditions
- 1 = Tangential or uncertain relevance

## Parameters to Search

"""
    for param, param_tasks in sorted(by_param.items()):
        media_list = [t["media"] for t in param_tasks]
        current_values = {t["media"]: t["current_avg"] for t in param_tasks}

        prompt += f"### {param}\n"
        prompt += f"Media types needed: {', '.join(media_list)}\n"
        prompt += f"Current values: {current_values}\n"

        # Include queries for first task as examples
        first_key = (contaminant, param_tasks[0]["media"], param)
        example_queries = queries_per_task.get(first_key, [])
        if example_queries:
            prompt += f"Search queries to try:\n"
            for q in example_queries[:4]:
                prompt += f"  - {q}\n"
        prompt += "\n"

    prompt += """## Important Notes

- Focus on QUANTITATIVE values with units. Skip qualitative descriptions.
- Record the experimental conditions (pH, temperature) when available.
- Prefer peer-reviewed sources over grey literature.
- For EPA databases, try to access ECOTOX (https://cfpub.epa.gov/ecotox/).
- For physicochemical properties, check PubChem compound pages.
- If a paper is behind a paywall, record the title, URL, and any values visible
  in the abstract. Set relevance_score to 1 and note "paywall" in the excerpt.
- Write results incrementally — don't wait until the end.
"""
    return prompt


def generate_task_files(contaminant_filter=None):
    """
    Generate task files that can be used by Claude Co-Work agents.

    Creates:
    - One JSON task file per contaminant with the agent prompt
    - A summary of all tasks
    """
    config = SearchConfig()
    tasks = config.get_search_tasks(contaminant=contaminant_filter)

    if not tasks:
        print("No search tasks found.")
        return

    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    SEARCH_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Group tasks by contaminant
    by_contam = {}
    for t in tasks:
        by_contam.setdefault(t["contaminant"], []).append(t)

    # Build queries for each task
    queries_per_task = {}
    for t in tasks:
        key = (t["contaminant"], t["media"], t["parameter"])
        queries_per_task[key] = config.build_queries(t)

    # Generate task files
    generated = []
    for contam, contam_tasks in sorted(by_contam.items()):
        safe_name = contam.replace("[", "").replace("]", "").replace(" ", "_")

        prompt = generate_agent_prompt(contam, contam_tasks, queries_per_task)

        task_file = TASKS_DIR / f"{safe_name}_search_task.json"
        task_data = {
            "contaminant": contam,
            "n_tasks": len(contam_tasks),
            "parameters": list(set(t["parameter"] for t in contam_tasks)),
            "media_types": list(set(t["media"] for t in contam_tasks)),
            "prompt": prompt,
            "output_csv": str(config.get_output_path(contam, "results")),
            "generated_date": date.today().isoformat(),
        }

        with open(task_file, "w") as f:
            json.dump(task_data, f, indent=2)

        generated.append((contam, len(contam_tasks), task_file))

    # Print summary
    print("=" * 70)
    print("GENERATED SEARCH TASK FILES")
    print("=" * 70)
    print(f"Total contaminants: {len(generated)}")
    print(f"Total search tasks: {sum(g[1] for g in generated)}")
    print()
    for contam, n_tasks, path in generated:
        print(f"  {contam:22s}: {n_tasks:3d} tasks -> {path.name}")
    print()
    print(f"Task files written to: {TASKS_DIR}")
    print()
    print("To run a search agent, use Claude Co-Work with the prompt from any task file.")
    print("Example:")
    print(f"  1. Read the prompt from {generated[0][2].name}")
    print(f"  2. Launch a Claude agent with that prompt")
    print(f"  3. Agent will write results to data/parameters/search_results/")

    return generated


def create_empty_results_csv(contaminant, parameter=None):
    """Create an empty results CSV with the correct headers."""
    safe_name = contaminant.replace("[", "").replace("]", "").replace(" ", "_")
    suffix = f"_{parameter}" if parameter else "_results"
    path = SEARCH_RESULTS_DIR / f"{safe_name}{suffix}.csv"

    if not path.exists():
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(RESULT_COLUMNS)
        print(f"Created {path.name}")

    return path


def summarize_results():
    """Summarize all search results found so far."""
    print("=" * 70)
    print("SEARCH RESULTS SUMMARY")
    print("=" * 70)

    csv_files = list(SEARCH_RESULTS_DIR.glob("*_results.csv"))
    if not csv_files:
        print("No results files found yet.")
        print(f"Expected location: {SEARCH_RESULTS_DIR}")
        return

    total_results = 0
    for csv_file in sorted(csv_files):
        try:
            df = pd.read_csv(csv_file)
            n = len(df)
            if n > 0:
                total_results += n
                contam = df["contaminant"].iloc[0] if "contaminant" in df.columns else csv_file.stem
                params = df["parameter"].unique() if "parameter" in df.columns else ["?"]
                avg_relevance = df["relevance_score"].mean() if "relevance_score" in df.columns else 0
                print(f"  {csv_file.name}: {n} results, params={list(params)}, avg_relevance={avg_relevance:.1f}")
        except Exception as e:
            print(f"  {csv_file.name}: error reading ({e})")

    print(f"\nTotal results across all files: {total_results}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Literature search agent for MPiRe2 parameters")
    parser.add_argument("--generate-tasks", action="store_true",
                        help="Generate task files for Claude Co-Work agents")
    parser.add_argument("--contaminant", type=str, default=None,
                        help="Filter to a single contaminant")
    parser.add_argument("--summarize", action="store_true",
                        help="Summarize search results found so far")
    args = parser.parse_args()

    if args.generate_tasks:
        generate_task_files(contaminant_filter=args.contaminant)
    elif args.summarize:
        summarize_results()
    else:
        parser.print_help()
