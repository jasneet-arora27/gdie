"""Export the dashboard model and the winner of notebook 03."""

import argparse
from pathlib import Path

import psycopg

from gdie.artifacts import DASHBOARD_FILE, MODEL_DIR, SELECTED_FILE, save_model
from gdie.data import load_examples, load_selection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--dashboard-only", action="store_true", help="Export OLS after running only notebooks 01 and 02.")
    args = parser.parse_args()
    try:
        examples = load_examples()
        selections = [(DASHBOARD_FILE, "OLS", "base", {})]
        if not args.dashboard_only:
            selected = load_selection()
            if selected is None:
                parser.error("Run notebook 03 to select a model first, or pass --dashboard-only.")
            selections.append((SELECTED_FILE, selected["model_name"], selected["feature_set"], selected["params"]))
        for filename, name, features, params in selections:
            path = args.output_dir / filename
            metadata = save_model(path, examples, name, features, params)
            first, last = metadata["target_years"]
            print(f"{path} | {name} ({features}) | {metadata['training_rows']:,} rows | target years {first}-{last}")
    except (RuntimeError, ValueError, OSError, psycopg.Error) as error:
        parser.exit(1, f"Model export failed: {error}\n")


if __name__ == "__main__":
    main()
