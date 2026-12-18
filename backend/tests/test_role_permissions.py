"""KAN-59: Role-based authorization tests without production database access."""

import sys
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import router as auth_router, current_user


class RolePermissionTests(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(auth_router)

        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def set_role(self, role):
        self.app.dependency_overrides[current_user] = (
            lambda: {"role": role}
        )

    def test_patient_cannot_access_dietitian_endpoint(self):
        self.set_role("patient")

        response = self.client.get("/auth/dietitian-check")

        self.assertEqual(response.status_code, 403)

    def test_dietitian_can_access_protected_endpoint(self):
        self.set_role("dietitian")

        response = self.client.get("/auth/dietitian-check")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "dietitian")

    def test_admin_can_access_protected_endpoint(self):
        self.set_role("admin")

        response = self.client.get("/auth/dietitian-check")

        self.assertEqual(response.status_code, 200)

    def test_missing_token_is_rejected(self):
        response = self.client.get("/auth/dietitian-check")

        self.assertEqual(response.status_code, 401)

    def test_invalid_token_is_rejected(self):
        response = self.client.get(
            "/auth/dietitian-check",
            headers={
                "Authorization": "Bearer invalid-token"
            },
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()