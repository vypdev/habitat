"""Summarize bounded Docker CPU/memory samples without retaining raw lines."""
from __future__ import annotations

import re


_SIZE = re.compile(r"^(\d+(?:\.\d+)?)\s*(B|kB|KB|KiB|MB|MiB|GB|GiB)$")
_SCALE = {
    "B": 1,
    "kB": 1000,
    "KB": 1000,
    "KiB": 1024,
    "MB": 1000**2,
    "MiB": 1024**2,
    "GB": 1000**3,
    "GiB": 1024**3,
}


def parse_size_bytes(value: str) -> int | None:
    match = _SIZE.fullmatch(value.strip())
    if not match:
        return None
    return int(float(match.group(1)) * _SCALE[match.group(2)])


def parse_docker_stats_sample(line: str) -> tuple[float, int] | None:
    """Parse only numeric CPU percent and current memory bytes from one sample."""
    try:
        cpu_text, memory_text = line.strip().split("|", 1)
        cpu_percent = float(cpu_text.strip().removesuffix("%"))
        memory_current = memory_text.split("/", 1)[0].strip()
        memory_bytes = parse_size_bytes(memory_current)
    except (ValueError, TypeError):
        return None
    if memory_bytes is None or cpu_percent < 0:
        return None
    return cpu_percent, memory_bytes


def summarize_docker_stats(lines: list[str]) -> dict[str, int | float]:
    samples = [sample for line in lines if (sample := parse_docker_stats_sample(line)) is not None]
    return {
        "sample_count": len(samples),
        "peak_cpu_percent": round(max((item[0] for item in samples), default=0.0), 2),
        "peak_memory_bytes": max((item[1] for item in samples), default=0),
    }
