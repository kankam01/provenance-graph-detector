"""Build the provenance report and picture from one audit log."""
import sys
from pathlib import Path

from src.report import build_results, write_csv, write_summary
from src.visual import draw_graph

DEFAULT_INPUT = "examples/sample_capture.txt"
OUTPUT_DIR = Path("reports")


def main():
    """Read one log, then write the summary, the ranking and the picture."""
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT
    if not Path(path).exists():
        raise SystemExit(f"no such log: {path}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    results = build_results(path)

    write_summary(results, path, OUTPUT_DIR / "summary.txt")
    write_csv(results, OUTPUT_DIR / "ranked_pairs.csv")
    draw_graph(results, OUTPUT_DIR / "graph.png")

    print(f"input: {path}")
    print(f"distinct pairs scored (last 20%): {len(results['rows'])}")
    print(f"wrote {OUTPUT_DIR}/summary.txt, {OUTPUT_DIR}/ranked_pairs.csv, {OUTPUT_DIR}/graph.png")


if __name__ == "__main__":
    main()
