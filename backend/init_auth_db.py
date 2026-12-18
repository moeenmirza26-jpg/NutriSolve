"""Initialize auth tables without touching unrelated NutriSolve tables."""
from pathlib import Path
from database import connect


def main() -> None:
    schema = Path(__file__).with_name("auth_schema.sql").read_text(encoding="utf-8")
    with connect() as connection:
        for statement in schema.split(";"):
            if statement.strip():
                connection.execute(statement)
    print("Authentication schema ready. No accounts were created.")


if __name__ == "__main__":
    main()
