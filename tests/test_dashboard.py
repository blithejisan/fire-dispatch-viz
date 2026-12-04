"""Focused headless checks for the Stage 4 dashboard controls."""

import unittest
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class DashboardAppTest(unittest.TestCase):
    def run_app(self, configure=None):
        app = AppTest.from_file(str(APP_PATH)).run(timeout=60)
        if configure is not None:
            configure(app)
            app.run(timeout=60)
        self.assertEqual(
            len(app.exception),
            0,
            "\n".join(str(exception) for exception in app.exception),
        )
        return app

    def test_default_state(self):
        app = self.run_app()
        metrics = {metric.label: metric.value for metric in app.metric}
        self.assertEqual(metrics["Calls"], "6,766")
        self.assertEqual(
            app.multiselect(key="severity_filter").value,
            ["Low", "Medium", "High", "Critical"],
        )
        self.assertEqual(app.selectbox(key="city_filter").value, "All cities")
        self.assertEqual(app.selectbox(key="ward_filter").value, "All wards")
        self.assertEqual(
            app.slider(key="date_filter").value,
            (date(2023, 1, 1), date(2025, 12, 31)),
        )
        self.assertEqual(sum(toggle.value for toggle in app.toggle), 8)

    def test_ward_only_filter_keeps_all_enabled_station_markers(self):
        app = self.run_app(
            lambda app: app.selectbox(key="ward_filter").set_value("Korail")
        )
        enabled_station_count = sum(toggle.value for toggle in app.toggle)
        narratives = "\n".join(element.value for element in app.markdown)
        self.assertEqual(enabled_station_count, 8)
        self.assertIn(f"{enabled_station_count} stations active", narratives)
        self.assertIn("1 city", narratives)

    def test_one_city_filter(self):
        app = self.run_app(
            lambda app: app.selectbox(key="city_filter").set_value("Dhaka")
        )
        metrics = {metric.label: metric.value for metric in app.metric}
        narratives = "\n".join(element.value for element in app.markdown)
        self.assertEqual(metrics["Calls"], "5,204")
        self.assertIn("1 city", narratives)
        self.assertIn("6 stations active", narratives)

    def test_critical_only(self):
        self.run_app(
            lambda app: app.multiselect(key="severity_filter").set_value(
                ["Critical"]
            )
        )

    def test_station_can_be_toggled_off(self):
        self.run_app(
            lambda app: app.toggle(key="station_active_0").set_value(False)
        )

    def test_one_month_date_range(self):
        self.run_app(
            lambda app: app.slider(key="date_filter").set_value(
                (date(2024, 2, 1), date(2024, 2, 29))
            )
        )

    def test_empty_severity_selection(self):
        self.run_app(
            lambda app: app.multiselect(key="severity_filter").set_value([])
        )


if __name__ == "__main__":
    unittest.main()
