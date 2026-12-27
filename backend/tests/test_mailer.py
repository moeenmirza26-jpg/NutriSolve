"""KAN-106: email sender tests. smtplib and the .env file are mocked, so no mail is sent (synthetic data only)."""
import os
import smtplib
import unittest
from unittest.mock import MagicMock, patch

from mailer import MailError, send_email, send_invite_email

GOOD_SETTINGS = {
    "SMTP_HOST": "smtp.example.test",
    "SMTP_PORT": "587",
    "SMTP_USERNAME": "sender@example.test",
    "SMTP_PASSWORD": "pw-do-not-leak-123",
    "APP_BASE_URL": "https://app.example.test",
}


class MailerTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, GOOD_SETTINGS)
        env.start()
        self.addCleanup(env.stop)
        # Ignore any real backend/.env so the tests see only the settings they set.
        dotenv = patch("mailer.dotenv_values", return_value={})
        dotenv.start()
        self.addCleanup(dotenv.stop)
        self.smtp_class = MagicMock()
        self.server = self.smtp_class.return_value.__enter__.return_value
        smtp = patch("mailer.smtplib.SMTP", self.smtp_class)
        smtp.start()
        self.addCleanup(smtp.stop)

    def test_starttls_happens_before_login(self):
        send_email("patient@example.test", "Hello", "Body text")

        self.smtp_class.assert_called_once_with("smtp.example.test", 587, timeout=10)
        call_names = [name for name, _args, _kwargs in self.server.mock_calls]
        self.assertLess(call_names.index("starttls"), call_names.index("login"))
        self.assertLess(call_names.index("login"), call_names.index("send_message"))
        self.server.login.assert_called_once_with("sender@example.test", "pw-do-not-leak-123")

    def test_missing_setting_is_named_and_its_value_is_not_shown(self):
        del os.environ["SMTP_PASSWORD"]

        with self.assertRaises(MailError) as caught:
            send_email("patient@example.test", "Hello", "Body text")

        self.assertIn("SMTP_PASSWORD", str(caught.exception))
        self.assertNotIn("sender@example.test", str(caught.exception))
        self.smtp_class.assert_not_called()

    def test_smtp_error_becomes_mail_error_without_the_password(self):
        self.server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"5.7.8 bad credentials")

        with self.assertLogs("mailer", level="ERROR") as logs:
            with self.assertRaises(MailError) as caught:
                send_email("patient@example.test", "Hello", "Body text")

        self.assertIn("SMTPAuthenticationError", str(caught.exception))
        self.assertNotIn("pw-do-not-leak-123", str(caught.exception))
        self.assertNotIn("patient@example.test", str(caught.exception))
        logged = "\n".join(logs.output)
        self.assertIn("SMTPAuthenticationError", logged)
        self.assertNotIn("pw-do-not-leak-123", logged)
        self.assertNotIn("patient@example.test", logged)

    def test_invite_email_has_link_and_expiry_and_no_health_information(self):
        with patch("mailer.send_email") as send:
            send_invite_email("patient@example.test", "Sample Patient", "Sample Dietitian", "https://app.example.test/invite/abc")

        to, subject, body = send.call_args.args
        self.assertEqual(to, "patient@example.test")
        self.assertIn("https://app.example.test/invite/abc", body)
        self.assertIn("lasts 48 hours", body)
        self.assertIn("Sample Dietitian", body)
        self.assertNotIn("allerg", body.lower())
        self.assertNotIn("condition", body.lower())


if __name__ == "__main__":
    unittest.main()
