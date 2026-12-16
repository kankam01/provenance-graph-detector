"""Build the program graph that the graph and detector scripts share."""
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
