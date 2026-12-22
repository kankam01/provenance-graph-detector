# provenance-graph-detector

Detects rare, suspicious process behaviour on Linux by rebuilding the provenance graph from `auditd` logs.

Provenance is the record of how something came to be. For a running process, that record is the chain of programs that spawned it. This project reconstructs that chain as a directed graph, then ranks parent to child relationships by two things at once: how rare the pair is, and how much of the graph passes through the parent.

## Quickstart

```
git clone https://github.com/kankam01/provenance-graph-detector
cd provenance-graph-detector
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 make_report.py
```

With no argument that runs on `examples/sample_capture.txt`, a synthetic capture committed with the repo, and writes `reports/summary.txt`, `reports/ranked_pairs.csv` and `reports/graph.png`. The planted-pair test runs with `python3 tests/injection_test.py`. For a real capture, see [Running it](#running-it).

## Why rarity alone is not enough

Flagging every process pair that never appeared in a baseline sounds sensible and fails immediately. A real capture is full of housekeeping that happens once, boot scripts, package hooks, desktop helpers, and all of it looks novel. On a 25,635 event capture, 21.8% of the distinct pairs in the held out window had never been seen, and the top of a rarity only ranking was entirely background noise.

A structural term fixes most of it. A parent that carries a large share of the graph is a shell, a scheduler or a package manager, so a rare pair hanging off it is usually routine. A rare pair hanging off a leaf is worth looking at.

```
score = rarity x (1 + bridging centrality)
```

## Results

Five process pairs were planted to look malicious and ranked against 293 legitimate pairs:

- on rarity alone they landed at positions 65 to 69
- with the structural term they landed at positions 1 to 5, a precision at 10 of 0.50

So the detector separates attack shaped behaviour from housekeeping on the same capture. It does not catch an attacker working entirely through binaries already common in the baseline. That is the next piece of work, and the current scoring does not claim to solve it.

## How it works

1. Collect: `config/provenance.rules` is an `auditd` ruleset recording process starts (`execve`), file opens inside a watched directory, and reads of `/etc/passwd` and `/etc/shadow`.
2. Parse: `src/parse_audit.py` groups the raw records that belong to a single audit event, then extracts pid, ppid and the program path.
3. Build: `src/graph.py` turns parent to child pairs into a networkx graph and computes bridging centrality for each program.
4. Score: `src/detect.py` ranks pairs by rarity multiplied by one plus bridging centrality.
5. Report: `make_report.py` writes a summary, a ranked CSV and a graph image in one run.

## Running it

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Capture a window of activity, then build the report:

```
sudo ausearch -k proc_exec -i > data/capture.txt
python3 make_report.py data/capture.txt
```

Everything lands in `reports/`: `summary.txt`, `ranked_pairs.csv` and `graph.png`. `data/` is git ignored because raw audit logs are large and contain host detail.

## Layout

```
config/provenance.rules   auditd ruleset
src/parse_audit.py        event grouping and field extraction
src/graph.py              graph construction and bridging centrality
src/detect.py             rarity scoring
src/report.py             summary and CSV output
src/visual.py             the graph picture
make_report.py            one command end to end
tests/injection_test.py   the planted-pair test
examples/sample_capture.txt  synthetic capture used by the quickstart
```

## Limitations

- Baseline length drives everything. A short capture produces a small, sparse graph: bridging centrality concentrates in the two or three programs that sit between everything, and the pairs that get flagged do not run through them, so the structural term only breaks ties. The scoring needs hours of ordinary activity before that term separates anything.
- An attacker using binaries already present in the baseline will not be flagged by rarity.
- File level edges are collected by the ruleset but the detector currently ranks process pairs only.

## Built with

Python, Linux `auditd` and `ausearch`, networkx, matplotlib.

## License

MIT
