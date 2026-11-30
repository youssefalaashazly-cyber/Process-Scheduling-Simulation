"""CPU Process Scheduling Simulation package."""

from .models import (
    ExecutionSlice,
    Process,
    ProcessMetrics,
    ReadyQueue,
    SimulationResult,
)
from .algorithms import (
    ALGORITHMS,
    analyze_context_switch_impact,
    compare_algorithms,
    run_simulation,
)
from .gantt import (
    format_comparison_table,
    format_cs_analysis_table,
    format_gantt_chart,
    format_process_metrics_table,
    format_simulation_report,
)
from .presets import PRESETS, generate_random_processes

__all__ = [
    "ALGORITHMS",
    "ExecutionSlice",
    "PRESETS",
    "Process",
    "ProcessMetrics",
    "ReadyQueue",
    "SimulationResult",
    "analyze_context_switch_impact",
    "compare_algorithms",
    "format_comparison_table",
    "format_cs_analysis_table",
    "format_gantt_chart",
    "format_process_metrics_table",
    "format_simulation_report",
    "generate_random_processes",
    "run_simulation",
]
