"""CPU Scheduling Simulation Engine and Comparative Analysis."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .models import (
    ExecutionSlice,
    Process,
    ProcessMetrics,
    ProcessState,
    QueuePolicy,
    ReadyQueue,
    SimulationResult,
)


@dataclass(frozen=True)
class AlgorithmSpec:
    """Metadata describing a supported scheduling algorithm."""

    key: str
    name: str
    preemptive: bool
    uses_quantum: bool
    policy: QueuePolicy
    description: str


ALGORITHMS: Dict[str, AlgorithmSpec] = {
    "FCFS": AlgorithmSpec(
        key="FCFS",
        name="First-Come, First-Served (FCFS)",
        preemptive=False,
        uses_quantum=False,
        policy="fifo",
        description="Non-preemptive FIFO queue ordered by process arrival time.",
    ),
    "SJF": AlgorithmSpec(
        key="SJF",
        name="Shortest Job First (SJF)",
        preemptive=False,
        uses_quantum=False,
        policy="sjf",
        description="Non-preemptive selection of the ready process with smallest CPU burst.",
    ),
    "SRTF": AlgorithmSpec(
        key="SRTF",
        name="Shortest Remaining Time First (SRTF)",
        preemptive=True,
        uses_quantum=False,
        policy="srtf",
        description="Preemptive SJF: switches immediately if a new arrival has less remaining time.",
    ),
    "Priority": AlgorithmSpec(
        key="Priority",
        name="Priority Scheduling (Non-Preemptive)",
        preemptive=False,
        uses_quantum=False,
        policy="priority",
        description="Non-preemptive selection by priority (lower value = higher priority by default).",
    ),
    "Priority-P": AlgorithmSpec(
        key="Priority-P",
        name="Priority Scheduling (Preemptive)",
        preemptive=True,
        uses_quantum=False,
        policy="priority",
        description="Preemptive priority scheduling: higher-priority arrivals preempt running process.",
    ),
    "RR": AlgorithmSpec(
        key="RR",
        name="Round-Robin (RR)",
        preemptive=True,
        uses_quantum=True,
        policy="rr",
        description="Time-sliced preemptive FIFO queue using a fixed time quantum.",
    ),
}

ALGORITHM_ALIASES: Dict[str, str] = {
    "fcfs": "FCFS",
    "sjf": "SJF",
    "srtf": "SRTF",
    "sjf-p": "SRTF",
    "priority": "Priority",
    "prio": "Priority",
    "priority-np": "Priority",
    "priority-p": "Priority-P",
    "prio-p": "Priority-P",
    "rr": "RR",
    "round-robin": "RR",
    "round robin": "RR",
}


def normalize_algorithm_key(algorithm: str) -> str:
    """Resolve an algorithm name or alias into a canonical key in ALGORITHMS."""
    cleaned = algorithm.strip()
    if cleaned in ALGORITHMS:
        return cleaned
    alias = ALGORITHM_ALIASES.get(cleaned.lower())
    if alias:
        return alias
    valid = ", ".join(ALGORITHMS.keys())
    raise ValueError(f"Unknown algorithm '{algorithm}'. Choose one of: {valid}")


def _append_slice(
    timeline: List[ExecutionSlice],
    label: str,
    start: int,
    end: int,
    kind: str,
    detail: str = "",
) -> None:
    if end <= start:
        return
    if (
        timeline
        and kind in ("process", "idle")
        and timeline[-1].kind == kind
        and timeline[-1].label == label
        and timeline[-1].end == start
    ):
        prev = timeline[-1]
        timeline[-1] = ExecutionSlice(
            label=label,
            start=prev.start,
            end=end,
            kind=kind,  # type: ignore[arg-type]
            detail=prev.detail or detail,
        )
    else:
        timeline.append(
            ExecutionSlice(
                label=label,
                start=start,
                end=end,
                kind=kind,  # type: ignore[arg-type]
                detail=detail,
            )
        )


def _validate_inputs(
    processes: Sequence[Process],
    quantum: Optional[int],
    cs_overhead: int,
    spec: AlgorithmSpec,
) -> None:
    if not processes:
        raise ValueError("At least one process is required to run a simulation.")
    seen_pids = set()
    for p in processes:
        if p.pid in seen_pids:
            raise ValueError(f"Duplicate process ID '{p.pid}'. PIDs must be unique.")
        seen_pids.add(p.pid)
    if cs_overhead < 0:
        raise ValueError(f"cs_overhead must be >= 0 (got {cs_overhead}).")
    if spec.uses_quantum:
        if quantum is None or quantum <= 0:
            raise ValueError(f"Round-Robin requires a positive integer quantum (got {quantum}).")


def run_simulation(
    processes: Sequence[Process],
    algorithm: str,
    quantum: Optional[int] = 2,
    cs_overhead: int = 0,
    lower_priority_is_higher: bool = True,
) -> SimulationResult:
    """Run a discrete-event CPU scheduling simulation.

    Args:
        processes: Non-empty sequence of Process definitions.
        algorithm: One of FCFS, SJF, SRTF, Priority, Priority-P, RR (or alias).
        quantum: Time slice for Round-Robin (ignored by other algorithms).
        cs_overhead: Context switch delay in time units (>= 0). Inserted as a
            [CS] slice whenever the CPU switches from one process to a different one.
        lower_priority_is_higher: If True, smaller priority numbers represent higher priority.

    Returns:
        SimulationResult containing timeline, queue trace, per-process & aggregate metrics.
    """
    algo_key = normalize_algorithm_key(algorithm)
    spec = ALGORITHMS[algo_key]
    effective_quantum = quantum if spec.uses_quantum else None
    _validate_inputs(processes, effective_quantum, cs_overhead, spec)

    states: List[ProcessState] = [
        ProcessState(process=p, input_index=idx, remaining_time=p.burst_time)
        for idx, p in enumerate(processes)
    ]
    # Sort unarrived pool deterministically by (arrival_time, input_index)
    unarrived: List[ProcessState] = sorted(
        states, key=lambda s: (s.arrival_time, s.input_index)
    )
    next_arrival_idx = 0
    total_processes = len(unarrived)

    ready_queue = ReadyQueue(
        policy=spec.policy,
        lower_priority_is_higher=lower_priority_is_higher,
    )
    timeline: List[ExecutionSlice] = []
    queue_trace: List[str] = []

    current_time = 0
    completed_count = 0
    context_switches = 0
    last_pid: Optional[str] = None

    def enqueue_arrivals_up_to(t: int) -> None:
        nonlocal next_arrival_idx
        while (
            next_arrival_idx < total_processes
            and unarrived[next_arrival_idx].arrival_time <= t
        ):
            arriving = unarrived[next_arrival_idx]
            ready_queue.enqueue(arriving)
            queue_trace.append(
                f"t={arriving.arrival_time}: {arriving.pid} arrived -> ReadyQueue={ready_queue.snapshot()}"
            )
            next_arrival_idx += 1

    enqueue_arrivals_up_to(current_time)

    while completed_count < total_processes:
        if ready_queue.is_empty():
            next_arrival_time = unarrived[next_arrival_idx].arrival_time
            _append_slice(timeline, "IDLE", current_time, next_arrival_time, "idle")
            queue_trace.append(
                f"t={current_time}..{next_arrival_time}: CPU IDLE"
            )
            current_time = next_arrival_time
            enqueue_arrivals_up_to(current_time)
            continue

        chosen = ready_queue.dequeue()
        assert chosen is not None

        # Context switch check: switching from a previously running process to a different one
        if last_pid is not None and chosen.pid != last_pid:
            context_switches += 1
            if cs_overhead > 0:
                cs_end = current_time + cs_overhead
                detail = f"{last_pid} -> {chosen.pid}"
                _append_slice(timeline, "CS", current_time, cs_end, "cs", detail=detail)
                queue_trace.append(
                    f"t={current_time}..{cs_end}: Context Switch ({detail})"
                )
                current_time = cs_end
                enqueue_arrivals_up_to(current_time)
            else:
                queue_trace.append(
                    f"t={current_time}: Context Switch ({last_pid} -> {chosen.pid})"
                )

        if chosen.first_start_time is None:
            chosen.first_start_time = current_time

        # Determine how long `chosen` runs in this dispatch
        if spec.key == "RR":
            assert effective_quantum is not None
            run_duration = min(chosen.remaining_time, effective_quantum)
        elif spec.preemptive:
            # Check if a strictly better process arrived during CS overhead
            better_waiting = False
            best_waiting = ready_queue.peek()
            if best_waiting is not None:
                if spec.policy == "srtf":
                    better_waiting = (
                        best_waiting.remaining_time,
                        best_waiting.arrival_time,
                        best_waiting.input_index,
                    ) < (
                        chosen.remaining_time,
                        chosen.arrival_time,
                        chosen.input_index,
                    )
                elif spec.policy == "priority":
                    b_prio = (
                        best_waiting.priority
                        if lower_priority_is_higher
                        else -best_waiting.priority
                    )
                    c_prio = (
                        chosen.priority
                        if lower_priority_is_higher
                        else -chosen.priority
                    )
                    better_waiting = (
                        b_prio,
                        best_waiting.arrival_time,
                        best_waiting.input_index,
                    ) < (
                        c_prio,
                        chosen.arrival_time,
                        chosen.input_index,
                    )

            if better_waiting:
                run_duration = 1
            elif next_arrival_idx < total_processes:
                next_arr_t = unarrived[next_arrival_idx].arrival_time
                run_duration = min(chosen.remaining_time, max(1, next_arr_t - current_time))
            else:
                run_duration = chosen.remaining_time
        else:
            # Non-preemptive: runs to completion
            run_duration = chosen.remaining_time

        exec_end = current_time + run_duration
        _append_slice(timeline, chosen.pid, current_time, exec_end, "process")
        queue_trace.append(
            f"t={current_time}..{exec_end}: Running {chosen.pid} (rem={chosen.remaining_time - run_duration})"
        )

        chosen.remaining_time -= run_duration
        current_time = exec_end
        last_pid = chosen.pid

        # Standard OS convention: enqueue arrivals up to current_time BEFORE re-enqueuing preempted process
        enqueue_arrivals_up_to(current_time)

        if chosen.remaining_time == 0:
            chosen.completion_time = current_time
            completed_count += 1
            queue_trace.append(f"t={current_time}: {chosen.pid} completed")
        else:
            ready_queue.enqueue(chosen)
            queue_trace.append(
                f"t={current_time}: {chosen.pid} preempted -> ReadyQueue={ready_queue.snapshot()}"
            )

    # Compute per-process & aggregate metrics in original input order
    process_metrics: List[ProcessMetrics] = []
    for st in states:
        assert st.completion_time is not None and st.first_start_time is not None
        tat = st.completion_time - st.arrival_time
        wt = tat - st.burst_time
        rt = st.first_start_time - st.arrival_time
        process_metrics.append(
            ProcessMetrics(
                pid=st.pid,
                arrival_time=st.arrival_time,
                burst_time=st.burst_time,
                priority=st.priority,
                first_start_time=st.first_start_time,
                completion_time=st.completion_time,
                turnaround_time=tat,
                waiting_time=wt,
                response_time=rt,
            )
        )

    total_time = timeline[-1].end if timeline else 0
    total_burst_time = sum(m.burst_time for m in process_metrics)
    total_cs_time = sum(s.duration for s in timeline if s.kind == "cs")
    total_idle_time = sum(s.duration for s in timeline if s.kind == "idle")

    n = len(process_metrics)
    avg_wt = sum(m.waiting_time for m in process_metrics) / n
    avg_tat = sum(m.turnaround_time for m in process_metrics) / n
    avg_rt = sum(m.response_time for m in process_metrics) / n
    cpu_util = (total_burst_time / total_time * 100.0) if total_time > 0 else 0.0
    throughput = (n / total_time) if total_time > 0 else 0.0

    return SimulationResult(
        algorithm=spec.key,
        quantum=effective_quantum,
        cs_overhead=cs_overhead,
        lower_priority_is_higher=lower_priority_is_higher,
        timeline=timeline,
        process_metrics=process_metrics,
        queue_trace=queue_trace,
        context_switches=context_switches,
        total_time=total_time,
        total_burst_time=total_burst_time,
        total_cs_time=total_cs_time,
        total_idle_time=total_idle_time,
        avg_waiting_time=avg_wt,
        avg_turnaround_time=avg_tat,
        avg_response_time=avg_rt,
        cpu_utilization=cpu_util,
        throughput=throughput,
    )


def compare_algorithms(
    processes: Sequence[Process],
    algorithms: Optional[Iterable[str]] = None,
    quantum: int = 2,
    cs_overhead: int = 0,
    lower_priority_is_higher: bool = True,
) -> List[SimulationResult]:
    """Run multiple scheduling algorithms on the same workload for comparison."""
    selected = list(algorithms) if algorithms is not None else list(ALGORITHMS.keys())
    return [
        run_simulation(
            processes=processes,
            algorithm=algo,
            quantum=quantum,
            cs_overhead=cs_overhead,
            lower_priority_is_higher=lower_priority_is_higher,
        )
        for algo in selected
    ]


@dataclass(frozen=True)
class OverheadImpactPoint:
    """Comparison snapshot for a given algorithm and context switch overhead."""

    algorithm: str
    cs_overhead: int
    context_switches: int
    total_cs_time: int
    total_time: int
    avg_waiting_time: float
    avg_turnaround_time: float
    avg_response_time: float
    cpu_utilization: float


def analyze_context_switch_impact(
    processes: Sequence[Process],
    algorithms: Optional[Iterable[str]] = None,
    overheads: Sequence[int] = (0, 1, 2, 3),
    quantum: int = 2,
    lower_priority_is_higher: bool = True,
) -> List[OverheadImpactPoint]:
    """Evaluate how increasing context switch overhead degrades each algorithm's metrics."""
    selected = list(algorithms) if algorithms is not None else ["FCFS", "SJF", "SRTF", "Priority", "RR"]
    points: List[OverheadImpactPoint] = []
    for algo in selected:
        for cs in overheads:
            res = run_simulation(
                processes=processes,
                algorithm=algo,
                quantum=quantum,
                cs_overhead=cs,
                lower_priority_is_higher=lower_priority_is_higher,
            )
            points.append(
                OverheadImpactPoint(
                    algorithm=res.algorithm,
                    cs_overhead=cs,
                    context_switches=res.context_switches,
                    total_cs_time=res.total_cs_time,
                    total_time=res.total_time,
                    avg_waiting_time=res.avg_waiting_time,
                    avg_turnaround_time=res.avg_turnaround_time,
                    avg_response_time=res.avg_response_time,
                    cpu_utilization=res.cpu_utilization,
                )
            )
    return points
