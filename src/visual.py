"""Draw one readable picture of the ranking and the graph around it."""
import networkx as nx

from src.detect import novelty, program_name, seen_programs
from src.graph import build_graph

RANKED_PAIRS = 10
MAX_NODES = 22
MIN_BRIDGES = 4


def pyplot():
    """Return pyplot set up to write files, or stop with a clear message."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        raise SystemExit(
            "matplotlib is missing. Install it with: .venv/bin/pip install matplotlib"
        )
    return plt


def halo():
    """Return a white outline that keeps small text readable over lines."""
    from matplotlib import patheffects
    return [patheffects.withStroke(linewidth=2.5, foreground="white")]


def flagged(results, limit=RANKED_PAIRS):
    """Return the highest scoring pairs, and how many new programs each brings.

    A program counts as new when the baseline never saw it run. Those are the
    pairs the novelty term lifts, so the picture marks them.
    """
    pairs = [row[0] for row in results["rows"][:limit]]
    baseline_programs = seen_programs(results["baseline_edges"])
    marks = {pair: novelty(pair, baseline_programs) for pair in pairs}
    return pairs, marks


def focus(graph, results, pairs, most_nodes=MAX_NODES):
    """Return the part of the graph worth drawing.

    Both ends of every flagged pair, plus as many of the programs most of the
    traffic runs through as fit. Drawing every node is what turned the middle
    into a hairball, so the number of names on the picture is capped.
    """
    keep = set()
    for pair in pairs:
        keep.update(pair)
    room = max(MIN_BRIDGES, most_nodes - len(keep))
    ranked = sorted(results["betweenness"].items(), key=lambda item: item[1], reverse=True)
    keep.update(exe for exe, _ in ranked[:room])
    return graph.subgraph(exe for exe in keep if exe in graph)


def spread_overlaps(position, minimum=0.34, rounds=200):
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


def separate_labels(axis, movers, fixed=(), rounds=160, reach=0.14, gap=5.0):
    """Push labels apart until no label covers another.

    matplotlib has no built-in de-collision, and long program names on a small
    graph run into each other. Only the texts in movers are moved, and never
    further than reach from where they started, so a name stays next to the
    node it belongs to. Anything in fixed is treated as an obstacle.
    """
    figure = axis.figure
    # The axes position is only final once the figure has been drawn, and the
    # extents below are measured in that position.
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    inverse = axis.transData.inverted()
    unit = inverse.transform((0, 1))[1] - inverse.transform((0, 0))[1]
    bottom, top = axis.get_ylim()
    limit = reach * (top - bottom)
    obstacles = list(fixed)
    origin = {text: text.get_position() for text in movers}

    for _ in range(rounds):
        boxes = {text: text.get_window_extent(renderer) for text in movers + obstacles}
        moved = False
        for text in movers:
            box = boxes[text]
            for other in obstacles + [item for item in movers if item is not text]:
                other_box = boxes[other]
                # A few pixels of padding, so names that only touch still
                # get pushed apart instead of reading as one word.
                if not box.padded(gap).overlaps(other_box):
                    continue
                above = box.y1 - other_box.y0
                below = other_box.y1 - box.y0
                shift = (min(above, below) / 2 + 1.0) * unit
                direction = 1 if above <= below else -1
                x, y = text.get_position()
                if abs(y + shift * direction - origin[text][1]) > limit:
                    continue
                text.set_position((x, y + shift * direction))
                moved = True
                break
        if not moved:
            break


def label_spot(position, parent, child, along=0.55, offset=0.055):
    """Return a point beside the arrowhead of an edge, for its rank number.

    A number in the middle of an edge sits where two arrows cross and stops
    saying which arrow it belongs to. Near the head it reads as that arrow's
    number, and it is pushed sideways so it covers neither the line nor the
    names either side.
    """
    start, end = position[parent], position[child]
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = (dx * dx + dy * dy) ** 0.5
    if length == 0:
        return start
    spot = (start[0] + dx * along, start[1] + dy * along)
    across = (-dy / length, dx / length)
    # The target program's name sits on the side facing away from the middle,
    # so the number takes the other side and the two never fight for space.
    name_side = -1 if position[child][0] < 0 else 1
    if across[0] * name_side > 0:
        across = (-across[0], -across[1])
    return spot[0] + across[0] * offset, spot[1] + across[1] * offset


def draw_ranking(axis, results, pairs, marks):
    """Draw the top pairs as bars, so the order is readable at a glance."""
    rows = results["rows"][:len(pairs)]
    scores = [row[4] for row in rows]
    labels = [
        f"{place}. {program_name(parent)} -> {program_name(child)}"
        for place, (parent, child) in enumerate(pairs, start=1)
    ]
    colours = ["#d62728" if marks[pair] else "#9a9a9a" for pair in pairs]
    places = list(range(len(rows)))

    axis.barh(places, scores, color=colours, height=0.62)
    axis.set_yticks(places)
    axis.set_yticklabels(labels, fontsize=10)
    axis.invert_yaxis()
    axis.set_xlabel("score = rarity x (1 + bridge) x novelty lift")
    axis.set_title("Top flagged pairs", loc="left", fontsize=13)
    axis.grid(axis="x", color="#e3e3e3", linewidth=0.6)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)

    widest = max(scores) if scores else 1.0
    axis.set_xlim(0, widest * 1.55)
    for place, row in enumerate(rows):
        pair, count, pair_rarity, bridge, score = row
        note = f"{score:.2f}   r={pair_rarity:.2f}  b={bridge:.3f}  n={count}"
        if marks[pair]:
            note += f"  new={marks[pair]}"
        axis.text(score + widest * 0.02, place, note, va="center", fontsize=8.5, color="#333333")


def draw_focus(axis, results, graph, pairs, marks):
    """Draw the focused graph: bridges in colour, flagged pairs in red."""
    small = focus(graph, results, pairs)
    betweenness = results["betweenness"]
    position = spread_overlaps(nx.kamada_kawai_layout(small))
    flagged_set = set(pairs)
    flagged_nodes = {exe for pair in pairs for exe in pair}

    normal_edges = [(a, b) for a, b in small.edges() if (a, b) not in flagged_set]
    nx.draw_networkx_edges(
        small, position, edgelist=normal_edges, edge_color="#c9c9c9", width=0.8,
        alpha=0.7, arrows=True, arrowsize=7, ax=axis,
    )
    for parent, child in pairs:
        nx.draw_networkx_edges(
            small, position, edgelist=[(parent, child)], edge_color="#d62728",
            width=2.4, arrows=True, arrowsize=17,
            connectionstyle="arc3,rad=0.12", ax=axis,
        )

    sizes = [120 + 40 * small.degree(exe) for exe in small.nodes()]
    colours = [betweenness.get(exe, 0.0) for exe in small.nodes()]
    nodes = nx.draw_networkx_nodes(
        small, position, node_size=sizes, node_color=colours, cmap="viridis",
        linewidths=0.5, edgecolors="white", ax=axis,
    )

    # Rank numbers go on first, so the labels can be placed clear of them.
    numbers = []
    for place, (parent, child) in enumerate(pairs, start=1):
        numbers.append(axis.text(
            *label_spot(position, parent, child), str(place),
            fontsize=9, fontweight="bold", color="#a00000", ha="center", va="center",
            path_effects=halo(), zorder=6,
        ))

    # Names sit just outside their node, pushed away from the middle of the
    # picture, so a name covers neither its own dot nor a neighbour's.
    centre = (sum(x for x, _ in position.values()) / len(position),
              sum(y for _, y in position.values()) / len(position))
    labels = []
    for exe, (x, y) in position.items():
        dx, dy = x - centre[0], y - centre[1]
        reach = (dx * dx + dy * dy) ** 0.5 or 1.0
        across, up = dx / reach, dy / reach
        labels.append(axis.text(
            x + across * 0.075, y + up * 0.075, program_name(exe), fontsize=9.5,
            ha="left" if across > 0.25 else "right" if across < -0.25 else "center",
            va="bottom" if up > 0.35 else "top" if up < -0.35 else "center",
            color="#a00000" if exe in flagged_nodes else "#222222",
            fontweight="bold" if exe in flagged_nodes else "normal",
            path_effects=halo(), zorder=5,
        ))

    axis.set_title(
        f"graph view: {small.number_of_nodes()} programs, {small.number_of_edges()} pairs. "
        f"Red arrows are the flagged pairs, numbered by rank.",
        loc="left", fontsize=13,
    )
    axis.margins(0.14)
    axis.axis("off")

    # Nothing is added after this point, so the extents measured here are the
    # ones the saved picture gets.
    separate_labels(axis, labels, fixed=numbers)
    separate_labels(axis, numbers, fixed=labels, gap=8.0)
    return nodes


def draw_graph(results, out_path):
    """Write one picture: the ranking on the left, the graph around it on the right."""
    plt = pyplot()

    if not results["rows"]:
        figure = plt.figure(figsize=(12, 4))
        figure.text(0.5, 0.5, "No pairs left to score in the test part of this log.",
                    ha="center", va="center", fontsize=13)
        figure.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return

    pairs, marks = flagged(results)
    graph = build_graph(results["cleaned"])

    figure = plt.figure(figsize=(17, 9.5))
    grid = figure.add_gridspec(1, 3, width_ratios=[0.95, 1.45, 0.025], wspace=0.08)
    ranking_axis = figure.add_subplot(grid[0, 0])
    graph_axis = figure.add_subplot(grid[0, 1])
    bar_axis = figure.add_subplot(grid[0, 2])

    draw_ranking(ranking_axis, results, pairs, marks)
    nodes = draw_focus(graph_axis, results, graph, pairs, marks)

    # The colour bar gets its own column. Attaching it to the graph axes would
    # shrink them after the labels had been placed.
    bar = figure.colorbar(nodes, cax=bar_axis)
    bar.set_label("bridge score (share of shortest paths through the program)", fontsize=9)

    figure.suptitle(
        f"Rare behaviour in the provenance graph: {len(results['rows'])} pairs scored, "
        f"the {len(pairs)} strongest flagged",
        fontsize=15,
    )
    figure.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
