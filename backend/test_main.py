import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app


class HealthTests(unittest.TestCase):
    def test_health_returns_ok(self):
        with TestClient(app) as client:
            response = client.get("/health")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": "ok"})


    def test_database_health_returns_ok(self):
        with patch("main.connect") as connect, TestClient(app) as client:
            self.assertEqual(client.get("/health/db").json(), {"status": "ok"})
            connect.return_value.__enter__.return_value.execute.assert_called_once_with("SELECT 1")

    def test_database_health_returns_503_when_not_configured(self):
        with patch("main.connect", side_effect=RuntimeError("private config")), TestClient(app) as client:
            response = client.get("/health/db")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"status": "unavailable"})


if __name__ == "__main__":
    unittest.main()
