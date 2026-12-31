"""KAN-99: authentication and role-based access (synthetic data only).

Every database connection is mocked. Requests carry real tokens signed with a test secret, so
current_user and require_roles run as they do in the app. No dependency is overridden.
"""

import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import create_access_token, hash_password
from main import app

SECRET = "synthetic-test-secret-only-1234567890"
OTHER_SECRET = "another-synthetic-secret-only-0987654321"
PASSWORD = "Synthetic!Pass1"
EMAIL = "synthetic.user@example.com"
SOME_ID = "11111111-1111-4111-8111-111111111111"

EVERY_ROLE = ("patient", "dietitian", "admin", "visitor")  # "visitor" stands for an unknown role

# (method, path as in the API schema) -> roles allowed to use it
PROTECTED = {
    ("GET", "/auth/me"): EVERY_ROLE,
    ("POST", "/auth/change-password"): EVERY_ROLE,
    ("GET", "/auth/dietitian-check"): ("dietitian", "admin"),
    ("GET", "/patients/me"): ("patient",),
    ("PUT", "/patients/me"): ("patient",),
    ("GET", "/patients/me/preferences"): ("patient",),
    ("PUT", "/patients/me/preferences"): ("patient",),
    ("GET", "/patients/assigned"): ("dietitian",),
    ("GET", "/patients/assigned/{patient_id}"): ("dietitian",),
    ("POST", "/patients/assigned/{patient_id}"): ("dietitian",),
    ("PUT", "/patients/assigned/{patient_id}"): ("dietitian",),
    ("GET", "/patients/assigned/{patient_id}/preferences"): ("dietitian",),
    ("PUT", "/patients/assigned/{patient_id}/preferences"): ("dietitian",),
    ("POST", "/patients/assigned/{patient_id}/invite"): ("dietitian",),
    ("GET", "/patients/roster"): ("dietitian",),
    ("POST", "/patients/accounts"): ("dietitian",),
    ("POST", "/nutrition/estimate"): ("dietitian",),
    ("GET", "/recipes"): ("dietitian", "admin"),
    ("GET", "/recipes/{recipe_id}"): ("dietitian", "admin"),
    ("POST", "/recipes"): ("admin",),
    ("PUT", "/recipes/{recipe_id}"): ("admin",),
}

PUBLIC = {
    ("POST", "/auth/register"),
    ("POST", "/auth/login"),
    ("POST", "/auth/invite/check"),
    ("POST", "/auth/invite/accept"),
    ("GET", "/health"),
    ("GET", "/health/db"),
}


class HandlerReached(Exception):
    """Raised by the mocked data connections, so an allowed request stops at its first query."""


def url_of(path: str) -> str:
    return path.replace("{patient_id}", SOME_ID).replace("{recipe_id}", SOME_ID)


def mock_connection(fetchone=None, execute_side_effect=None):
    connection = MagicMock()
    cursor = MagicMock()
    cursor.fetchone.return_value = fetchone
    cursor.fetchall.return_value = []
    cursor.execute.side_effect = execute_side_effect
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    return connection, cursor


class AccessTestCase(unittest.TestCase):

    def setUp(self):
        env = patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": SECRET})
        env.start()
        self.addCleanup(env.stop)
        self.db = {}
        for module in ("auth", "patients", "recipes", "invites", "main"):
            patcher = patch(f"{module}.connect", side_effect=HandlerReached(module))
            self.db[module] = patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.user_id = uuid4()

    def user_row(self, role="patient", **overrides):
        row = {
            "id": self.user_id, "full_name": "Synthetic User", "email": EMAIL, "role": role,
            "is_active": True, "patient_number": 1 if role == "patient" else None,
            "must_change_password": False,
        }
        row.update(overrides)
        return row

    def use_db(self, module, **kwargs):
        connection, cursor = mock_connection(**kwargs)
        self.db[module].side_effect = None
        self.db[module].return_value = connection
        return cursor

    def bearer(self, token=None):
        return {"Authorization": f"Bearer {token or create_access_token(self.user_id)}"}

    def call(self, method, path, headers=None, **kwargs):
        if method in ("POST", "PUT"):
            kwargs.setdefault("json", {})
        return self.client.request(method, url_of(path), headers=headers, **kwargs)

    def assert_no_data_access(self):
        for module in ("patients", "recipes", "invites"):
            self.db[module].assert_not_called()


