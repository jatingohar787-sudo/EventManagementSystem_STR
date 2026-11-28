from contextlib import contextmanager
from datetime import date, timedelta
import unittest
from unittest.mock import MagicMock, patch

import app as eventease


class EventEaseUnitAndIntegrationTests(unittest.TestCase):
    def setUp(self):
        eventease.app.config["TESTING"] = True
        self.client = eventease.app.test_client()

    def _set_csrf(self):
        with self.client.session_transaction() as sess:
            sess["_csrf_token"] = "test-csrf-token"
        return "test-csrf-token"

    def test_is_safe_next_url(self):
        self.assertTrue(eventease.is_safe_next_url("/events/1"))
        self.assertTrue(eventease.is_safe_next_url("/dashboard"))
        self.assertFalse(eventease.is_safe_next_url("https://evil.example/phish"))
        self.assertFalse(eventease.is_safe_next_url("//evil.example"))
        self.assertFalse(eventease.is_safe_next_url(""))

    def test_validate_event_form_valid_and_invalid(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        valid = eventease.validate_event_form(
            {
                "title": "Tech Summit",
                "category": "Technology",
                "description": "Annual student developer conference.",
                "event_date": tomorrow,
                "venue": "Main Auditorium",
                "price": "199.50",
                "capacity": "120",
            }
        )
        self.assertEqual(valid[0], "Tech Summit")
        self.assertEqual(valid[5], 199.5)
        self.assertEqual(valid[6], 120)

        with self.assertRaises(ValueError):
            eventease.validate_event_form(
                {
                    "title": "Past Event",
                    "category": "Music",
                    "description": "Should fail because date is in past.",
                    "event_date": yesterday,
                    "venue": "Hall A",
                    "price": "0",
                    "capacity": "50",
                }
            )

        with self.assertRaises(ValueError):
            eventease.validate_event_form(
                {
                    "title": "Bad Category",
                    "category": "InvalidCat",
                    "description": "Should fail for invalid category.",
                    "event_date": tomorrow,
                    "venue": "Hall A",
                    "price": "100",
                    "capacity": "50",
                }
            )

    def test_public_pages_render(self):
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchone.side_effect = [
            {"total_events": 6, "upcoming_events": 6},
            {"total_users": 3},
        ]

        @contextmanager
        def fake_db(dictionary=False):
            yield mock_conn, mock_cur

        with patch("app.db_session", fake_db):
            res_home = self.client.get("/")
            self.assertEqual(res_home.status_code, 200)
            self.assertIn(b"EventEase", res_home.data)

        for path in ("/events", "/events.html", "/events/1", "/login", "/register", "/contact", "/admin/login"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Expected 200 for {path}")

    def test_protected_routes_require_auth(self):
        for path in ("/dashboard", "/admin", "/edit-event/1"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 302)

    def test_csrf_blocks_post_without_token(self):
        res = self.client.post("/contact", data={"name": "Test", "email": "a@b.com", "message": "Hello world test"})
        self.assertEqual(res.status_code, 302)

    def test_api_events_returns_availability(self):
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchall.return_value = [
            {
                "id": 1,
                "title": "Student Tech Meetup",
                "category": "Technology",
                "description": "Coding meetup",
                "date": "2027-01-25",
                "is_upcoming": 1,
                "venue": "Innovation Centre",
                "price": 0,
                "capacity": 100,
                "booked_seats": 25,
            }
        ]

        @contextmanager
        def fake_db(dictionary=False):
            yield mock_conn, mock_cur

        with patch("app.db_session", fake_db):
            res = self.client.get("/api/events")
            self.assertEqual(res.status_code, 200)
            payload = res.get_json()
            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]["available_seats"], 75)
            self.assertTrue(payload[0]["is_upcoming"])

    def test_book_event_prevents_overbooking(self):
        csrf = self._set_csrf()
        with self.client.session_transaction() as sess:
            sess["user_id"] = 10
            sess["user_name"] = "Aarav"

        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchone.side_effect = [
            {"event_id": 1, "title": "Tech Meetup", "capacity": 10, "is_upcoming": 1},
            {"booked": 8},
        ]

        @contextmanager
        def fake_db(dictionary=False):
            yield mock_conn, mock_cur

        with patch("app.db_session", fake_db):
            res = self.client.post(
                "/book-event/1",
                data={"csrf_token": csrf, "quantity": "5"},
                follow_redirects=False,
            )
            self.assertEqual(res.status_code, 302)
            self.assertIn("/events/1", res.location)
            mock_conn.rollback.assert_called_once()
            mock_conn.commit.assert_not_called()

    def test_book_event_success_commits_and_redirects_dashboard(self):
        csrf = self._set_csrf()
        with self.client.session_transaction() as sess:
            sess["user_id"] = 10
            sess["user_name"] = "Aarav"

        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchone.side_effect = [
            {"event_id": 1, "title": "Tech Meetup", "capacity": 50, "is_upcoming": 1},
            {"booked": 10},
        ]

        @contextmanager
        def fake_db(dictionary=False):
            yield mock_conn, mock_cur

        with patch("app.db_session", fake_db):
            res = self.client.post(
                "/book-event/1",
                data={"csrf_token": csrf, "quantity": "2"},
                follow_redirects=False,
            )
            self.assertEqual(res.status_code, 302)
            self.assertIn("/dashboard", res.location)
            mock_conn.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
