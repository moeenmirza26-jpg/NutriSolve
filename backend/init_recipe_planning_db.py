"""Apply recipe_planning_schema.sql: meal type, diet type and cost on recipes (KAN-117).

Run after init_recipes_db.py. Take a database backup first. The script is repeatable.
"""
from pathlib import Path
from database import connect


def main() -> None:
    sql = Path(__file__).with_name('recipe_planning_schema.sql').read_text(encoding='utf-8')
    with connect() as conn:
        conn.execute(sql)
    print('Recipe planning fields ready. Existing recipes were preserved.')


if __name__ == '__main__':
    main()
