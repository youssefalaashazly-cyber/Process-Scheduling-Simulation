"""Built-in sample workloads and random process generator."""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from .models import Process

PRESETS: Dict[str, Tuple[str, List[Process]]] = {
    "standard": (
        "Standard Mix (5 processes, varied arrivals, bursts, and priorities)",
        [
            Process("P1", arrival_time=0, burst_time=6, priority=3),
            Process("P2", arrival_time=1, burst_time=8, priority=1),
            Process("P3", arrival_time=2, burst_time=7, priority=4),
            Process("P4", arrival_time=3, burst_time=3, priority=2),
            Process("P5", arrival_time=4, burst_time=4, priority=5),
        ],
    ),
    "convoy": (
        "Convoy Effect (1 long process followed by short ones - shows FCFS vs SJF/RR)",
        [
            Process("P1", arrival_time=0, burst_time=20, priority=3),
            Process("P2", arrival_time=1, burst_time=2, priority=2),
            Process("P3", arrival_time=2, burst_time=1, priority=1),
            Process("P4", arrival_time=3, burst_time=3, priority=2),
            Process("P5", arrival_time=4, burst_time=2, priority=4),
        ],
    ),
    "preemption": (
        "Preemption & Priority Showcase (staggered arrivals with urgent short jobs)",
        [
            Process("P1", arrival_time=0, burst_time=10, priority=4),
            Process("P2", arrival_time=2, burst_time=4, priority=2),
            Process("P3", arrival_time=3, burst_time=2, priority=1),
            Process("P4", arrival_time=5, burst_time=6, priority=3),
            Process("P5", arrival_time=12, burst_time=3, priority=1),
        ],
    ),
    "idle_gap": (
        "Idle Gap & Tie-Breaking (tests CPU idle intervals and simultaneous arrivals)",
        [
            Process("P1", arrival_time=2, burst_time=4, priority=2),
            Process("P2", arrival_time=2, burst_time=2, priority=1),
            Process("P3", arrival_time=10, burst_time=5, priority=3),
            Process("P4", arrival_time=11, burst_time=3, priority=1),
        ],
    ),
}


def generate_random_processes(
    count: int = 6,
    max_arrival: int = 10,
    min_burst: int = 1,
    max_burst: int = 12,
    max_priority: int = 5,
    seed: Optional[int] = None,
) -> List[Process]:
    """Generate a random workload of `count` processes."""
    if count <= 0:
        raise ValueError("count must be > 0")
    rng = random.Random(seed)
    processes: List[Process] = []
    for i in range(1, count + 1):
        arrival = 0 if i == 1 else rng.randint(0, max_arrival)
        burst = rng.randint(min_burst, max_burst)
        prio = rng.randint(1, max_priority)
        processes.append(Process(f"P{i}", arrival_time=arrival, burst_time=burst, priority=prio))
    return processes
