"""Tests for the scheduled menu refresh without external services."""

import datetime
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

UPDATE_FILE = Path(__file__).resolve().parents[1] / "update_database.py"
spec = importlib.util.spec_from_file_location("gauchogrub_update_under_test", UPDATE_FILE)
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class DatabaseUpdateTests(unittest.TestCase):
    def setUp(self):
        self.session = MagicMock()
        self.connection = MagicMock()
        self.connection.__enter__.return_value = self.connection
        self.cursor = self.connection.cursor.return_value
        self.cursor.__enter__.return_value = self.cursor
        self.day = datetime.date(2026, 10, 15)

        self.tomorrow = self.day + datetime.timedelta(days=1)

        def get_menu(url, **kwargs):
            response = MagicMock()
            if f"/{self.tomorrow}/Ortega/Lunch" in url:
                response.status_code = 200
                response.json.return_value = [{"name": "Tacos"}]
            elif f"/{self.day}/Carrillo/Lunch" in url:
                response.status_code = 200
                response.json.return_value = [
                    {"name": "Pizza", "station": "Grill"}, {"name": "Soup"}
                ]
            else:
                response.status_code = 404
            return response

        self.session.get.side_effect = get_menu

    def refresh(self):
        with patch.object(updater.psycopg2, "connect", return_value=self.connection):
            updater.refresh_menu("postgres://test", "test-key", self.day, self.session)

    def test_refresh_groups_items_and_saves_snapshot(self):
        self.refresh()
        self.assertEqual(self.session.get.call_count, 32)
        self.assertEqual(self.session.get.call_args.kwargs["timeout"], 10)
        calls = self.cursor.execute.call_args_list
        inserts = [call for call in calls if "INSERT INTO Menu_Items" in call.args[0]]
        self.assertEqual([call.args[1] for call in inserts], [
            ("Pizza", "Carrillo", "Lunch", "Grill"),
            ("Soup", "Carrillo", "Lunch", "General"),
            ("Tacos", "Ortega", "Lunch", "General"),
        ])
        daily, future = [call for call in calls if "INSERT INTO Daily_Menu" in call.args[0]]
        self.assertEqual(daily.args[1][0], self.day)
        self.assertEqual(future.args[1][0], self.tomorrow)
        self.assertEqual(json.loads(future.args[1][1])["Ortega"]["Lunch"], {"General": ["Tacos"]})
        self.assertEqual(json.loads(future.args[1][1])["Carrillo"]["Lunch"], {})
        self.assertEqual(json.loads(daily.args[1][1])["Carrillo"]["Lunch"],
                         {"Grill": ["Pizza"], "General": ["Soup"]})
        cleanup = next(call for call in calls if "DELETE FROM Daily_Menu" in call.args[0])
        self.assertEqual(cleanup.args[1], (self.day, self.tomorrow))
        self.assertEqual(self.connection.__exit__.call_count, 2)
        self.assertEqual(self.connection.close.call_count, 2)

    def test_tomorrow_failure_keeps_todays_commit(self):
        get_menu = self.session.get.side_effect

        def fail_tomorrow(url, **kwargs):
            if f"/{self.tomorrow}/" in url:
                raise TimeoutError
            return get_menu(url, **kwargs)

        self.session.get.side_effect = fail_tomorrow
        with self.assertRaises(TimeoutError):
            self.refresh()
        self.connection.__exit__.assert_called_once_with(None, None, None)
        self.connection.close.assert_called_once()

    def test_server_error_preserves_existing_snapshot(self):
        self.session.get.side_effect = None
        self.session.get.return_value.status_code = 503
        self.session.get.return_value.raise_for_status.side_effect = RuntimeError("upstream down")
        with self.assertRaises(RuntimeError):
            self.refresh()
        self.cursor.execute.assert_not_called()

    def test_closed_day_saves_empty_meals_for_every_hall(self):
        self.session.get.side_effect = None
        for status in (200, 404):
            with self.subTest(status=status):
                self.cursor.reset_mock()
                self.session.reset_mock()
                self.session.get.return_value.status_code = status
                self.session.get.return_value.json.return_value = []
                self.refresh()
                self.assertEqual(self.session.get.call_count, 32)
                daily, cleanup, future = self.cursor.execute.call_args_list
                self.assertEqual(future.args[1], (self.tomorrow, daily.args[1][1]))
                self.assertIn("INSERT INTO Daily_Menu", daily.args[0])
                self.assertEqual(daily.args[1][0], self.day)
                self.assertEqual(json.loads(daily.args[1][1]), {
                    hall: {meal: {} for meal in updater.MEALS}
                    for hall in updater.DINING_HALLS
                })
                self.assertIn("DELETE FROM Daily_Menu", cleanup.args[0])

    def test_malformed_response_preserves_existing_snapshot(self):
        self.session.get.side_effect = None
        self.session.get.return_value.status_code = 200
        self.session.get.return_value.json.return_value = {}
        with self.assertRaises(ValueError):
            self.refresh()
        self.cursor.execute.assert_not_called()

    def test_sql_error_rolls_back_and_closes(self):
        self.cursor.execute.side_effect = RuntimeError("write failed")
        with self.assertRaises(RuntimeError):
            self.refresh()
        self.connection.__exit__.assert_called_once()
        self.connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
