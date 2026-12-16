"""Write a readable report and a picture from one audit log."""
from pathlib import Path

import networkx as nx

from src.detect import drop_noise, program_name, score_pairs, seen_programs
from src.graph import build_graph, load_program_edges
from src.parse_audit import count_pairs, split_edges

FLAGGED_PAIRS = 10
KEPT_NODES = 40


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
        "",
        "Bridges in the baseline (how much of the graph runs through a program):",
    ]
    for exe, score in top_items(results["betweenness"], 10):
        lines.append(f"  {score:.4f}  {exe}")

    lines += ["", f"Top {min(20, len(rows))} flagged pairs:"]
    for position, (pair, count, pair_rarity, bridge, score) in enumerate(rows[:20], start=1):
        parent, child = pair
        lines.append(
            f"  {position:>2}. {score:.4f}  r={pair_rarity:.3f} b={bridge:.4f} n={count:<4d} "
            f"{parent} -> {child}"
        )

    Path(out_path).write_text("\n".join(lines) + "\n")


def write_csv(results, out_path):
    """Write the full ranking as CSV so it can be sorted in a spreadsheet."""
    lines = ["parent,child,times_seen,rarity,bridge,score"]
    for (parent, child), count, pair_rarity, bridge, score in results["rows"]:
        lines.append(f"{parent},{child},{count},{pair_rarity:.4f},{bridge:.6f},{score:.6f}")
    Path(out_path).write_text("\n".join(lines) + "\n")


def important_nodes(graph, flagged, limit=KEPT_NODES):
    """Return the busiest programs plus both ends of every flagged pair."""
    keep = set()
    for parent, child in flagged:
        keep.add(parent)
        keep.add(child)
    for exe, _ in top_items(dict(graph.degree), limit):
        keep.add(exe)
    return {exe for exe in keep if exe in graph}


def spread_overlaps(position, minimum=0.12, rounds=120):
    """Push apart nodes the layout stacked, so their names stay readable.

    Programs with identical connections land on the same point, which is
    unreadable once every node carries a label.
    """
    points = {node: list(xy) for node, xy in position.items()}
    names = sorted(points)
    for _ in range(rounds):
        moved = False
        for index, first in enumerate(names):
            for second in names[index + 1:]:
                dx = points[second][0] - points[first][0]
                dy = points[second][1] - points[first][1]
                distance = (dx * dx + dy * dy) ** 0.5
                if distance >= minimum:
                    continue
                if distance == 0:
                    dx, dy, distance = 1.0, 0.0, 1.0
                push = (minimum - distance) / 2
                points[first][0] -= dx / distance * push
                points[first][1] -= dy / distance * push
                points[second][0] += dx / distance * push
                points[second][1] += dy / distance * push
                moved = True
        if not moved:
            break
    return {node: (xy[0], xy[1]) for node, xy in points.items()}


def draw_graph(results, out_path):
    """Draw the busiest part of the graph, with the flagged pairs in red."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        raise SystemExit(
            "matplotlib is missing. Install it with: .venv/bin/pip install matplotlib"
        )

    graph = build_graph(results["cleaned"])
    flagged = [row[0] for row in results["rows"][:FLAGGED_PAIRS]]
    small = graph.subgraph(important_nodes(graph, flagged))

    # Betweenness is recomputed inside this smaller view, so the colours answer
    # "how central is this program among the ones on screen".
    betweenness = nx.betweenness_centrality(small)
    position = spread_overlaps(nx.spring_layout(small, k=1.3, seed=7, iterations=400))

    normal_edges = [(a, b) for a, b in small.edges() if (a, b) not in flagged]
    flagged_edges = [(a, b) for a, b in small.edges() if (a, b) in flagged]
    flagged_nodes = {exe for pair in flagged for exe in pair}

    degrees = dict(small.degree)
    sizes = [80 + 30 * degrees[exe] for exe in small.nodes()]
    colours = [betweenness[exe] for exe in small.nodes()]

    # Labels sit outside each node, on the side facing away from the middle, so
    # they cover neither their own dot nor a neighbour's.
    left_labels = {exe: (x - 0.035, y) for exe, (x, y) in position.items() if x < 0}
    right_labels = {exe: (x + 0.035, y) for exe, (x, y) in position.items() if x >= 0}

    figure, axis = plt.subplots(figsize=(18, 12))
    nx.draw_networkx_edges(
        small, position, edgelist=normal_edges, edge_color="#c8c8c8", width=0.6,
        alpha=0.6, arrows=True, arrowsize=6, ax=axis,
    )
    nx.draw_networkx_edges(
        small, position, edgelist=flagged_edges, edge_color="#d62728", width=2.2,
        arrows=True, arrowsize=16, connectionstyle="arc3,rad=0.12", ax=axis,
    )
    nodes = nx.draw_networkx_nodes(
        small, position, node_size=sizes, node_color=colours, cmap="viridis",
        linewidths=0.4, edgecolors="white", ax=axis,
    )

    def draw_labels(place, alignment, **style):
        """Draw the names for one side of the picture."""
        if not place:
            return
        nx.draw_networkx_labels(
            small, place, labels={exe: program_name(exe) for exe in place},
            font_size=9, horizontalalignment=alignment, ax=axis,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=0.15),
            **style,
        )

    draw_labels(left_labels, "right")
    draw_labels(right_labels, "left")
    draw_labels({e: p for e, p in left_labels.items() if e in flagged_nodes}, "right",
                font_color="#a00000", font_weight="bold")
    draw_labels({e: p for e, p in right_labels.items() if e in flagged_nodes}, "left",
                font_color="#a00000", font_weight="bold")

    figure.colorbar(nodes, ax=axis, shrink=0.6, label="bridge position in this view")
    axis.set_title(
        f"{small.number_of_nodes()} programs, {small.number_of_edges()} pairs, "
        f"{len(flagged_edges)} flagged (red arrows, red names)"
    )
    axis.margins(0.10)
    axis.axis("off")
    figure.tight_layout()
    figure.savefig(out_path, dpi=150)
    plt.close(figure)
