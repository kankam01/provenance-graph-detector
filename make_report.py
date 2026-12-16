"""Build the provenance report and picture from one audit log."""
from pathlib import Path

from src.report import build_results, draw_graph, write_csv, write_summary

INPUT = "data/proc_exec_sample.txt"
OUTPUT_DIR = Path("reports")


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    results = build_results(INPUT)

    write_summary(results, INPUT, OUTPUT_DIR / "summary.txt")
    write_csv(results, OUTPUT_DIR / "ranked_pairs.csv")
    draw_graph(results, OUTPUT_DIR / "graph.png")

    print(f"ranked pairs: {len(results['rows'])}")
    print(f"wrote {OUTPUT_DIR}/summary.txt, {OUTPUT_DIR}/ranked_pairs.csv, {OUTPUT_DIR}/graph.png")


if __name__ == "__main__":
    main()
