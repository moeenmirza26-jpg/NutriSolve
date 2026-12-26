import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import app
from auth import _passwords

class AuthValidationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.payload = dict(full_name='Synthetic Patient', email='patient@example.com')

    def test_registration_passwords(self):
        for password, valid in [('Abcdefg!', True), ('LongerPassword!', True), ('Abcdef!', False), ('abcdefg!', False), ('Abcdefgh', False), ('Abcdefg ', False)]:
            with self.subTest(password=password), patch('auth.connect') as connect:
                cursor = connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
                cursor.fetchone.return_value = dict(id=uuid4(), role='patient', **self.payload)
                response = self.client.post('/auth/register', json=dict(self.payload, password=password))
                self.assertEqual(response.status_code, 201 if valid else 422)
                if not valid: connect.assert_not_called()

    def test_uppercase_email(self):
        for route in ('register', 'login'):
            for email in ('Patient@example.com', 'patient@Example.com'):
                with self.subTest(route=route, email=email), patch('auth.connect') as connect:
                    payload = dict(email=email, password='Abcdefg!')
                    if route == 'register': payload['full_name'] = 'Synthetic Patient'
                    response = self.client.post('/auth/'+route, json=payload)
                    self.assertEqual(response.status_code, 422)
                    self.assertIn('Use lowercase letters in your email address.', response.json()['detail'][0]['msg'])
                    connect.assert_not_called()

    def test_invalid_signin_email(self):
        with patch('auth.connect') as connect:
            response = self.client.post('/auth/login', json=dict(email='invalid', password='oldpassword'))
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()['detail'][0]['loc'][-1], 'email')
            connect.assert_not_called()

    def test_legacy_hash_and_wrong_credentials(self):
        with patch('auth.connect') as connect, patch.dict(os.environ, {'NUTRISOLVE_JWT_SECRET':'synthetic-test-secret-only-1234567890'}):
            cursor = connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = dict(id=uuid4(), is_active=True, must_change_password=False, password_hash=_passwords.hash('oldpassword'))
            for password, status in [('oldpassword', 200), ('wrong', 401)]:
                response = self.client.post('/auth/login', json=dict(email='patient@example.com', password=password))
                self.assertEqual(response.status_code, status)
