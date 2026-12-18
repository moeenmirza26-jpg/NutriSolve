"""Local unit tests; no real patient data and no database modification."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth import RegisterPayload, _passwords, create_access_token, decode_access_token
from jwt.exceptions import ExpiredSignatureError, InvalidSignatureError
from pydantic import ValidationError

TEST_SECRET = "development-only-test-secret-not-for-deployment-123456789"


class AuthenticationCoreTests(unittest.TestCase):
    def test_registration_has_no_user_selected_role(self):
        with self.assertRaises(ValidationError):
            RegisterPayload(
                full_name="Synthetic Patient",
                email="example.patient@example.test",
                password="a-secure-test-password-123",
                role="admin",  # Extra field rejected; cannot assign privilege.
            )

    def test_password_hashes_are_not_plaintext(self):
        original = "a-secure-test-password-123"
        stored = _passwords.hash(original)
        self.assertNotEqual(original, stored)
        self.assertTrue(_passwords.verify(original, stored))
        self.assertFalse(_passwords.verify("wrong password", stored))

    def test_token_round_trip(self):
        user_id = uuid4()
        with patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": TEST_SECRET}):
            token = create_access_token(user_id)
            self.assertEqual(decode_access_token(token), user_id)

    def test_expired_token_is_rejected(self):
        user_id = uuid4()
        with patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": TEST_SECRET}):
            token = create_access_token(user_id, datetime.now(timezone.utc)-timedelta(hours=1))
            with self.assertRaises(ExpiredSignatureError):
                decode_access_token(token)

    def test_tampered_token_is_rejected(self):
        with patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": TEST_SECRET}):
            token = create_access_token(uuid4())
            header, payload, signature = token.split(".")
            # Change signature deterministically without altering JWT shape.
            alternative = ("a" if signature[0] != "a" else "b")
            tampered = f"{header}.{payload}.{alternative}{signature[1:]}"
            with self.assertRaises(InvalidSignatureError):
                decode_access_token(tampered)


if __name__ == "__main__":
    unittest.main()
