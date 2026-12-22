"""Write a readable report from one audit log."""
from pathlib import Path

import networkx as nx

from src.detect import drop_noise, novelty, score_pairs, seen_programs
from src.graph import build_graph, load_program_edges
from src.parse_audit import count_pairs, split_edges

FLAGGED_ROWS = 20


def top_items(scores, limit=10):
    """Return the (name, score) pairs with the highest score."""
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]


def build_results(path, novelty_weight=0.5):
    """Load a log and return everything the report needs."""
    edges = load_program_edges(path)
    cleaned, dropped = drop_noise(edges)
    baseline_edges, check_edges = split_edges(cleaned)
    baseline_counts = count_pairs(baseline_edges)
    baseline_graph = build_graph(baseline_edges)
    betweenness = nx.betweenness_centrality(baseline_graph)
    rows = score_pairs(
        check_edges,
        baseline_counts,
        betweenness,
        seen_programs(baseline_edges),
        novelty_weight,
    )
    return {
        "edges": edges,
        "cleaned": cleaned,
        "dropped": dropped,
        "baseline_edges": baseline_edges,
        "check_edges": check_edges,
        "baseline_graph": baseline_graph,
        "betweenness": betweenness,
        "rows": rows,
    }


def write_summary(results, path, out_path):
    """Write the counts, the bridges and the ranked pairs as plain text."""
    baseline_graph = results["baseline_graph"]
    rows = results["rows"]
    dropped = results["dropped"]
    baseline_programs = seen_programs(results["baseline_edges"])
    baseline_counts = count_pairs(results["baseline_edges"])
    test_counts = count_pairs(results["check_edges"])
    unseen = [pair for pair in test_counts if pair not in baseline_counts]
    share = f"{len(unseen) / len(test_counts):.1%}" if test_counts else "none to score"

    lines = [
        "Provenance report",
        f"input: {path}",
        "",
        f"pairs read: {len(results['edges'])}",
        f"dropped: {dropped['self_loops']} self-loops, {dropped['boot']} boot-time, "
        f"{dropped['missing_exe']} with no exe",
        f"kept: {len(results['cleaned'])}   baseline: {len(results['baseline_edges'])}   "
        f"test: {len(results['check_edges'])}",
        f"baseline graph: {baseline_graph.number_of_nodes()} programs, "
        f"{baseline_graph.number_of_edges()} pairs",
        f"pairs in the test part the baseline never saw: {len(unseen)} of "
        f"{len(test_counts)} distinct ({share})",
        "",
        "Bridges in the baseline (how much of the graph runs through a program):",
    ]
    for exe, score in top_items(results["betweenness"], 10):
        lines.append(f"  {score:.4f}  {exe}")

    lines += ["", f"Top {min(FLAGGED_ROWS, len(rows))} flagged pairs:"]
    lines.append("  score  r=rarity  b=bridge  n=times seen  new=programs the baseline never saw")
    for position, (pair, count, pair_rarity, bridge, score) in enumerate(rows[:FLAGGED_ROWS], start=1):
        parent, child = pair
        new_programs = novelty(pair, baseline_programs)
        mark = f"  new={new_programs}" if new_programs else ""
        lines.append(
            f"  {position:>2}. {score:.4f}  r={pair_rarity:.3f} b={bridge:.4f} n={count:<4d}{mark}  "
            f"{parent} -> {child}"
        )

    Path(out_path).write_text("\n".join(lines) + "\n")


def write_csv(results, out_path):
    """Write the full ranking as CSV so it can be sorted in a spreadsheet."""
    lines = ["parent,child,times_seen,rarity,bridge,score"]
    for (parent, child), count, pair_rarity, bridge, score in results["rows"]:
        lines.append(f"{parent},{child},{count},{pair_rarity:.4f},{bridge:.6f},{score:.6f}")
    Path(out_path).write_text("\n".join(lines) + "\n")
