"""Score program pairs by how rare they are and how central their programs sit."""
from pathlib import Path

# Programs that only run while the machine boots. Their pairs say nothing about
# how the machine is used, and they drown everything else in volume.
BOOT_PROGRAMS = {
    "dracut",
    "dracut-install",
    "kmod",
    "ldconfig",
    "ldconfig.real",
    "snap",
    "snapd",
    "systemd-tmpfiles",
    "systemd-udevd",
    "update-grub",
}


def program_name(exe):
    """Return the last part of a path, so /usr/bin/bash becomes bash."""
    return Path(exe).name


def drop_noise(edges):
    """Drop self-loops, boot-time programs and unreadable names.

    Returns the kept pairs and a count of what each filter removed, so the
    numbers stay auditable.
    """
    kept = []
    loops = 0
    boot = 0
    missing = 0
    for parent, child in edges:
        if not parent or not child:
            missing += 1
        elif parent == child:
            loops += 1
        elif program_name(parent) in BOOT_PROGRAMS or program_name(child) in BOOT_PROGRAMS:
            boot += 1
        else:
            kept.append((parent, child))
    return kept, {"self_loops": loops, "boot": boot, "missing_exe": missing}


def seen_programs(edges):
    """Return the set of programs that appear in the baseline."""
    programs = set()
    for parent, child in edges:
        programs.add(parent)
        programs.add(child)
    return programs


def novelty(pair, baseline_programs):
    """Count how many of a pair's two programs the baseline never saw."""
    parent, child = pair
    return int(parent not in baseline_programs) + int(child not in baseline_programs)


def rarity(baseline_count):
    """Weight a pair by how seldom the baseline saw it; never seen scores 1.0."""
    return 1.0 / (1.0 + baseline_count)


def bridge_score(betweenness, pair):
    """Average the bridge position of the two programs in a pair."""
    parent, child = pair
    return (betweenness.get(parent, 0.0) + betweenness.get(child, 0.0)) / 2


def score_pairs(edges, baseline_counts, betweenness, baseline_programs=None, novelty_weight=0.0):
    """Rank pairs as (pair, times seen, rarity, bridge, score), strongest first.

    Rarity decides the order. Bridge position only breaks ties, so a pair that
    sits on a well-travelled route outranks an equally rare pair in a dead end.

    With a novelty_weight above zero, a pair that introduces a program the
    baseline never saw gets lifted by that weight for each new program.
    """
    counts = {}
    for pair in edges:
        counts[pair] = counts.get(pair, 0) + 1

    rows = []
    for pair, count in counts.items():
        pair_rarity = rarity(baseline_counts.get(pair, 0))
        bridge = bridge_score(betweenness, pair)
        if novelty_weight and baseline_programs:
            lift = 1.0 + novelty_weight * novelty(pair, baseline_programs)
        else:
            lift = 1.0
        rows.append((pair, count, pair_rarity, bridge, pair_rarity * (1.0 + bridge) * lift))

    rows.sort(key=lambda row: row[4], reverse=True)
    return rows
