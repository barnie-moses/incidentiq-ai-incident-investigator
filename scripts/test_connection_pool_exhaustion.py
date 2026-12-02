
import threading

from sqlalchemy import create_engine, text
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from backend.app.db.database import DATABASE_URL


def test_connection_pool_exhaustion():
    test_engine = create_engine(
        DATABASE_URL,
        pool_size=2,
        max_overflow=0,
        pool_timeout=1,
        pool_pre_ping=True,
    )

    results = {}
    errors = []
    connections_ready = threading.Event()
    release_connections = threading.Event()

    def hold_connections():
        try:
            with test_engine.connect() as connection_a:
                with test_engine.connect() as connection_b:
                    connection_a.execute(text("SELECT 1"))
                    connection_b.execute(text("SELECT 1"))

                    results["connections_held"] = 2
                    connections_ready.set()

                    if not release_connections.wait(timeout=10):
                        raise TimeoutError(
                            "Timed out waiting to release connections"
                        )

        except Exception as error:
            errors.append(error)
            connections_ready.set()

    thread = threading.Thread(target=hold_connections)
    thread.start()

    try:
        assert connections_ready.wait(timeout=10)
        assert not errors
        assert results["connections_held"] == 2

        # Both available connections are occupied.
        try:
            with test_engine.connect():
                results["unexpected_connection"] = True

        except SQLAlchemyTimeoutError:
            results["pool_timeout"] = True

        assert results.get("pool_timeout") is True
        assert results.get("unexpected_connection") is not True

    finally:
        release_connections.set()
        thread.join(timeout=15)

    try:
        assert not thread.is_alive()
        assert not errors, f"Worker errors: {errors}"

        # Connections should be available again.
        with test_engine.connect() as connection:
            results["recovered"] = (
                connection.execute(text("SELECT 1")).scalar_one()
                == 1
            )

        assert results["recovered"] is True

        print("Connections held:", results["connections_held"])
        print("Pool timeout triggered:", results["pool_timeout"])
        print("Pool recovered:", results["recovered"])
        print("\nConnection pool exhaustion test passed!")

    finally:
        test_engine.dispose()


if __name__ == "__main__":
    test_connection_pool_exhaustion()
