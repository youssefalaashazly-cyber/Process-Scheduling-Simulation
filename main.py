"""CLI & Entry Point for the CPU Process Scheduling Simulator."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from scheduler import (
    ALGORITHMS,
    PRESETS,
    Process,
    analyze_context_switch_impact,
    compare_algorithms,
    format_comparison_table,
    format_cs_analysis_table,
    format_simulation_report,
    generate_random_processes,
    run_simulation,
)


def _print_processes(processes: List[Process]) -> None:
    print("\nCurrent Process Workload:")
    print(f"{'PID':<6} {'Arrival':>8} {'Burst':>8} {'Priority':>10}")
    print("-" * 36)
    for p in processes:
        print(f"{p.pid:<6} {p.arrival_time:>8} {p.burst_time:>8} {p.priority:>10}")
    print()


def _prompt_int(prompt: str, default: Optional[int] = None, min_val: int = 0) -> int:
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        try:
            val = int(raw)
            if val < min_val:
                print(f"Please enter an integer >= {min_val}.")
                continue
            return val
        except ValueError:
            print("Invalid integer. Please try again.")


def _input_custom_processes() -> List[Process]:
    count = _prompt_int("Number of processes: ", default=4, min_val=1)
    processes: List[Process] = []
    seen = set()
    for i in range(1, count + 1):
        default_pid = f"P{i}"
        while True:
            pid = input(f"Process {i} PID [{default_pid}]: ").strip() or default_pid
            if pid in seen:
                print(f"PID '{pid}' already exists. Choose a unique PID.")
            else:
                seen.add(pid)
                break
        arrival = _prompt_int(f"  {pid} Arrival Time [0]: ", default=0, min_val=0)
        burst = _prompt_int(f"  {pid} CPU Burst Time [4]: ", default=4, min_val=1)
        priority = _prompt_int(
            f"  {pid} Priority (lower = higher) [1]: ", default=1, min_val=0
        )
        processes.append(Process(pid=pid, arrival_time=arrival, burst_time=burst, priority=priority))
    return processes


def _choose_preset() -> List[Process]:
    keys = list(PRESETS.keys())
    print("\nAvailable Presets:")
    for idx, key in enumerate(keys, 1):
        desc, procs = PRESETS[key]
        print(f"  {idx}. {key} - {desc} ({len(procs)} processes)")
    choice = _prompt_int(f"Select preset [1-{len(keys)}]: ", default=1, min_val=1)
    if choice > len(keys):
        choice = 1
    _, procs = PRESETS[keys[choice - 1]]
    return list(procs)


def _interactive_loop() -> None:
    processes: List[Process] = list(PRESETS["standard"][1])
    quantum = 2
    cs_overhead = 0

    print("============================================================")
    print("   CPU Process Scheduling Simulator (FCFS/SJF/Priority/RR)  ")
    print("============================================================")

    while True:
        _print_processes(processes)
        print(f"Settings: Quantum={quantum}, CS Overhead={cs_overhead}")
        print("Menu:")
        print("  1. Run Single Algorithm (Gantt Chart + Metrics)")
        print("  2. Compare All Algorithms")
        print("  3. Context Switch Overhead Impact Analysis")
        print("  4. Change Settings (Time Quantum & CS Overhead)")
        print("  5. Load Preset Workload")
        print("  6. Enter Custom Processes")
        print("  7. Generate Random Processes")
        print("  8. Launch Graphical UI (Tkinter GUI)")
        print("  0. Exit")

        choice = input("\nChoose an option: ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        elif choice == "1":
            algo_keys = list(ALGORITHMS.keys())
            print("\nAlgorithms:")
            for idx, k in enumerate(algo_keys, 1):
                print(f"  {idx}. {k} - {ALGORITHMS[k].name}")
            sel = _prompt_int(f"Choose algorithm [1-{len(algo_keys)}]: ", default=1, min_val=1)
            if sel > len(algo_keys):
                sel = 1
            algo = algo_keys[sel - 1]
            show_trace = input("Show ReadyQueue step trace? (y/N): ").strip().lower() == "y"
            res = run_simulation(processes, algo, quantum=quantum, cs_overhead=cs_overhead)
            print()
            print(format_simulation_report(res, include_trace=show_trace))
        elif choice == "2":
            results = compare_algorithms(processes, quantum=quantum, cs_overhead=cs_overhead)
            print("\n=== Algorithm Comparison ===")
            print(format_comparison_table(results))
            show_gantts = input("\nPrint Gantt charts for each algorithm? (Y/n): ").strip().lower()
            if show_gantts != "n":
                for r in results:
                    print()
                    print(format_simulation_report(r, include_trace=False))
        elif choice == "3":
            raw = input("Enter CS overheads to test (space-separated) [0 1 2 3]: ").strip()
            if raw:
                try:
                    overheads = [int(x) for x in raw.split() if int(x) >= 0]
                except ValueError:
                    print("Invalid list; using default [0, 1, 2, 3].")
                    overheads = [0, 1, 2, 3]
            else:
                overheads = [0, 1, 2, 3]
            points = analyze_context_switch_impact(
                processes, overheads=overheads, quantum=quantum
            )
            print("\n=== Context Switch Overhead Impact Analysis ===")
            print(format_cs_analysis_table(points))
        elif choice == "4":
            quantum = _prompt_int(f"Round-Robin Time Quantum [{quantum}]: ", default=quantum, min_val=1)
            cs_overhead = _prompt_int(
                f"Context Switch Overhead [{cs_overhead}]: ", default=cs_overhead, min_val=0
            )
        elif choice == "5":
            processes = _choose_preset()
        elif choice == "6":
            processes = _input_custom_processes()
        elif choice == "7":
            cnt = _prompt_int("Process count [6]: ", default=6, min_val=1)
            processes = generate_random_processes(count=cnt)
        elif choice == "8":
            from gui import launch_gui

            launch_gui()
        else:
            print("Unknown option. Please choose 0-8.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CPU Process Scheduling Simulator (FCFS, SJF, SRTF, Priority, RR)"
    )
    parser.add_argument("--gui", action="store_true", help="Launch the Tkinter GUI")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a complete non-interactive demo comparing algorithms and CS overhead",
    )
    parser.add_argument(
        "--preset",
        choices=list(PRESETS.keys()),
        default="standard",
        help="Built-in process workload preset (default: standard)",
    )
    parser.add_argument(
        "--algo",
        help="Run a single algorithm (FCFS, SJF, SRTF, Priority, Priority-P, RR)",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Compare all algorithms on the selected preset",
    )
    parser.add_argument(
        "--cs-analysis",
        action="store_true",
        help="Run Context Switch Overhead impact analysis",
    )
    parser.add_argument(
        "--quantum",
        type=int,
        default=2,
        help="Time quantum for Round-Robin (default: 2)",
    )
    parser.add_argument(
        "--cs-overhead",
        type=int,
        default=0,
        help="Context switch overhead duration in time units (default: 0)",
    )
    parser.add_argument(
        "--overheads",
        type=int,
        nargs="+",
        default=[0, 1, 2, 3],
        help="Overhead values for --cs-analysis (default: 0 1 2 3)",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Include ReadyQueue step-by-step trace in single-algorithm output",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.gui:
        from gui import launch_gui

        launch_gui()
        return 0

    _, processes = PRESETS[args.preset]

    if args.demo:
        _print_processes(processes)
        results = compare_algorithms(
            processes, quantum=args.quantum, cs_overhead=args.cs_overhead
        )
        print("=== Algorithm Comparison ===")
        print(format_comparison_table(results))
        for r in results:
            print()
            print(format_simulation_report(r, include_trace=False))
        print("\n=== Context Switch Overhead Impact Analysis ===")
        points = analyze_context_switch_impact(
            processes, overheads=args.overheads, quantum=args.quantum
        )
        print(format_cs_analysis_table(points))
        return 0

    if args.algo or args.compare or args.cs_analysis:
        _print_processes(processes)
        if args.algo:
            res = run_simulation(
                processes,
                args.algo,
                quantum=args.quantum,
                cs_overhead=args.cs_overhead,
            )
            print(format_simulation_report(res, include_trace=args.trace))
        if args.compare:
            results = compare_algorithms(
                processes, quantum=args.quantum, cs_overhead=args.cs_overhead
            )
            print("\n=== Algorithm Comparison ===")
            print(format_comparison_table(results))
        if args.cs_analysis:
            points = analyze_context_switch_impact(
                processes, overheads=args.overheads, quantum=args.quantum
            )
            print("\n=== Context Switch Overhead Impact Analysis ===")
            print(format_cs_analysis_table(points))
        return 0

    _interactive_loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