class TokenTests(AccessTestCase):

    def claims(self, **overrides):
        now = datetime.now(timezone.utc)
        claims = {"sub": str(self.user_id), "iat": now, "exp": now + timedelta(minutes=30),
                  "iss": "nutrisolve", "aud": "nutrisolve-api"}
        claims.update(overrides)
        return claims

    def assert_unauthorized(self, response):
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers.get("www-authenticate"), "Bearer")

    def test_a01_missing_or_malformed_header_is_401(self):
        cases = {
            "no header": None,
            "basic scheme": {"Authorization": "Basic c3ludGhldGljOnN5bnRoZXRpYw=="},
            "empty bearer": {"Authorization": "Bearer "},
            "garbage bearer": {"Authorization": "Bearer not-a-token"},
            "token without scheme": {"Authorization": create_access_token(self.user_id)},
        }
        for name, headers in cases.items():
            with self.subTest(case=name):
                self.assert_unauthorized(self.client.get("/auth/me", headers=headers))
                self.db["auth"].assert_not_called()

    def test_a02_invalid_token_is_401(self):
        past = datetime.now(timezone.utc) - timedelta(hours=1)
        tokens = {
            "expired": jwt.encode(self.claims(iat=past, exp=past + timedelta(minutes=30)), SECRET, "HS256"),
            "wrong key": jwt.encode(self.claims(), OTHER_SECRET, "HS256"),
            "wrong issuer": jwt.encode(self.claims(iss="someone-else"), SECRET, "HS256"),
            "wrong audience": jwt.encode(self.claims(aud="another-api"), SECRET, "HS256"),
            "unsigned (alg=none)": jwt.encode(self.claims(), None, "none"),
            "sub is not a UUID": jwt.encode(self.claims(sub="not-a-uuid"), SECRET, "HS256"),
            "sub is a number": jwt.encode(self.claims(sub=12345), SECRET, "HS256"),
        }
        for claim in ("sub", "iat", "exp", "iss", "aud"):
            claims = self.claims()
            del claims[claim]
            tokens[f"missing {claim}"] = jwt.encode(claims, SECRET, "HS256")
        for name, token in tokens.items():
            with self.subTest(case=name):
                self.assert_unauthorized(self.client.get("/auth/me", headers=self.bearer(token)))
                self.db["auth"].assert_not_called()

    def test_a02_control_a_token_with_these_claims_is_accepted(self):
        self.use_db("auth", fetchone=self.user_row())
        token = jwt.encode(self.claims(), SECRET, "HS256")
        self.assertEqual(self.client.get("/auth/me", headers=self.bearer(token)).status_code, 200)

    def test_a03_valid_token_of_deactivated_or_deleted_user_is_401(self):
        for name, row in (("deactivated", self.user_row(is_active=False)), ("deleted", None)):
            with self.subTest(case=name):
                self.use_db("auth", fetchone=row)
                self.assert_unauthorized(self.client.get("/auth/me", headers=self.bearer()))

    def test_a04_role_comes_from_the_database_not_the_token(self):
        self.use_db("auth", fetchone=self.user_row("patient"))
        token = jwt.encode(self.claims(role="admin"), SECRET, "HS256")
        for method, path in (("POST", "/recipes"), ("PUT", "/recipes/{recipe_id}"), ("GET", "/recipes")):
            with self.subTest(route=f"{method} {path}"):
                self.assertEqual(self.call(method, path, headers=self.bearer(token)).status_code, 403)
        self.assert_no_data_access()


