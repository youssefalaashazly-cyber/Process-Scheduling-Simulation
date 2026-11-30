"""Unit tests for the CPU Process Scheduling Simulation engine."""

import unittest

from scheduler import (
    Process,
    ReadyQueue,
    analyze_context_switch_impact,
    compare_algorithms,
    format_gantt_chart,
    run_simulation,
)
from scheduler.models import ProcessState


class TestReadyQueue(unittest.TestCase):
    def test_fifo_and_sjf_and_priority_policies(self) -> None:
        p1 = ProcessState(Process("P1", 0, 6, 3), 0, 6)
        p2 = ProcessState(Process("P2", 1, 2, 2), 1, 2)
        p3 = ProcessState(Process("P3", 2, 4, 1), 2, 4)

        q_fifo = ReadyQueue(policy="fifo")
        q_fifo.extend([p1, p2, p3])
        self.assertEqual(q_fifo.snapshot(), ["P1", "P2", "P3"])
        self.assertEqual(q_fifo.dequeue().pid, "P1")  # type: ignore[union-attr]

        q_sjf = ReadyQueue(policy="sjf")
        q_sjf.extend([p1, p2, p3])
        self.assertEqual(q_sjf.snapshot(), ["P2", "P3", "P1"])
        self.assertEqual(q_sjf.dequeue().pid, "P2")  # type: ignore[union-attr]

        q_prio = ReadyQueue(policy="priority", lower_priority_is_higher=True)
        q_prio.extend([p1, p2, p3])
        self.assertEqual(q_prio.snapshot(), ["P3", "P2", "P1"])
        self.assertEqual(q_prio.dequeue().pid, "P3")  # type: ignore[union-attr]


class TestSchedulingAlgorithms(unittest.TestCase):
    def test_fcfs(self) -> None:
        procs = [Process("P1", 0, 4), Process("P2", 1, 3), Process("P3", 2, 1)]
        res = run_simulation(procs, "FCFS")
        m = res.metrics_by_pid()
        self.assertEqual((m["P1"].completion_time, m["P2"].completion_time, m["P3"].completion_time), (4, 7, 8))
        self.assertAlmostEqual(res.avg_waiting_time, 8 / 3)
        self.assertAlmostEqual(res.avg_turnaround_time, 16 / 3)
        self.assertEqual(res.context_switches, 2)

    def test_sjf_non_preemptive(self) -> None:
        procs = [
            Process("P1", 0, 7),
            Process("P2", 2, 4),
            Process("P3", 4, 1),
            Process("P4", 5, 4),
        ]
        res = run_simulation(procs, "SJF")
        m = res.metrics_by_pid()
        self.assertEqual((m["P1"].completion_time, m["P3"].completion_time, m["P2"].completion_time, m["P4"].completion_time), (7, 8, 12, 16))
        self.assertAlmostEqual(res.avg_waiting_time, 4.0)

    def test_srtf_preemptive(self) -> None:
        procs = [
            Process("P1", 0, 7),
            Process("P2", 2, 4),
            Process("P3", 4, 1),
            Process("P4", 5, 4),
        ]
        res = run_simulation(procs, "SRTF")
        m = res.metrics_by_pid()
        self.assertEqual(m["P3"].completion_time, 5)
        self.assertEqual(m["P2"].completion_time, 7)
        self.assertEqual(m["P4"].completion_time, 11)
        self.assertEqual(m["P1"].completion_time, 16)
        self.assertAlmostEqual(res.avg_waiting_time, 3.0)
        self.assertEqual(res.context_switches, 5)

    def test_priority_non_preemptive_and_preemptive(self) -> None:
        procs = [
            Process("P1", 0, 5, priority=3),
            Process("P2", 1, 3, priority=1),
            Process("P3", 2, 2, priority=2),
        ]
        res_np = run_simulation(procs, "Priority")
        m_np = res_np.metrics_by_pid()
        self.assertEqual((m_np["P1"].completion_time, m_np["P2"].completion_time, m_np["P3"].completion_time), (5, 8, 10))

        res_p = run_simulation(procs, "Priority-P")
        m_p = res_p.metrics_by_pid()
        self.assertEqual((m_p["P2"].completion_time, m_p["P3"].completion_time, m_p["P1"].completion_time), (4, 6, 10))

    def test_round_robin_arrival_before_requeue(self) -> None:
        procs = [Process("P1", 0, 5), Process("P2", 1, 3), Process("P3", 2, 1)]
        res = run_simulation(procs, "RR", quantum=2)
        m = res.metrics_by_pid()
        self.assertEqual((m["P3"].completion_time, m["P2"].completion_time, m["P1"].completion_time), (5, 8, 9))
        self.assertEqual(res.context_switches, 5)

    def test_round_robin_single_process_no_self_context_switch(self) -> None:
        procs = [Process("P1", 0, 5)]
        res = run_simulation(procs, "RR", quantum=2, cs_overhead=2)
        self.assertEqual(res.context_switches, 0)
        self.assertEqual(res.total_cs_time, 0)
        self.assertEqual(res.total_time, 5)

    def test_context_switch_overhead_and_utilization(self) -> None:
        procs = [Process("P1", 0, 4), Process("P2", 0, 3)]
        res = run_simulation(procs, "FCFS", cs_overhead=1)
        self.assertEqual(res.context_switches, 1)
        self.assertEqual(res.total_cs_time, 1)
        self.assertEqual(res.total_time, 8)
        self.assertAlmostEqual(res.cpu_utilization, 87.5)
        self.assertEqual(res.metrics_by_pid()["P2"].completion_time, 8)
        self.assertEqual(res.metrics_by_pid()["P2"].waiting_time, 5)

    def test_cpu_idle_gaps(self) -> None:
        procs = [Process("P1", 3, 2), Process("P2", 8, 2)]
        res = run_simulation(procs, "FCFS")
        self.assertEqual(res.total_idle_time, 6)
        self.assertEqual(res.total_burst_time, 4)
        self.assertEqual(res.total_time, 10)
        self.assertAlmostEqual(res.cpu_utilization, 40.0)

    def test_comparison_and_cs_impact_and_gantt(self) -> None:
        procs = [Process("P1", 0, 6, 2), Process("P2", 1, 3, 1), Process("P3", 2, 2, 3)]
        results = compare_algorithms(procs, quantum=2, cs_overhead=1)
        self.assertEqual(len(results), 6)
        chart = format_gantt_chart(results[-1].timeline)
        self.assertIn("P1", chart)
        self.assertIn("CS", chart)

        points = analyze_context_switch_impact(procs, overheads=[0, 2], quantum=2)
        rr_pts = [pt for pt in points if pt.algorithm == "RR"]
        self.assertEqual(len(rr_pts), 2)
        self.assertLess(rr_pts[1].cpu_utilization, rr_pts[0].cpu_utilization)


if __name__ == "__main__":
    unittest.main()
