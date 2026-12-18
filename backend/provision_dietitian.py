"""Local-only operator CLI: promote a synthetic, existing account to dietitian.

Run from NutriSolve project root with backend/.venv/Scripts/python.exe.
This script does not expose a public HTTP endpoint and never reads a password.
"""
import argparse
from psycopg.rows import dict_row
from database import connect


def main():
    parser = argparse.ArgumentParser(description='Promote an EXISTING synthetic account to dietitian (local-only).')
    parser.add_argument('--email', required=True, help='Exact account email (synthetic test account only)')
    parser.add_argument('--confirm', required=True, choices=['PROMOTE'], help='Explicit confirmation')
    args = parser.parse_args()
    email = args.email.strip().lower()
    if not email or '@' not in email:
        parser.error('Provide a valid synthetic test account email.')
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('SELECT id, email, role, is_active FROM auth_users WHERE LOWER(email) = %s FOR UPDATE', (email,))
            account = cur.fetchone()
            if account is None:
                raise SystemExit('Account not found. Register a synthetic account through /auth/register first.')
            if not account['is_active']:
                raise SystemExit('Refusing to promote an inactive account.')
            if account['role'] == 'dietitian':
                print('Account already has dietitian role. No changes made.')
                return
            if account['role'] != 'patient':
                raise SystemExit('Refusing to change an admin or unexpected role.')
            cur.execute('SELECT 1 FROM patient_profiles WHERE user_id=%s', (account['id'],))
            if cur.fetchone() is not None:
                raise SystemExit('Refusing to promote an account that owns a patient profile. Use a separate synthetic test account.')
            cur.execute("UPDATE auth_users SET role='dietitian' WHERE id=%s", (account['id'],))
    print('Dietitian role assigned to specified synthetic account. Log out and log in again.')


if __name__ == '__main__':
    main()
