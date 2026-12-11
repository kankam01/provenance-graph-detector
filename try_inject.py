"""Plant known-bad program pairs and report where the detector ranks them."""
import networkx as nx

from src.detect import drop_noise, score_pairs, seen_programs
from src.graph import build_graph, load_program_edges
from src.parse_audit import count_pairs, split_edges

# Pairs a compromise tends to leave behind. They are appended to the test part,
# so they look like something that happened after the baseline was learned.
PLANTED = [
    ("/usr/sbin/apache2", "/bin/sh"),
    ("/bin/sh", "/usr/bin/curl"),
    ("/usr/bin/evince", "/usr/bin/wget"),
    ("/usr/bin/python3", "/usr/bin/nc"),
    ("/usr/bin/crontab", "/usr/bin/base64"),
]


def rank_of(rows, pair):
    """Return the 1-based position of a pair in the ranking, or None."""
    for position, row in enumerate(rows, start=1):
        if row[0] == pair:
            return position
    return None


def show_top(rows, limit=10):
    """Print the head of a ranking so the reader can see what won."""
    for position, (pair, count, pair_rarity, bridge, score) in enumerate(rows[:limit], start=1):
        parent, child = pair
        print(f"  {position:>2}. {score:.4f}  r={pair_rarity:.3f} b={bridge:.4f} n={count:<4d} "
              f"{parent} -> {child}")


def report(rows, label):
    """Print planted ranks, hits at 10 and 20, and the head of one ranking."""
    print(f"\n=== {label} ===")
    print(f"ranked pairs: {len(rows)}")
    for pair in PLANTED:
        parent, child = pair
        position = rank_of(rows, pair)
        if position is None:
            print(f"  not ranked            {parent} -> {child}")
            continue
        score = rows[position - 1][4]
        tied = sum(1 for row in rows if round(row[4], 4) == round(score, 4))
        print(f"  rank {position:>5} of {len(rows)}  score {score:.4f}  "
              f"tied with {tied - 1:<4d} {parent} -> {child}")

    for cut in (10, 20):
        hits = sum(1 for row in rows[:cut] if row[0] in PLANTED)
        print(f"  planted pairs in top {cut}: {hits} of {len(PLANTED)}   precision {hits / cut:.2f}")

    print("  head of the ranking:")
    show_top(rows)


def main():
    edges = load_program_edges("data/proc_exec_sample.txt")
    cleaned, dropped = drop_noise(edges)
    baseline_edges, check_edges = split_edges(cleaned)

    baseline_counts = count_pairs(baseline_edges)
    betweenness = nx.betweenness_centrality(build_graph(baseline_edges))
    baseline_programs = seen_programs(baseline_edges)

    print(f"pairs read: {len(edges)}  kept: {len(cleaned)}  "
          f"baseline: {len(baseline_edges)}  test: {len(check_edges)}")
    print(f"dropped: {dropped['self_loops']} self-loops, {dropped['boot']} boot-time, "
          f"{dropped['missing_exe']} with no exe")
    print(f"planted pairs already in the baseline: "
          f"{sum(1 for pair in PLANTED if pair in baseline_counts)} of {len(PLANTED)}")

    injected = check_edges + PLANTED
    report(score_pairs(injected, baseline_counts, betweenness),
           "today's score: rarity x (1 + bridge)")
    report(score_pairs(injected, baseline_counts, betweenness, baseline_programs, 0.5),
           "with program novelty: rarity x (1 + bridge) x (1 + 0.5 per new program)")


if __name__ == "__main__":
    main()
