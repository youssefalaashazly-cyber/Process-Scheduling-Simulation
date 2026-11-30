"""Core data structures and ReadyQueue implementation for CPU scheduling."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Iterable, List, Literal, Optional

QueuePolicy = Literal["fifo", "rr", "sjf", "srtf", "priority"]
SliceKind = Literal["process", "cs", "idle"]


@dataclass(frozen=True)
class Process:
    """Immutable definition of a process submitted to the CPU scheduler.

    Attributes:
        pid: Unique process identifier (e.g., 'P1').
        arrival_time: Time unit when the process arrives in the ready queue (>= 0).
        burst_time: Total CPU burst time required (> 0).
        priority: Scheduling priority (lower integer = higher priority by default).
    """

    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 0

    def __post_init__(self) -> None:
        if not self.pid or not str(self.pid).strip():
            raise ValueError("Process pid must be a non-empty string.")
        if self.arrival_time < 0:
            raise ValueError(f"arrival_time must be >= 0 (got {self.arrival_time}).")
        if self.burst_time <= 0:
            raise ValueError(f"burst_time must be > 0 (got {self.burst_time}).")


@dataclass
class ProcessState:
    """Mutable runtime state for a process during a single simulation run."""

    process: Process
    input_index: int
    remaining_time: int
    first_start_time: Optional[int] = None
    completion_time: Optional[int] = None

    @property
    def pid(self) -> str:
        return self.process.pid

    @property
    def arrival_time(self) -> int:
        return self.process.arrival_time

    @property
    def burst_time(self) -> int:
        return self.process.burst_time

    @property
    def priority(self) -> int:
        return self.process.priority


@dataclass(frozen=True)
class ExecutionSlice:
    """A single contiguous time interval on the CPU timeline (for Gantt charts)."""

    label: str
    start: int
    end: int
    kind: SliceKind
    detail: str = ""

    @property
    def duration(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class ProcessMetrics:
    """Computed scheduling performance metrics for a single process."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    first_start_time: int
    completion_time: int
    turnaround_time: int
    waiting_time: int
    response_time: int


@dataclass
class SimulationResult:
    """Complete output of running a scheduling algorithm on a process set."""

    algorithm: str
    quantum: Optional[int]
    cs_overhead: int
    lower_priority_is_higher: bool
    timeline: List[ExecutionSlice]
    process_metrics: List[ProcessMetrics]
    queue_trace: List[str] = field(default_factory=list)
    context_switches: int = 0
    total_time: int = 0
    total_burst_time: int = 0
    total_cs_time: int = 0
    total_idle_time: int = 0
    avg_waiting_time: float = 0.0
    avg_turnaround_time: float = 0.0
    avg_response_time: float = 0.0
    cpu_utilization: float = 0.0
    throughput: float = 0.0

    def metrics_by_pid(self) -> Dict[str, ProcessMetrics]:
        return {m.pid: m for m in self.process_metrics}


class ReadyQueue:
    """Explicit Ready Queue managing ready processes across scheduling policies.

    Supports FIFO/Round-Robin ordering (deque) as well as selection-based policies
    (SJF, SRTF, Priority) with deterministic tie-breaking on arrival_time and input order.
    """

    def __init__(
        self,
        policy: QueuePolicy = "fifo",
        lower_priority_is_higher: bool = True,
    ) -> None:
        self.policy: QueuePolicy = policy
        self.lower_priority_is_higher = lower_priority_is_higher
        self._queue: Deque[ProcessState] = deque()

    def enqueue(self, state: ProcessState) -> None:
        """Add a ready process to the tail of the ready queue."""
        self._queue.append(state)

    def extend(self, states: Iterable[ProcessState]) -> None:
        """Add multiple ready processes to the tail of the ready queue."""
        for state in states:
            self._queue.append(state)

    def _sort_key(self, state: ProcessState) -> tuple:
        if self.policy == "sjf":
            return (state.burst_time, state.arrival_time, state.input_index)
        if self.policy == "srtf":
            return (state.remaining_time, state.arrival_time, state.input_index)
        if self.policy == "priority":
            prio = state.priority if self.lower_priority_is_higher else -state.priority
            return (prio, state.arrival_time, state.input_index)
        return (state.arrival_time, state.input_index)

    def peek(self) -> Optional[ProcessState]:
        """Inspect the next process to be dispatched without removing it."""
        if not self._queue:
            return None
        if self.policy in ("fifo", "rr"):
            return self._queue[0]
        return min(self._queue, key=self._sort_key)

    def dequeue(self) -> Optional[ProcessState]:
        """Remove and return the next process according to the active policy."""
        if not self._queue:
            return None
        if self.policy in ("fifo", "rr"):
            return self._queue.popleft()
        chosen = min(self._queue, key=self._sort_key)
        self._queue.remove(chosen)
        return chosen

    def is_empty(self) -> bool:
        return len(self._queue) == 0

    def snapshot(self) -> List[str]:
        """Return ordered PIDs currently waiting in the ready queue."""
        if self.policy in ("fifo", "rr"):
            return [s.pid for s in self._queue]
        return [s.pid for s in sorted(self._queue, key=self._sort_key)]

    def __len__(self) -> int:
        return len(self._queue)
