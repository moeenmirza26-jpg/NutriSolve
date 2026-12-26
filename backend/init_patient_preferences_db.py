"""Apply patient_preferences_schema.sql: food preferences and daily budget (KAN-92).

Run after init_patient_conditions_db.py. Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('patient_preferences_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Patient food preferences table ready. Existing data was preserved.')


if __name__ == '__main__':
    main()
