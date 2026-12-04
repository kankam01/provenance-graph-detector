"""Parse process-start records from ausearch output."""
import re

FIELD_PATTERN = re.compile(r"(\w+)=(\S+)")


def parse_fields(line):
    """Turn key=value text into a dictionary."""
    return dict(FIELD_PATTERN.findall(line)) 