# provenance-graph-detector

A Python project building toward provenance-based detection of suspicious behaviour on Linux using auditd logs.

The project turns audit records into process relationships, laying the foundation for a graph that can help investigate how activity unfolds. Development currently focuses on event parsing and parent-child process edges, with graph analysis and detection planned next.

## What it does

- Defines audit events to monitor. config/provenance.rules is an auditd ruleset covering:
  - program starts (execve, 64-bit and 32-bit) by logged-in users, keyed proc_exec
  - successful file opens in a monitored folder, keyed file_lab
  - reads of /etc/passwd and /etc/shadow, keyed sensitive_read
- Parses audit output. src/parse_audit.py turns ausearch output into structured data:
  - parse_fields(line) reads key=value text into a dictionary
  - group_events(lines) groups lines that belong to the same audit event
  - summarize_event(event) extracts pid, ppid and exe from an event's SYSCALL record
- Builds process relationships. build_edges(summaries) produces (parent pid, child pid) pairs, the edges of the provenance graph.

## Roadmap

- Store the edges as a graph
- Measure how rare each parent-child relationship is
- Flag rare, suspicious process and file behaviour

## Tech

Python, Linux auditd and ausearch.

## License

MIT