class LoginAndRegisterTests(AccessTestCase):

    def login(self, row):
        self.use_db("auth", fetchone=row)
        return self.client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})

    def test_a05_failed_logins_look_the_same(self):
        stored = {"id": self.user_id, "password_hash": hash_password(PASSWORD),
                  "is_active": True, "must_change_password": False}
        cases = {
            "unknown email": None,
            "wrong password": {**stored, "password_hash": hash_password("Different!Pass2")},
            "deactivated account": {**stored, "is_active": False},
        }
        seen = []
        for name, row in cases.items():
            with self.subTest(case=name):
                response = self.login(row)
                self.assertEqual(response.status_code, 401)
                self.assertNotIn("access_token", response.text)
                seen.append((response.json(), response.headers.get("www-authenticate")))
        self.assertEqual(len(seen), 3)
        self.assertTrue(all(item == seen[0] for item in seen), seen)

    def test_a06_login_returns_a_30_minute_token_and_no_password_data(self):
        response = self.login({"id": self.user_id, "password_hash": hash_password(PASSWORD),
                               "is_active": True, "must_change_password": False})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), {"access_token", "token_type", "must_change_password"})
        self.assertEqual(body["token_type"], "bearer")
        claims = jwt.decode(body["access_token"], SECRET, algorithms=["HS256"],
                            audience="nutrisolve-api", issuer="nutrisolve")
        self.assertEqual(set(claims), {"sub", "iat", "exp", "iss", "aud"})
        self.assertEqual(claims["sub"], str(self.user_id))
        self.assertEqual(claims["exp"] - claims["iat"], 30 * 60)

    def register_body(self, **overrides):
        return {"full_name": "Synthetic Person", "email": EMAIL, "password": PASSWORD, **overrides}

    def test_a07_duplicate_email_is_409(self):
        self.use_db("auth", execute_side_effect=UniqueViolation("duplicate"))
        response = self.client.post("/auth/register", json=self.register_body())
        self.assertEqual(response.status_code, 409)

    def test_a07_blank_name_and_client_chosen_fields_are_422(self):
        cases = {
            "blank name": {"full_name": "     "},
            "id": {"id": SOME_ID},
            "is_active": {"is_active": True},
            "role": {"role": "admin"},
        }
        for name, extra in cases.items():
            with self.subTest(case=name):
                response = self.client.post("/auth/register", json=self.register_body(**extra))
                self.assertEqual(response.status_code, 422)
                self.db["auth"].assert_not_called()

    def test_a08_own_account_shows_no_password_hash_or_active_flag(self):
        self.use_db("auth", fetchone=self.user_row(password_hash="synthetic-hash"))
        response = self.client.get("/auth/me", headers=self.bearer())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()),
                         {"id", "full_name", "email", "role", "patient_number", "must_change_password"})


