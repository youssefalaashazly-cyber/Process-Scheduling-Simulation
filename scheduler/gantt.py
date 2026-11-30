"""Console Text/ASCII Gantt chart and performance report formatters."""

from __future__ import annotations

from typing import List, Sequence

from .algorithms import OverheadImpactPoint
from .models import ExecutionSlice, SimulationResult


def format_gantt_chart(
    timeline: Sequence[ExecutionSlice],
    max_width: int = 100,
) -> str:
    """Render a clean multi-row ASCII Gantt chart with aligned timestamps.

    Automatically wraps long timelines into multiple chunks so the chart stays
    readable inside standard terminal widths.
    """
    if not timeline:
        return "(empty timeline)"

    # Build segments with proportional or minimum readable width
    cells: List[tuple[str, int, int]] = []
    for sl in timeline:
        if sl.kind == "cs":
            tag = "CS"
        elif sl.kind == "idle":
            tag = "IDLE"
        else:
            tag = sl.label
        # Width proportional to duration, clamped for readability
        min_w = len(tag) + 2
        width = max(min_w, min(14, sl.duration * 2 + 2))
        cells.append((tag, width, sl.start))

    # Wrap into lines that fit max_width
    chunks: List[List[tuple[str, int, int, int]]] = []
    current_chunk: List[tuple[str, int, int, int]] = []
    current_len = 1

    for idx, (tag, width, start) in enumerate(cells):
        end = timeline[idx].end
        needed = width + 1
        if current_chunk and current_len + needed > max_width:
            chunks.append(current_chunk)
            current_chunk = []
            current_len = 1
        current_chunk.append((tag, width, start, end))
        current_len += needed
    if current_chunk:
        chunks.append(current_chunk)

    lines: List[str] = []
    for chunk in chunks:
        top = "+" + "+".join("-" * w for _, w, _, _ in chunk) + "+"
        mid = "|" + "|".join(tag.center(w) for tag, w, _, _ in chunk) + "|"

        # Build aligned timestamp line below the bottom border
        time_chars = [" "] * (len(top) + 12)
        pos = 0
        for _, w, start, _ in chunk:
            s_str = str(start)
            for j, ch in enumerate(s_str):
                if pos + j < len(time_chars):
                    time_chars[pos + j] = ch
            pos += w + 1
        end_str = str(chunk[-1][3])
        for j, ch in enumerate(end_str):
            if pos + j < len(time_chars):
                time_chars[pos + j] = ch

        lines.extend([top, mid, top, "".join(time_chars).rstrip()])
    return "\n".join(lines)


def format_process_metrics_table(result: SimulationResult) -> str:
    """Format per-process metrics and summary statistics as a neat ASCII table."""
    header = f"{'PID':<6} {'AT':>4} {'BT':>4} {'PR':>4} {'Start':>6} {'CT':>5} {'TAT':>5} {'WT':>5} {'RT':>5}"
    sep = "-" * len(header)
    rows = [header, sep]
    for m in result.process_metrics:
        rows.append(
            f"{m.pid:<6} {m.arrival_time:>4} {m.burst_time:>4} {m.priority:>4} "
            f"{m.first_start_time:>6} {m.completion_time:>5} {m.turnaround_time:>5} "
            f"{m.waiting_time:>5} {m.response_time:>5}"
        )
    rows.append(sep)
    rows.append(
        f"Average Waiting Time (Avg WT)     : {result.avg_waiting_time:.2f}"
    )
    rows.append(
        f"Average Turnaround Time (Avg TAT) : {result.avg_turnaround_time:.2f}"
    )
    rows.append(
        f"Average Response Time (Avg RT)    : {result.avg_response_time:.2f}"
    )
    rows.append(
        f"Context Switches                  : {result.context_switches} "
        f"(CS Time = {result.total_cs_time}, CS Overhead = {result.cs_overhead})"
    )
    rows.append(
        f"Total Time / Burst / Idle         : {result.total_time} / "
        f"{result.total_burst_time} / {result.total_idle_time}"
    )
    rows.append(
        f"CPU Utilization                   : {result.cpu_utilization:.2f}%"
    )
    rows.append(
        f"Throughput                        : {result.throughput:.4f} proc/unit"
    )
    return "\n".join(rows)


