"""Apply patient_conditions_schema.sql: allergen and condition code lists on patient profiles (KAN-88).

Run after init_patient_db.py. Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_conditions_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient allergen and condition lists ready. Existing profiles were preserved.')


if __name__ == '__main__':
    main()
