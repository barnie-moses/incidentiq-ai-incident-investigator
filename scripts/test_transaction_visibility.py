
from sqlalchemy import text
from backend.app.db.database import engine


def test_transaction_visibility():
    with engine.connect() as session_a:
        with engine.connect() as session_b:

            # Create a temporary test table in session B
            session_b.execute(
                text("""
                    CREATE TEMP TABLE visibility_test (
                        id INTEGER PRIMARY KEY,
                        message TEXT
                    )
                """)
            )

            session_b.execute(
                text("""
                    INSERT INTO visibility_test (id, message)
                    VALUES (1, 'original')
                """)
            )

            session_b.commit()

            # Use a regular query to start Session A's transaction
            session_a.execute(text("SELECT 1"))

            # Session B modifies its temporary table
            session_b.execute(
                text("""
                    UPDATE visibility_test
                    SET message = 'modified'
                    WHERE id = 1
                """)
            )

            session_b.commit()

            # Session B can see its own update
            result = session_b.execute(
                text("SELECT message FROM visibility_test WHERE id = 1")
            ).scalar_one()

            print("Session B sees:", result)

            session_a.rollback()
            session_b.rollback()


if __name__ == "__main__":
    test_transaction_visibility()
