"""Report how many program pairs the baseline never saw."""
from pathlib import Path

from src.parse_audit import (
    build_program_edges,
    count_pairs,
    find_rare_pairs,
    group_events,
    split_edges,
    summarize_event,
)


def load_summaries(path):
    """Read the ausearch sample and summarize every event in it."""
    lines = Path(path).read_text().splitlines()
    return [summarize_event(event) for event in group_events(lines)]


def main():
    summaries = load_summaries("data/proc_exec_sample.txt")
    program_edges = build_program_edges(summaries)
    baseline_edges, check_edges = split_edges(program_edges)

    baseline_counts = count_pairs(baseline_edges)
    rare = find_rare_pairs(check_edges, baseline_counts)
    check_counts = count_pairs(check_edges)

    print(f"events: {len(summaries)}")
    print(f"program pairs: {len(program_edges)}")
    print(f"baseline pairs: {len(baseline_edges)} ({len(baseline_counts)} distinct)")
    print(f"pairs in the part being tested: {len(check_edges)} ({len(check_counts)} distinct)")
    print(f"pairs the baseline never saw: {len(rare)} "
          f"({len(rare) / len(check_counts):.1%} of distinct pairs)")

    print("\ntop 15 rarest pairs (parent -> child):")
    for (parent, child), seen_before, seen_now in rare[:15]:
        print(f"  before={seen_before:<3d} now={seen_now:<4d} {parent} -> {child}")


if __name__ == "__main__":
    main()
