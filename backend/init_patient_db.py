"""Initialize additive patient tables; run after init_auth_db.py.

Uses the existing DATABASE_URL through database.connect().
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient schema ready. Existing accounts and profiles were preserved.')


if __name__ == '__main__':
    main()
