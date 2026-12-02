
from uuid import uuid4

from sqlalchemy import text
from backend.app.db.database import engine


def test_committed_row_visibility():
    table_name = f"visibility_test_{uuid4().hex[:12]}"

    # Create a uniquely named test table.
    with engine.begin() as setup:
        setup.execute(
            text(
                f"CREATE TABLE {table_name} "
                "(id INTEGER PRIMARY KEY, message TEXT)"
            )
        )
        setup.execute(
            text(
                f"INSERT INTO {table_name} (id, message) "
                "VALUES (1, 'original')"
            )
        )

    try:
        with engine.connect() as session_a:
            with engine.connect() as session_b:

                # Session A reads the original row.
                before = session_a.execute(
                    text(
                        f"SELECT message FROM {table_name} WHERE id = 1"
                    )
                ).scalar_one()

                # Session B updates and commits the row.
                session_b.execute(
                    text(
                        f"UPDATE {table_name} "
                        "SET message = 'modified' WHERE id = 1"
                    )
                )
                session_b.commit()

                # Session A reads again in the same transaction.
                after = session_a.execute(
                    text(
                        f"SELECT message FROM {table_name} WHERE id = 1"
                    )
                ).scalar_one()

                print("Session A before:", before)
                print("Session A after:", after)
                print("Committed change visible:", after == "modified")

                session_a.rollback()

    finally:
        # Remove the test table even if the test fails.
        with engine.begin() as cleanup:
            cleanup.execute(
                text(f"DROP TABLE IF EXISTS {table_name}")
            )


if __name__ == "__main__":
    test_committed_row_visibility()
