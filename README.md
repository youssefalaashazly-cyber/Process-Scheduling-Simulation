# CPU Process Scheduling Simulator

A complete, zero-dependency Python simulator for comparing CPU scheduling algorithms, visualizing **Gantt Charts** (both ASCII console and interactive Tkinter GUI), tracing the **Ready Queue**, and analyzing the impact of **Context Switching Overhead**.

## Implemented Features

### Core Requirements
- **Explicit `ReadyQueue`** (`scheduler/models.py`): Supports FIFO/Round-Robin ordering as well as Shortest Job First (`SJF`), Shortest Remaining Time First (`SRTF`), and `Priority` selection with deterministic tie-breaking (`arrival_time`, then input order).
- **Scheduling Algorithms** (`scheduler/algorithms.py`):
  - **FCFS** — First-Come, First-Served (Non-Preemptive)
  - **SJF** — Shortest Job First (Non-Preemptive)
  - **SRTF** — Shortest Remaining Time First (Preemptive SJF)
  - **Priority** — Priority Scheduling (Non-Preemptive)
  - **Priority-P** — Priority Scheduling (Preemptive)
  - **RR** — Round-Robin (Preemptive with configurable Time Quantum)
- **Context Switching & CPU Burst Tracking**:
  - Tracks total CPU burst time, idle gaps, context switch count, and total context switch overhead time.
- **Performance Metrics**:
  - Per-process: Completion Time (`CT`), Turnaround Time (`TAT = CT - AT`), Waiting Time (`WT = TAT - BT`), Response Time (`RT = First Start - AT`).
  - System-wide: Average Waiting Time, Average Turnaround Time, Average Response Time, CPU Utilization (%), and Throughput.

### Bonus Extensions
- **Gantt Chart Visualization**:
  - Console ASCII Gantt chart (`scheduler/gantt.py`) with automatic line wrapping and aligned timestamps.
  - Interactive Tkinter GUI (`gui.py`) with color-coded process blocks, `[CS]` blocks, `[IDLE]` blocks, hover details, and scrolling.
- **Context Switch Overhead Analysis**:
  - Injects configurable `[CS]` delay slices whenever the CPU switches between distinct processes.
  - Sweeps across multiple overhead values (`CS = 0, 1, 2, ...`) to demonstrate how frequent preemptions (e.g., small Round-Robin quantums) increase average waiting time and reduce CPU utilization.

## How to Run

No third-party packages are required (standard Python 3.10+ with built-in `tkinter`).

```bash
# 1. Launch Interactive CLI Menu
python main.py

# 2. Launch Graphical User Interface (Tkinter GUI)
python main.py --gui

# 3. Run Full Non-Interactive Demo (Comparison + Gantt Charts + CS Overhead Analysis)
python main.py --demo

# 4. Run a Specific Algorithm with ReadyQueue Trace
python main.py --preset convoy --algo RR --quantum 2 --cs-overhead 1 --trace

# 5. Run Unit Tests
python -m unittest discover -s tests -v
```