def format_simulation_report(
    result: SimulationResult,
    include_trace: bool = False,
) -> str:
    """Build a complete console report for a single simulation result."""
    title_extra = f", Quantum={result.quantum}" if result.quantum is not None else ""
    title = (
        f"=== {result.algorithm} Simulation Report "
        f"(CS Overhead={result.cs_overhead}{title_extra}) ==="
    )
    parts = [
        title,
        "",
        "Gantt Chart:",
        format_gantt_chart(result.timeline),
        "",
        "Performance Metrics:",
        format_process_metrics_table(result),
    ]
    if include_trace and result.queue_trace:
        parts.extend(["", "Ready Queue & Event Trace:", *result.queue_trace])
    return "\n".join(parts)


def format_comparison_table(results: Sequence[SimulationResult]) -> str:
    """Format side-by-side comparison across multiple scheduling algorithms."""
    if not results:
        return "(no results)"

    header = (
        f"{'Algorithm':<12} {'Avg WT':>8} {'Avg TAT':>9} {'Avg RT':>8} "
        f"{'CS':>5} {'CS Time':>8} {'Total T':>8} {'CPU Util':>9} {'Throughput':>11}"
    )
    sep = "-" * len(header)
    lines = [header, sep]
    for r in results:
        algo_label = f"{r.algorithm}(q={r.quantum})" if r.quantum is not None else r.algorithm
        lines.append(
            f"{algo_label:<12} {r.avg_waiting_time:>8.2f} {r.avg_turnaround_time:>9.2f} "
            f"{r.avg_response_time:>8.2f} {r.context_switches:>5} {r.total_cs_time:>8} "
            f"{r.total_time:>8} {r.cpu_utilization:>8.2f}% {r.throughput:>11.4f}"
        )
    lines.append(sep)

    best_wt = min(results, key=lambda x: x.avg_waiting_time)
    best_tat = min(results, key=lambda x: x.avg_turnaround_time)
    best_util = max(results, key=lambda x: x.cpu_utilization)
    lines.append(f"Best Avg Waiting Time    : {best_wt.algorithm} ({best_wt.avg_waiting_time:.2f})")
    lines.append(f"Best Avg Turnaround Time : {best_tat.algorithm} ({best_tat.avg_turnaround_time:.2f})")
    lines.append(f"Highest CPU Utilization  : {best_util.algorithm} ({best_util.cpu_utilization:.2f}%)")
    return "\n".join(lines)


def format_cs_analysis_table(points: Sequence[OverheadImpactPoint]) -> str:
    """Format the Context Switch Overhead impact analysis table."""
    if not points:
        return "(no analysis data)"

    header = (
        f"{'Algorithm':<12} {'CS Ovhd':>8} {'Switches':>9} {'CS Time':>8} "
        f"{'Total T':>8} {'Avg WT':>8} {'Avg TAT':>9} {'CPU Util':>9}"
    )
    sep = "-" * len(header)
    lines = [header, sep]
    last_algo = None
    for pt in points:
        if last_algo is not None and pt.algorithm != last_algo:
            lines.append("-" * len(header))
        lines.append(
            f"{pt.algorithm:<12} {pt.cs_overhead:>8} {pt.context_switches:>9} "
            f"{pt.total_cs_time:>8} {pt.total_time:>8} {pt.avg_waiting_time:>8.2f} "
            f"{pt.avg_turnaround_time:>9.2f} {pt.cpu_utilization:>8.2f}%"
        )
        last_algo = pt.algorithm
    lines.append(sep)
    return "\n".join(lines)
