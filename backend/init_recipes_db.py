"""Apply recipes_schema.sql: recipes and their ingredients (KAN-96).

Run after init_patient_preferences_db.py. Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('recipes_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Recipe tables ready. Existing data was preserved.')


if __name__ == '__main__':
    main()
