"""Send one short test email to check the SMTP settings in backend/.env.

Run from the backend folder: python send_test_email.py
"""
from mailer import MailError, send_email


def main() -> None:
    address = input("Send the test email to: ").strip()
    if not address:
        print("No address entered. Nothing was sent.")
        return
    try:
        send_email(address, "NutriSolve test email", "This is a test email from NutriSolve. No action is needed.\n")
    except MailError as error:
        print(f"Could not send the test email: {error}")
        return
    print("Test email sent. Check the inbox and the spam folder.")


if __name__ == '__main__':
    main()