class RouteAccessTests(AccessTestCase):

    def test_a09_every_protected_route_is_401_when_signed_out(self):
        for method, path in PROTECTED:
            with self.subTest(route=f"{method} {path}"):
                self.assertEqual(self.call(method, path).status_code, 401)
        self.db["auth"].assert_not_called()
        self.assert_no_data_access()

    def test_a10_each_role_reaches_only_its_own_routes(self):
        for role in EVERY_ROLE:
            self.use_db("auth", fetchone=self.user_row(role))
            headers = self.bearer()
            for (method, path), allowed in PROTECTED.items():
                with self.subTest(role=role, route=f"{method} {path}"):
                    for module in ("patients", "recipes", "invites"):
                        self.db[module].reset_mock()
                    response = self.call(method, path, headers=headers)
                    if role in allowed:
                        # Past authentication: 200, 422 for the empty body, or 500 at the mocked query.
                        self.assertNotIn(response.status_code, (401, 403))
                    else:
                        self.assertEqual(response.status_code, 403)
                        self.assert_no_data_access()

    def test_a11_password_change_blocks_every_other_protected_route(self):
        exempt = {("GET", "/auth/me"), ("POST", "/auth/change-password")}
        for role in ("patient", "dietitian", "admin"):
            self.use_db("auth", fetchone=self.user_row(role, must_change_password=True))
            headers = self.bearer()
            for method, path in PROTECTED:
                if (method, path) in exempt:
                    continue
                with self.subTest(role=role, route=f"{method} {path}"):
                    response = self.call(method, path, headers=headers)
                    self.assertEqual(response.status_code, 403)
                    self.assertIn("Password change required", response.json()["detail"])
        self.assert_no_data_access()

    def test_a12_no_unlisted_route_exists(self):
        # Reads the API schema, so a route hidden with include_in_schema=False would not be seen.
        found = {(method.upper(), path)
                 for path, operations in app.openapi()["paths"].items() for method in operations}
        self.assertEqual(found - PUBLIC, set(PROTECTED))
        self.assertEqual(PUBLIC - found, set())

    def test_a12_public_routes_need_no_token(self):
        for method, path in PUBLIC:
            with self.subTest(route=f"{method} {path}"):
                self.assertNotIn(self.call(method, path).status_code, (401, 403))


class OwnershipTests(AccessTestCase):

    def test_a13_patient_cannot_name_another_patient(self):
        self.use_db("auth", fetchone=self.user_row("patient"))
        profile = {"date_of_birth": "1990-05-01", "height_cm": 175, "weight_kg": 70,
                   "activity_level": "moderate", "dietary_goal": "general_health",
                   "allergies": "None", "medical_conditions": "None"}
        preferences = {"diet_type": None, "liked_foods": [], "disliked_foods": [], "daily_budget_pkr": None}
        cases = (("/patients/me", {**profile, "user_id": SOME_ID}),
                 ("/patients/me/preferences", {**preferences, "patient_id": SOME_ID}))
        for path, body in cases:
            with self.subTest(route=f"PUT {path}"):
                response = self.client.put(path, headers=self.bearer(), json=body)
                self.assertEqual(response.status_code, 422)
                self.db["patients"].assert_not_called()
        for path in ("/patients/me", "/patients/me/preferences"):
            with self.subTest(route=f"GET {path}"):
                cursor = self.use_db("patients", fetchone=None)
                self.client.get(path, headers=self.bearer(),
                                params={"user_id": SOME_ID, "patient_id": SOME_ID})
                self.assertEqual(cursor.execute.call_args.args[1], (self.user_id,))

    # A14: a mocked database cannot apply a filter, so these check that the query asks for one.
    # "u" and "p" are the aliases patients.py uses for the patient's row in auth_users.

    def assert_filters_out_deactivated_patients(self, path):
        self.use_db("auth", fetchone=self.user_row("dietitian"))
        cursor = self.use_db("patients", fetchone=None)
        self.client.get(url_of(path), headers=self.bearer())
        statements = " ".join(call.args[0] for call in cursor.execute.call_args_list)
        self.assertTrue(statements, "No query was run")
        self.assertTrue(re.search(r"\b[up]\.is_active\b", statements),
                        f"GET {path} does not check that the patient is active")

    def test_a14_control_roster_and_preferences_filter_deactivated_patients(self):
        for path in ("/patients/roster", "/patients/assigned/{patient_id}/preferences"):
            with self.subTest(route=path):
                self.assert_filters_out_deactivated_patients(path)

    def test_a14_assigned_list_filters_deactivated_patients(self):
        self.assert_filters_out_deactivated_patients("/patients/assigned")

    def test_a14_assigned_profile_filters_deactivated_patients(self):
        self.assert_filters_out_deactivated_patients("/patients/assigned/{patient_id}")


if __name__ == "__main__":
    unittest.main()
