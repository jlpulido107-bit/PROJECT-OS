import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import datetime as dt

from collect_activity import render, local_day_bounds, safe_markdown, report_day, TZ


class TestCollector(unittest.TestCase):
    def test_report_empty(self):
        result = render("2026-10-08", [{
            "repo": "owner/demo", "commits": [], "pull_requests": [], "issues": [],
            "limitations": [],
        }], [])
        self.assertIn("Sin eventos detectados", result)
        self.assertIn("No representa el avance completo", result)

    def test_errors_visible(self):
        result = render("2026-10-08", [], ["SIG: error"])
        self.assertIn("Errores / cobertura parcial", result)
        self.assertIn("SIG: error", result)

    def test_merida_day_bounds(self):
        start, end = local_day_bounds("2026-10-08")
        self.assertEqual(start, "2026-10-08T06:00:00Z")
        self.assertEqual(end, "2026-10-09T06:00:00Z")

    def test_safe_markdown(self):
        self.assertEqual(safe_markdown("a[b]"), "a\\[b\\]")



class TestReportDay(unittest.TestCase):
    """ORD-POS-183: por horario, el día anterior completo de Mérida; a mano, hoy; con fecha, esa fecha."""

    def merida(self, hour, minute):
        return dt.datetime(2026, 11, 30, hour, minute, tzinfo=TZ)

    def test_schedule_on_time_records_previous_day(self):
        # 06:17 UTC = 00:17 de Mérida del 30: registra el 29.
        self.assertEqual(report_day({"GITHUB_EVENT_NAME": "schedule"}, self.merida(0, 17)), "2026-11-29")

    def test_schedule_late_records_previous_day(self):
        # Con el atraso más grande visto (10:18 de Mérida), sigue registrando el 29, no las primeras horas del 30.
        self.assertEqual(report_day({"GITHUB_EVENT_NAME": "schedule"}, self.merida(10, 18)), "2026-11-29")

    def test_schedule_uses_merida_not_utc(self):
        # 2026-12-01 02:00 UTC aún es el 30 en Mérida: registra el 29.
        now = dt.datetime(2026, 12, 1, 2, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(report_day({"GITHUB_EVENT_NAME": "schedule"}, now), "2026-11-29")

    def test_manual_without_date_records_today(self):
        self.assertEqual(report_day({"GITHUB_EVENT_NAME": "workflow_dispatch"}, self.merida(10, 18)), "2026-11-30")
        self.assertEqual(report_day({}, self.merida(0, 17)), "2026-11-30")

    def test_explicit_date_wins(self):
        for event in ("workflow_dispatch", "schedule"):
            env = {"GITHUB_EVENT_NAME": event, "REPORT_DATE": "2026-11-24"}
            self.assertEqual(report_day(env, self.merida(10, 18)), "2026-11-24")

    def test_empty_date_is_not_a_date(self):
        # workflow_dispatch sin report_date pasa REPORT_DATE vacío.
        env = {"GITHUB_EVENT_NAME": "workflow_dispatch", "REPORT_DATE": ""}
        self.assertEqual(report_day(env, self.merida(9, 0)), "2026-11-30")


if __name__ == "__main__":
    unittest.main()
