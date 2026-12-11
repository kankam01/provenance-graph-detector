"""Parse process-start records from ausearch output."""
import re
from collections import Counter

FIELD_PATTERN = re.compile(r"(\w+)=(\S+)")


def parse_fields(line):
    """Turn key=value text into a dictionary."""
    return dict(FIELD_PATTERN.findall(line))


AUDIT_ID_PATTERN = re.compile(r"msg=audit\(([^)]+)\)")


def group_events(lines):
    """Group audit lines that belong to the same event."""
    events = {}
    for line in lines:
        match = AUDIT_ID_PATTERN.search(line)
        if match:
            events.setdefault(match.group(1), []).append(line)
    return list(events.values())


def summarize_event(event):
    """Return pid, ppid and exe from the SYSCALL line of one event."""
    for line in event:
        if line.startswith("type=SYSCALL"):
            fields = parse_fields(line)
            return {
                "pid": fields.get("pid"),
                "ppid": fields.get("ppid"),
                "exe": fields.get("exe"),
            }
    return None


def build_edges(summaries):
    """Return (parent pid, child pid) pairs from event summaries."""
    edges = []
    for item in summaries:
        if item and item["ppid"] and item["pid"]:
            edges.append((item["ppid"], item["pid"]))
    return edges


def build_program_edges(summaries):
    """Return (parent exe, child exe) pairs; skip parents we never saw start."""
    exe_by_pid = {item["pid"]: item["exe"] for item in summaries if item}
    edges = []
    for item in summaries:
        if item and item["ppid"] in exe_by_pid:
            edges.append((exe_by_pid[item["ppid"]], item["exe"]))
    return edges


def count_pairs(edges):
    """Count how often each (parent, child) program pair occurs."""
    return Counter(edges)


def split_edges(edges, baseline_fraction=0.8):
    """Split edges in time order into a baseline part and a later part to test."""
    cut = int(len(edges) * baseline_fraction)
    return edges[:cut], edges[cut:]


def find_rare_pairs(edges, baseline_counts, minimum=1):
    """Return (pair, baseline_count, count) for pairs the baseline barely saw."""
    counts = count_pairs(edges)
    rare = [
        (pair, baseline_counts[pair], count)
        for pair, count in counts.items()
        if baseline_counts[pair] < minimum
    ]
    # Unseen in the baseline first, then the most frequent in the part being tested.
    rare.sort(key=lambda item: (item[1], -item[2], item[0]))
    return rare
