"""Tkinter Graphical User Interface for the CPU Process Scheduling Simulator."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional

from scheduler import (
    ALGORITHMS,
    PRESETS,
    ExecutionSlice,
    Process,
    SimulationResult,
    analyze_context_switch_impact,
    compare_algorithms,
    generate_random_processes,
    run_simulation,
)

PALETTE = [
    "#3B82F6",  # Blue
    "#10B981",  # Emerald
    "#8B5CF6",  # Violet
    "#EC4899",  # Pink
    "#14B8A6",  # Teal
    "#F97316",  # Orange
    "#6366F1",  # Indigo
    "#84CC16",  # Lime
    "#06B6D4",  # Cyan
    "#EF4444",  # Red
]
CS_COLOR = "#F59E0B"
IDLE_COLOR = "#94A3B8"


class SchedulerApp(tk.Tk):
    """Desktop GUI for simulating and comparing CPU scheduling algorithms."""

    def __init__(self) -> None:
        super().__init__()
        self.title("CPU Process Scheduling Simulator")
        self.geometry("1220x780")
        self.minsize(1020, 660)

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.processes: List[Process] = list(PRESETS["standard"][1])
        self.pid_colors: Dict[str, str] = {}
        self.last_result: Optional[SimulationResult] = None

        self._build_layout()
        self._refresh_process_table()
        self.run_single_simulation()

    def _build_layout(self) -> None:
        main_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left Panel: Workload & Parameters
        left_frame = ttk.Frame(main_pane, width=360)
        main_pane.add(left_frame, weight=0)

        self._build_workload_panel(left_frame)
        self._build_controls_panel(left_frame)

        # Right Panel: Notebook Tabs
        right_frame = ttk.Frame(main_pane)
        main_pane.add(right_frame, weight=1)

        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_single = ttk.Frame(self.notebook, padding=8)
        self.tab_compare = ttk.Frame(self.notebook, padding=8)
        self.tab_cs = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.tab_single, text="Gantt Chart & Metrics")
        self.notebook.add(self.tab_compare, text="Algorithm Comparison")
        self.notebook.add(self.tab_cs, text="Context Switch Overhead Analysis")

        self._build_single_tab()
        self._build_compare_tab()
        self._build_cs_tab()

    def _build_workload_panel(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Process Workload (Ready Queue Input)", padding=8)
        box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        # Preset row
        preset_row = ttk.Frame(box)
        preset_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(preset_row, text="Preset:").pack(side=tk.LEFT)
        self.preset_var = tk.StringVar(value="standard")
        preset_cb = ttk.Combobox(
            preset_row,
            textvariable=self.preset_var,
            values=list(PRESETS.keys()),
            state="readonly",
            width=14,
        )
        preset_cb.pack(side=tk.LEFT, padx=4)
        ttk.Button(preset_row, text="Load", command=self._load_preset).pack(side=tk.LEFT, padx=2)
        ttk.Button(preset_row, text="Random", command=self._load_random).pack(side=tk.LEFT, padx=2)

        # Process table
        cols = ("pid", "arrival", "burst", "priority")
        self.proc_tree = ttk.Treeview(box, columns=cols, show="headings", height=8)
        for col, title, w in (
            ("pid", "PID", 65),
            ("arrival", "Arrival", 70),
            ("burst", "Burst", 70),
            ("priority", "Priority", 75),
        ):
            self.proc_tree.heading(col, text=title)
            self.proc_tree.column(col, width=w, anchor=tk.CENTER)
        self.proc_tree.pack(fill=tk.BOTH, expand=True)
        self.proc_tree.bind("<<TreeviewSelect>>", self._on_select_process)

        # Editor form
        form = ttk.Frame(box)
        form.pack(fill=tk.X, pady=(6, 0))
        self.var_pid = tk.StringVar(value="P6")
        self.var_at = tk.StringVar(value="0")
        self.var_bt = tk.StringVar(value="5")
        self.var_pr = tk.StringVar(value="2")

        for idx, (lbl, var) in enumerate(
            [("PID", self.var_pid), ("Arrival", self.var_at), ("Burst", self.var_bt), ("Priority", self.var_pr)]
        ):
            ttk.Label(form, text=lbl).grid(row=0, column=idx, padx=2)
            ttk.Entry(form, textvariable=var, width=8, justify=tk.CENTER).grid(row=1, column=idx, padx=2)

        btn_row = ttk.Frame(box)
        btn_row.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(btn_row, text="Add / Update", command=self._add_or_update_process).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3)
        )
        ttk.Button(btn_row, text="Delete Selected", command=self._delete_selected_process).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0)
        )

    def _build_controls_panel(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Simulation Settings", padding=8)
        box.pack(fill=tk.X)

        self.var_algo = tk.StringVar(value="RR")
        self.var_quantum = tk.IntVar(value=2)
        self.var_cs = tk.IntVar(value=0)
        self.var_lower_prio = tk.BooleanVar(value=True)

        ttk.Label(box, text="Algorithm:").grid(row=0, column=0, sticky=tk.W, pady=3)
        ttk.Combobox(
            box,
            textvariable=self.var_algo,
            values=list(ALGORITHMS.keys()),
            state="readonly",
            width=18,
        ).grid(row=0, column=1, sticky=tk.EW, pady=3)

        ttk.Label(box, text="Time Quantum (RR):").grid(row=1, column=0, sticky=tk.W, pady=3)
        ttk.Spinbox(box, from_=1, to=50, textvariable=self.var_quantum, width=10).grid(
            row=1, column=1, sticky=tk.W, pady=3
        )

        ttk.Label(box, text="CS Overhead (time):").grid(row=2, column=0, sticky=tk.W, pady=3)
        ttk.Spinbox(box, from_=0, to=20, textvariable=self.var_cs, width=10).grid(
            row=2, column=1, sticky=tk.W, pady=3
        )

        ttk.Checkbutton(
            box,
            text="Lower priority number = Higher priority",
            variable=self.var_lower_prio,
        ).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=4)

        box.columnconfigure(1, weight=1)

        ttk.Button(box, text="Run Selected Algorithm", command=self.run_single_simulation).grid(
            row=4, column=0, columnspan=2, sticky=tk.EW, pady=(6, 3)
        )
        ttk.Button(box, text="Compare All Algorithms", command=self.run_comparison).grid(
            row=5, column=0, columnspan=2, sticky=tk.EW, pady=3
        )
        ttk.Button(box, text="Analyze CS Overhead Impact", command=self.run_cs_analysis).grid(
            row=6, column=0, columnspan=2, sticky=tk.EW, pady=3
        )

    def _build_single_tab(self) -> None:
        # Gantt chart frame
        gantt_box = ttk.LabelFrame(self.tab_single, text="CPU Execution Gantt Chart", padding=6)
        gantt_box.pack(fill=tk.X, pady=(0, 8))

        self.gantt_canvas = tk.Canvas(gantt_box, height=135, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1")
        h_scroll = ttk.Scrollbar(gantt_box, orient=tk.HORIZONTAL, command=self.gantt_canvas.xview)
        self.gantt_canvas.configure(xscrollcommand=h_scroll.set)
        self.gantt_canvas.pack(fill=tk.X)
        h_scroll.pack(fill=tk.X)

        self.gantt_info_var = tk.StringVar(value="Hover or view slices above.")
        ttk.Label(gantt_box, textvariable=self.gantt_info_var, foreground="#334155").pack(anchor=tk.W, pady=(4, 0))

        # Summary metrics cards
        summary_frame = ttk.Frame(self.tab_single)
        summary_frame.pack(fill=tk.X, pady=(0, 8))
        self.summary_labels: Dict[str, ttk.Label] = {}
        cards = [
            ("avg_wt", "Avg Waiting Time"),
            ("avg_tat", "Avg Turnaround Time"),
            ("avg_rt", "Avg Response Time"),
            ("cs", "Context Switches"),
            ("util", "CPU Utilization"),
            ("throughput", "Throughput"),
        ]
        for idx, (key, title) in enumerate(cards):
            card = ttk.LabelFrame(summary_frame, text=title, padding=6)
            card.grid(row=0, column=idx, sticky=tk.NSEW, padx=3)
            lbl = ttk.Label(card, text="-", font=("Segoe UI", 11, "bold"), foreground="#0F172A")
            lbl.pack()
            self.summary_labels[key] = lbl
            summary_frame.columnconfigure(idx, weight=1)

        # Lower split: Per-process table + Event Trace
        lower_pane = ttk.PanedWindow(self.tab_single, orient=tk.VERTICAL)
        lower_pane.pack(fill=tk.BOTH, expand=True)

        metrics_frame = ttk.LabelFrame(lower_pane, text="Per-Process Metrics", padding=6)
        lower_pane.add(metrics_frame, weight=1)

        cols = ("pid", "at", "bt", "pr", "start", "ct", "tat", "wt", "rt")
        self.metrics_tree = ttk.Treeview(metrics_frame, columns=cols, show="headings", height=6)
        headers = {
            "pid": "PID",
            "at": "Arrival",
            "bt": "Burst",
            "pr": "Priority",
            "start": "First Start",
            "ct": "Completion",
            "tat": "Turnaround",
            "wt": "Waiting",
            "rt": "Response",
        }
        for c in cols:
            self.metrics_tree.heading(c, text=headers[c])
            self.metrics_tree.column(c, width=78, anchor=tk.CENTER)
        self.metrics_tree.pack(fill=tk.BOTH, expand=True)

        trace_frame = ttk.LabelFrame(lower_pane, text="Ready Queue & Scheduler Trace", padding=6)
        lower_pane.add(trace_frame, weight=1)

        self.trace_text = tk.Text(trace_frame, height=7, font=("Consolas", 9), wrap=tk.NONE, state=tk.DISABLED)
        trace_scroll = ttk.Scrollbar(trace_frame, orient=tk.VERTICAL, command=self.trace_text.yview)
        self.trace_text.configure(yscrollcommand=trace_scroll.set)
        self.trace_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        trace_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_compare_tab(self) -> None:
        table_box = ttk.LabelFrame(self.tab_compare, text="Side-by-Side Algorithm Performance", padding=6)
        table_box.pack(fill=tk.X, pady=(0, 8))

        cols = ("algo", "wt", "tat", "rt", "cs", "cs_time", "total_t", "util", "tp")
        self.compare_tree = ttk.Treeview(table_box, columns=cols, show="headings", height=7)
        headers = {
            "algo": "Algorithm",
            "wt": "Avg WT",
            "tat": "Avg TAT",
            "rt": "Avg RT",
            "cs": "Context Switches",
            "cs_time": "CS Time",
            "total_t": "Total Time",
            "util": "CPU Util %",
            "tp": "Throughput",
        }
        for c in cols:
            self.compare_tree.heading(c, text=headers[c])
            self.compare_tree.column(c, width=90, anchor=tk.CENTER)
        self.compare_tree.pack(fill=tk.X)

        chart_box = ttk.LabelFrame(self.tab_compare, text="Avg Waiting Time vs Avg Turnaround Time", padding=6)
        chart_box.pack(fill=tk.BOTH, expand=True)
        self.compare_canvas = tk.Canvas(chart_box, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1")
        self.compare_canvas.pack(fill=tk.BOTH, expand=True)
        self.compare_canvas.bind("<Configure>", lambda _e: self._redraw_compare_chart())
        self._last_comparison: List[SimulationResult] = []

    def _build_cs_tab(self) -> None:
        top_ctrl = ttk.Frame(self.tab_cs)
        top_ctrl.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(top_ctrl, text="Max CS Overhead Sweep:").pack(side=tk.LEFT)
        self.var_max_cs_sweep = tk.IntVar(value=4)
        ttk.Spinbox(top_ctrl, from_=1, to=10, textvariable=self.var_max_cs_sweep, width=6).pack(
            side=tk.LEFT, padx=6
        )
        ttk.Button(top_ctrl, text="Run Overhead Sweep", command=self.run_cs_analysis).pack(side=tk.LEFT)
        ttk.Label(
            top_ctrl,
            text="  (Shows how context switching overhead increases waiting time & reduces CPU utilization)",
            foreground="#475569",
        ).pack(side=tk.LEFT)

        table_box = ttk.LabelFrame(self.tab_cs, text="Context Switch Overhead Impact Table", padding=6)
        table_box.pack(fill=tk.X, pady=(0, 8))

        cols = ("algo", "cs_ov", "switches", "cs_time", "total_t", "wt", "tat", "util")
        self.cs_tree = ttk.Treeview(table_box, columns=cols, show="headings", height=8)
        headers = {
            "algo": "Algorithm",
            "cs_ov": "CS Overhead",
            "switches": "Switches",
            "cs_time": "Total CS Time",
            "total_t": "Total Time",
            "wt": "Avg WT",
            "tat": "Avg TAT",
            "util": "CPU Util %",
        }
        for c in cols:
            self.cs_tree.heading(c, text=headers[c])
            self.cs_tree.column(c, width=95, anchor=tk.CENTER)
        self.cs_tree.pack(fill=tk.X)

        chart_box = ttk.LabelFrame(self.tab_cs, text="CPU Utilization (%) vs Context Switch Overhead", padding=6)
        chart_box.pack(fill=tk.BOTH, expand=True)
        self.cs_canvas = tk.Canvas(chart_box, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1")
        self.cs_canvas.pack(fill=tk.BOTH, expand=True)
        self.cs_canvas.bind("<Configure>", lambda _e: self._redraw_cs_chart())
        self._last_cs_points = []

    # --- Workload actions ---

    def _assign_colors(self) -> None:
        self.pid_colors = {
            p.pid: PALETTE[i % len(PALETTE)] for i, p in enumerate(self.processes)
        }

    def _refresh_process_table(self) -> None:
        self._assign_colors()
        for row in self.proc_tree.get_children():
            self.proc_tree.delete(row)
        for p in self.processes:
            self.proc_tree.insert("", tk.END, values=(p.pid, p.arrival_time, p.burst_time, p.priority))

    def _on_select_process(self, _event: object) -> None:
        sel = self.proc_tree.selection()
        if not sel:
            return
        vals = self.proc_tree.item(sel[0], "values")
        self.var_pid.set(str(vals[0]))
        self.var_at.set(str(vals[1]))
        self.var_bt.set(str(vals[2]))
        self.var_pr.set(str(vals[3]))

    def _add_or_update_process(self) -> None:
        try:
            pid = self.var_pid.get().strip()
            at = int(self.var_at.get().strip())
            bt = int(self.var_bt.get().strip())
            pr = int(self.var_pr.get().strip())
            proc = Process(pid=pid, arrival_time=at, burst_time=bt, priority=pr)
        except ValueError as exc:
            messagebox.showerror("Invalid Process", str(exc))
            return

        replaced = False
        for i, existing in enumerate(self.processes):
            if existing.pid == proc.pid:
                self.processes[i] = proc
                replaced = True
                break
        if not replaced:
            self.processes.append(proc)
        self._refresh_process_table()

    def _delete_selected_process(self) -> None:
        sel = self.proc_tree.selection()
        if not sel:
            return
        if len(self.processes) <= 1:
            messagebox.showwarning("Cannot Delete", "At least one process must remain.")
            return
        pid = str(self.proc_tree.item(sel[0], "values")[0])
        self.processes = [p for p in self.processes if p.pid != pid]
        self._refresh_process_table()

    def _load_preset(self) -> None:
        key = self.preset_var.get()
        if key in PRESETS:
            self.processes = list(PRESETS[key][1])
            self._refresh_process_table()
            self.run_single_simulation()

    def _load_random(self) -> None:
        self.processes = generate_random_processes(count=6)
        self._refresh_process_table()
        self.run_single_simulation()

    # --- Simulation runners ---

    def run_single_simulation(self) -> None:
        try:
            res = run_simulation(
                processes=self.processes,
                algorithm=self.var_algo.get(),
                quantum=int(self.var_quantum.get()),
                cs_overhead=int(self.var_cs.get()),
                lower_priority_is_higher=bool(self.var_lower_prio.get()),
            )
        except Exception as exc:
            messagebox.showerror("Simulation Error", str(exc))
            return

        self.last_result = res
        self._render_gantt(res.timeline)
        self.summary_labels["avg_wt"].config(text=f"{res.avg_waiting_time:.2f}")
        self.summary_labels["avg_tat"].config(text=f"{res.avg_turnaround_time:.2f}")
        self.summary_labels["avg_rt"].config(text=f"{res.avg_response_time:.2f}")
        self.summary_labels["cs"].config(text=f"{res.context_switches} (t={res.total_cs_time})")
        self.summary_labels["util"].config(text=f"{res.cpu_utilization:.2f}%")
        self.summary_labels["throughput"].config(text=f"{res.throughput:.4f}")

        for row in self.metrics_tree.get_children():
            self.metrics_tree.delete(row)
        for m in res.process_metrics:
            self.metrics_tree.insert(
                "",
                tk.END,
                values=(
                    m.pid,
                    m.arrival_time,
                    m.burst_time,
                    m.priority,
                    m.first_start_time,
                    m.completion_time,
                    m.turnaround_time,
                    m.waiting_time,
                    m.response_time,
                ),
            )

        self.trace_text.configure(state=tk.NORMAL)
        self.trace_text.delete("1.0", tk.END)
        self.trace_text.insert(tk.END, "\n".join(res.queue_trace))
        self.trace_text.configure(state=tk.DISABLED)

        self.notebook.select(self.tab_single)

    def _render_gantt(self, timeline: List[ExecutionSlice]) -> None:
        c = self.gantt_canvas
        c.delete("all")
        if not timeline:
            return

        total_t = timeline[-1].end
        px_per_unit = max(24, min(48, 760 // max(1, total_t)))
        left_pad = 24
        top_y = 26
        bar_h = 54

        for sl in timeline:
            x0 = left_pad + sl.start * px_per_unit
            x1 = left_pad + sl.end * px_per_unit
            # Ensure even 1-unit CS blocks are clearly legible
            if x1 - x0 < 22:
                px_per_unit = max(px_per_unit, 26)

        for sl in timeline:
            x0 = left_pad + sl.start * px_per_unit
            x1 = left_pad + sl.end * px_per_unit
            if sl.kind == "cs":
                fill = CS_COLOR
                text_color = "#111827"
                lbl = "CS"
            elif sl.kind == "idle":
                fill = IDLE_COLOR
                text_color = "#FFFFFF"
                lbl = "IDLE"
            else:
                fill = self.pid_colors.get(sl.label, "#3B82F6")
                text_color = "#FFFFFF"
                lbl = sl.label

            rect = c.create_rectangle(x0, top_y, x1, top_y + bar_h, fill=fill, outline="#1E293B", width=1.5)
            txt = c.create_text((x0 + x1) / 2, top_y + bar_h / 2, text=lbl, fill=text_color, font=("Segoe UI", 10, "bold"))

            desc = f"{sl.label} ({sl.kind.upper()}): t={sl.start}..{sl.end} (duration={sl.duration})"
            if sl.detail:
                desc += f" [{sl.detail}]"
            for item in (rect, txt):
                c.tag_bind(item, "<Enter>", lambda _e, d=desc: self.gantt_info_var.set(d))

            # Start timestamp tick
            c.create_line(x0, top_y + bar_h, x0, top_y + bar_h + 7, fill="#334155")
            c.create_text(x0, top_y + bar_h + 18, text=str(sl.start), fill="#334155", font=("Segoe UI", 9))

        # Final end timestamp
        end_x = left_pad + total_t * px_per_unit
        c.create_line(end_x, top_y + bar_h, end_x, top_y + bar_h + 7, fill="#334155")
        c.create_text(end_x, top_y + bar_h + 18, text=str(total_t), fill="#334155", font=("Segoe UI", 9))

        c.configure(scrollregion=(0, 0, end_x + 30, 130))

    def run_comparison(self) -> None:
        try:
            results = compare_algorithms(
                processes=self.processes,
                quantum=int(self.var_quantum.get()),
                cs_overhead=int(self.var_cs.get()),
                lower_priority_is_higher=bool(self.var_lower_prio.get()),
            )
        except Exception as exc:
            messagebox.showerror("Comparison Error", str(exc))
            return

        self._last_comparison = results
        for row in self.compare_tree.get_children():
            self.compare_tree.delete(row)
        for r in results:
            name = f"{r.algorithm} (q={r.quantum})" if r.quantum is not None else r.algorithm
            self.compare_tree.insert(
                "",
                tk.END,
                values=(
                    name,
                    f"{r.avg_waiting_time:.2f}",
                    f"{r.avg_turnaround_time:.2f}",
                    f"{r.avg_response_time:.2f}",
                    r.context_switches,
                    r.total_cs_time,
                    r.total_time,
                    f"{r.cpu_utilization:.2f}%",
                    f"{r.throughput:.4f}",
                ),
            )
        self.notebook.select(self.tab_compare)
        self.after(20, self._redraw_compare_chart)

    def _redraw_compare_chart(self) -> None:
        c = self.compare_canvas
        c.delete("all")
        if not self._last_comparison:
            return

        w = max(400, c.winfo_width())
        h = max(240, c.winfo_height())
        pad_l, pad_r, pad_t, pad_b = 55, 25, 35, 50
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        max_val = max(max(r.avg_turnaround_time for r in self._last_comparison), 1.0)
        # Axes
        c.create_line(pad_l, pad_t, pad_l, h - pad_b, fill="#334155", width=1.5)
        c.create_line(pad_l, h - pad_b, w - pad_r, h - pad_b, fill="#334155", width=1.5)

        # Y gridlines
        for step in range(5):
            frac = step / 4
            y = h - pad_b - frac * plot_h
            val = frac * max_val
            c.create_line(pad_l, y, w - pad_r, y, fill="#E2E8F0")
            c.create_text(pad_l - 8, y, text=f"{val:.1f}", anchor=tk.E, font=("Segoe UI", 8), fill="#475569")

        n = len(self._last_comparison)
        group_w = plot_w / max(1, n)
        bar_w = min(28, group_w * 0.3)

        for idx, r in enumerate(self._last_comparison):
            cx = pad_l + (idx + 0.5) * group_w
            wt_h = (r.avg_waiting_time / max_val) * plot_h
            tat_h = (r.avg_turnaround_time / max_val) * plot_h

            # Avg WT bar
            c.create_rectangle(cx - bar_w - 2, h - pad_b - wt_h, cx - 2, h - pad_b, fill="#3B82F6", outline="")
            c.create_text(cx - bar_w / 2 - 2, h - pad_b - wt_h - 8, text=f"{r.avg_waiting_time:.1f}", font=("Segoe UI", 8))

            # Avg TAT bar
            c.create_rectangle(cx + 2, h - pad_b - tat_h, cx + bar_w + 2, h - pad_b, fill="#10B981", outline="")
            c.create_text(cx + bar_w / 2 + 2, h - pad_b - tat_h - 8, text=f"{r.avg_turnaround_time:.1f}", font=("Segoe UI", 8))

            c.create_text(cx, h - pad_b + 16, text=r.algorithm, font=("Segoe UI", 9, "bold"), fill="#1E293B")

        # Legend
        c.create_rectangle(pad_l + 10, 10, pad_l + 24, 22, fill="#3B82F6", outline="")
        c.create_text(pad_l + 30, 16, text="Avg Waiting Time", anchor=tk.W, font=("Segoe UI", 9))
        c.create_rectangle(pad_l + 160, 10, pad_l + 174, 22, fill="#10B981", outline="")
        c.create_text(pad_l + 180, 16, text="Avg Turnaround Time", anchor=tk.W, font=("Segoe UI", 9))

    def run_cs_analysis(self) -> None:
        try:
            max_cs = max(1, int(self.var_max_cs_sweep.get()))
            overheads = list(range(0, max_cs + 1))
            points = analyze_context_switch_impact(
                processes=self.processes,
                algorithms=["FCFS", "SJF", "SRTF", "Priority", "RR"],
                overheads=overheads,
                quantum=int(self.var_quantum.get()),
                lower_priority_is_higher=bool(self.var_lower_prio.get()),
            )
        except Exception as exc:
            messagebox.showerror("Analysis Error", str(exc))
            return

        self._last_cs_points = points
        for row in self.cs_tree.get_children():
            self.cs_tree.delete(row)
        for pt in points:
            self.cs_tree.insert(
                "",
                tk.END,
                values=(
                    pt.algorithm,
                    pt.cs_overhead,
                    pt.context_switches,
                    pt.total_cs_time,
                    pt.total_time,
                    f"{pt.avg_waiting_time:.2f}",
                    f"{pt.avg_turnaround_time:.2f}",
                    f"{pt.cpu_utilization:.2f}%",
                ),
            )
        self.notebook.select(self.tab_cs)
        self.after(20, self._redraw_cs_chart)

    def _redraw_cs_chart(self) -> None:
        c = self.cs_canvas
        c.delete("all")
        if not self._last_cs_points:
            return

        w = max(400, c.winfo_width())
        h = max(220, c.winfo_height())
        pad_l, pad_r, pad_t, pad_b = 55, 130, 30, 45
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        overheads = sorted({pt.cs_overhead for pt in self._last_cs_points})
        algos = []
        for pt in self._last_cs_points:
            if pt.algorithm not in algos:
                algos.append(pt.algorithm)

        min_u = max(0.0, min(pt.cpu_utilization for pt in self._last_cs_points) - 10.0)
        max_u = 100.0

        c.create_line(pad_l, pad_t, pad_l, h - pad_b, fill="#334155", width=1.5)
        c.create_line(pad_l, h - pad_b, w - pad_r, h - pad_b, fill="#334155", width=1.5)

        for step in range(5):
            frac = step / 4
            y = h - pad_b - frac * plot_h
            val = min_u + frac * (max_u - min_u)
            c.create_line(pad_l, y, w - pad_r, y, fill="#E2E8F0")
            c.create_text(pad_l - 8, y, text=f"{val:.0f}%", anchor=tk.E, font=("Segoe UI", 8), fill="#475569")

        max_ov = max(overheads) or 1
        for ov in overheads:
            x = pad_l + (ov / max_ov) * plot_w
            c.create_text(x, h - pad_b + 16, text=f"CS={ov}", font=("Segoe UI", 8), fill="#334155")

        for idx, algo in enumerate(algos):
            color = PALETTE[idx % len(PALETTE)]
            pts_algo = [pt for pt in self._last_cs_points if pt.algorithm == algo]
            coords = []
            for pt in pts_algo:
                x = pad_l + (pt.cs_overhead / max_ov) * plot_w
                y = h - pad_b - ((pt.cpu_utilization - min_u) / max(1e-6, max_u - min_u)) * plot_h
                coords.append((x, y))
            for i in range(len(coords) - 1):
                c.create_line(coords[i][0], coords[i][1], coords[i + 1][0], coords[i + 1][1], fill=color, width=2.5)
            for x, y in coords:
                c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=color, outline="#FFFFFF")

            ly = pad_t + idx * 22
            lx = w - pad_r + 16
            c.create_line(lx, ly + 6, lx + 18, ly + 6, fill=color, width=3)
            c.create_text(lx + 24, ly + 6, text=algo, anchor=tk.W, font=("Segoe UI", 9, "bold"), fill="#1E293B")


def launch_gui() -> None:
    app = SchedulerApp()
    app.mainloop()


if __name__ == "__main__":
    launch_gui()
