"""Build a program provenance graph and show which programs carry the traffic."""
from pathlib import Path

import networkx as nx

from src.parse_audit import build_program_edges, group_events, summarize_event


def load_program_edges(path):
    """Read the ausearch sample and return (parent exe, child exe) pairs."""
    lines = Path(path).read_text().splitlines()
    summaries = [summarize_event(event) for event in group_events(lines)]
    return build_program_edges(summaries)


def build_graph(edges):
    """Turn program pairs into a directed graph that counts repeated pairs."""
    graph = nx.DiGraph()
    for parent, child in edges:
        if graph.has_edge(parent, child):
            graph[parent][child]["weight"] += 1
        else:
            graph.add_edge(parent, child, weight=1)
    return graph


def top_items(scores, limit=10):
    """Return the (name, score) pairs with the highest score."""
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]


def main():
    graph = build_graph(load_program_edges("data/proc_exec_sample.txt"))
    print(f"nodes: {graph.number_of_nodes()}  edges: {graph.number_of_edges()}")

    print("\nbusiest pairs (how many times the parent started the child):")
    weights = {(parent, child): data["weight"] for parent, child, data in graph.edges(data=True)}
    for (parent, child), weight in top_items(weights, 5):
        print(f"  {weight:5d}  {parent} -> {child}")

    print("\nbusiest launchers (how many different programs each one started):")
    for exe, degree in top_items(dict(graph.out_degree), 10):
        print(f"  {degree:5d}  {exe}")

    print("\nbridges (betweenness centrality: how much of the graph runs through it):")
    for exe, score in top_items(nx.betweenness_centrality(graph), 10):
        print(f"  {score:.4f}  {exe}")


if __name__ == "__main__":
    main()
