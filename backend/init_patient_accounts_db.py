"""Apply patient_accounts_schema.sql: patient numbers and forced password change.

Run after init_auth_db.py and init_patient_db.py, with no public sign-ups in progress.
Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_accounts_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient account schema ready. Existing accounts and patient numbers were preserved.')


if __name__ == '__main__':
    main()
