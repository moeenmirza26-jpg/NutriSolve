"""Command-line persistence check using synthetic data only."""
import argparse

from database import connect


def create_sample() -> int:
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS demo_patient_profiles (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                display_name text NOT NULL,
                age smallint NOT NULL CHECK (age BETWEEN 0 AND 130)
            )
        """)
        record = conn.execute(
            "INSERT INTO demo_patient_profiles (display_name, age) VALUES (%s, %s) RETURNING id",
            ("Synthetic Demo Profile", 21),
        ).fetchone()
    assert record is not None
    return record[0]


def read_sample(profile_id: int):
    with connect() as conn:
        return conn.execute(
            "SELECT id, display_name, age FROM demo_patient_profiles WHERE id = %s",
            (profile_id,),
        ).fetchone()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", type=int, nargs="?", help="Existing demo ID; omit to create one.")
    args = parser.parse_args()
    if args.id is None:
        print(create_sample())
    else:
        result = read_sample(args.id)
        if result is None:
            parser.exit(1, "Demo profile not found.\n")
        print(f"{result[0]}: {result[1]}, age {result[2]}")
