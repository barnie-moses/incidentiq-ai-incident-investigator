"""Loghub format adapters. Regexes are candidates: validate with local CSVs.

A nonmatching record is retained as a raw-only ParseResult, never discarded.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Iterator

DATASETS = (
    'Android', 'Apache', 'BGL', 'Hadoop', 'HDFS', 'HealthApp', 'HPC',
    'Linux', 'Mac', 'OpenSSH', 'OpenStack', 'Proxifier', 'Spark',
    'Thunderbird', 'Windows', 'Zookeeper',
)

@dataclass
class ParseResult:
    dataset: str
    source_file: str
    line_number: int
    raw_log: str
    parsed: bool
    fields: dict[str, str]
    error: str | None = None

# Format-specific patterns; keep field names aligned to reference CSV columns.
PATTERNS = {
    'Android': r'^(?P<Date>\d{2}-\d{2})\s+(?P<Time>\d{2}:\d{2}:\d{2}\.\d+)\s+(?P<Pid>\d+)\s+(?P<Tid>\d+)\s+(?P<Level>[VDIWEFAS])\s+(?P<Component>[^:]+):\s*(?P<Content>.*)$',
    'Apache': r'^\[(?P<Time>[^\]]+)\]\s+\[(?P<Level>[^\]]+)\]\s*(?P<Content>.*)$',
    'BGL': r'^(?P<Label>\S+)\s+(?P<Timestamp>\d+)\s+(?P<Date>\S+)\s+(?P<Node>\S+)\s+(?P<Time>\S+)\s+(?P<NodeRepeat>\S+)\s+(?P<Type>\S+)\s+(?P<Component>\S+)\s+(?P<Level>\S+)\s+(?P<Content>.*)$',
    'Hadoop': r'^(?P<Date>\d{4}-\d{2}-\d{2})\s+(?P<Time>\d{2}:\d{2}:\d{2},\d+)\s+(?P<Level>\S+)\s+\[(?P<Process>[^\]]+)\]\s+(?P<Component>[^:]+):\s*(?P<Content>.*)$',
    'HDFS': r'^(?P<Date>\d{6})\s+(?P<Time>\d{6})\s+(?P<Pid>\d+)\s+(?P<Level>\S+)\s+(?P<Component>[^:]+):\s*(?P<Content>.*)$',
    "HealthApp": (
        r"^(?P<Time>[^|]+)\|"
        r"(?P<Component>[^|]+)\|"
        r"(?P<Pid>[^|]+)\|"
        r"(?P<Content>.*)$"
    ),    
    'HPC': r'^(?P<LogId>\S+)\s+(?P<Node>\S+)\s+(?P<Component>\S+)\s+(?P<State>\S+)\s+(?P<Time>\S+)\s+(?P<Flag>\S+)\s+(?P<Content>.*)$',
    
    "Linux": (
        r"^(?P<Month>\w{3})\s+"
        r"(?P<Date>\d{1,2})\s+"
        r"(?P<Time>\d{2}:\d{2}:\d{2})\s+"
        r"(?P<Level>\S+)\s+"
        r"(?P<Component>.+?)"
        r"(?:\[(?P<PID>\d+)\])?:\s*"
        r"(?P<Content>.*)$"
    ),
    
    "Mac": (
    r"^(?P<Month>\w{3})\s+"
    r"(?P<Date>\d{1,2})\s+"
    r"(?P<Time>\d{2}:\d{2}:\d{2})\s+"
    r"(?P<User>\S+)\s+"
    r"(?P<Component>.+?)"
    r"\[(?P<PID>\d+)\]"
    r"(?:\s+\((?P<Service>[^)]*)\))?:\s*"
    r"(?P<Content>.*)$"
    ),
    "OpenSSH": (
        r"^(?P<Date>\w{3})\s+"
        r"(?P<Day>\d{1,2})\s+"
        r"(?P<Time>\d{2}:\d{2}:\d{2})\s+"
        r"(?P<Component>\S+)\s+"
        r"\S+\[(?P<Pid>\d+)\]:\s*"
        r"(?P<Content>.*)$"
    ),
    'OpenStack': r'^(?P<Logrecord>\S+)\s+(?P<Date>\d{4}-\d{2}-\d{2})\s+(?P<Time>\d{2}:\d{2}:\d{2}\.\d+)\s+(?P<Pid>\d+)\s+(?P<Level>\S+)\s+(?P<Component>\S+)\s+\[(?P<ADDR>[^\]]*)\]\s+(?P<Content>.*)$',
    "Proxifier": (
        r"^\[(?P<Time>[^\]]+)\]\s+"
        r"(?P<Program>.*?)\s+-\s+"
        r"(?P<Content>.*)$"
    ),
    'Spark': r'^(?P<Date>\d{2}/\d{2}/\d{2})\s+(?P<Time>\d{2}:\d{2}:\d{2})\s+(?P<Level>\S+)\s+(?P<Component>[^:]+):\s*(?P<Content>.*)$',
    
    "Thunderbird": (
        r"^(?P<Label>\S+)\s+"
        r"(?P<Timestamp>\d+)\s+"
        r"(?P<Date>\S+)\s+"
        r"(?P<User>\S+)\s+"
        r"(?P<Month>\w{3})\s+"
        r"(?P<Day>\d{1,2})\s+"
        r"(?P<Time>\d{2}:\d{2}:\d{2})\s+"
        r"(?P<Location>\S+)\s+"
        r"(?P<Component>.+?)"
        r"(?:\[(?P<PID>\d+)\])?:\s*"
        r"(?P<Content>.*)$"
    ),

    "Windows": (
        r"^(?P<Date>\d{4}-\d{2}-\d{2})\s+"
        r"(?P<Time>\d{2}:\d{2}:\d{2}),\s*"
        r"(?P<Level>\S+)\s+"
        r"(?P<Component>\S+)\s+"
        r"(?P<Content>.*)$"
    ),

    
    "Zookeeper": (
    r"^(?P<Date>\d{4}-\d{2}-\d{2})\s+"
    r"(?P<Time>\d{2}:\d{2}:\d{2},\d+)\s+-\s+"
    r"(?P<Level>\S+)\s+"
    r"\[(?P<Node>.*?):"
    r"(?P<Component>.*?)@"
    r"(?P<Id>\d+)\]\s+-\s+"
    r"(?P<Content>.*)$"
    )
}
COMPILED = {name: re.compile(pattern) for name, pattern in PATTERNS.items()}


def parse_line(dataset: str, raw_log: str, line_number: int, source_file: str) -> ParseResult:
    if dataset not in COMPILED:
        raise ValueError(f'Unknown dataset {dataset!r}; available: {", ".join(DATASETS)}')
    match = COMPILED[dataset].match(raw_log)
    if match is None:
        return ParseResult(dataset, source_file, line_number, raw_log, False, {}, 'No format match')
    fields = {k: (v.strip() if k != 'Content' else v) for k, v in match.groupdict().items() if v is not None}
    # Normalize a common representation, but retain source fields verbatim for CSV validation.
    return ParseResult(dataset, source_file, line_number, raw_log, True, fields)


def iter_dataset(dataset: str, path: Path) -> Iterator[ParseResult]:
    with path.open('r', encoding='utf-8', errors='replace') as stream:
        for n, line in enumerate(stream, 1):
            yield parse_line(dataset, line.rstrip('\r\n'), n, str(path))
