"""Apply patient_invites_schema.sql: the table that holds patient sign-in invites.

Run after init_auth_db.py and init_patient_accounts_db.py, because it references auth_users.
Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_invites_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient invite table ready. Existing data was preserved.')


if __name__ == '__main__':
    main()
