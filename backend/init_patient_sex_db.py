"""Apply patient_sex_schema.sql: the sex used by the energy equation, on patient profiles.

Run after init_patient_db.py. Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_sex_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient sex column ready. Existing profiles were preserved.')


if __name__ == '__main__':
    main()
