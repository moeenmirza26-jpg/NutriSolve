"""Local-only operator CLI for synthetic dietitian-patient assignments.

No public HTTP assignment endpoint is provided. Both accounts must exist and
be active. Only use synthetic records; this is not a real clinical workflow.
"""
import argparse
from psycopg.rows import dict_row
from database import connect


def main():
    parser = argparse.ArgumentParser(description='Assign synthetic patient to a dietitian for local PB-035 testing.')
    parser.add_argument('--dietitian-email', required=True)
    parser.add_argument('--patient-email', required=True)
    parser.add_argument('--confirm', required=True, choices=['ASSIGN'])
    args = parser.parse_args()
    d_email, p_email = args.dietitian_email.strip().lower(), args.patient_email.strip().lower()
    if d_email == p_email or '@' not in d_email or '@' not in p_email:
        parser.error('Provide two distinct, valid synthetic test emails.')
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('SELECT id, email, role, is_active FROM auth_users WHERE LOWER(email) IN (%s,%s) FOR UPDATE', (d_email, p_email))
            accounts = {row['email'].lower(): row for row in cur.fetchall()}
            dietitian, patient = accounts.get(d_email), accounts.get(p_email)
            if not dietitian or not patient:
                raise SystemExit('Both synthetic accounts must already exist.')
            if not (dietitian['is_active'] and patient['is_active']):
                raise SystemExit('Both accounts must be active.')
            if dietitian['role'] != 'dietitian' or patient['role'] != 'patient':
                raise SystemExit('Role mismatch. Expected dietitian and patient accounts.')
            cur.execute('SELECT 1 FROM patient_profiles WHERE user_id=%s', (patient['id'],))
            if cur.fetchone() is None:
                raise SystemExit('Patient must save a profile first (PUT /patients/me).')
            cur.execute('''INSERT INTO dietitian_patient_assignments (dietitian_id,patient_id)
                           VALUES (%s,%s) ON CONFLICT DO NOTHING''', (dietitian['id'], patient['id']))
    print('Synthetic patient assignment is ready. Refresh the dietitian dashboard.')


if __name__ == '__main__':
    main()
