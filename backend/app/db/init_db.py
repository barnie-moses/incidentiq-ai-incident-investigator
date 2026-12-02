from backend.app.db.database import engine
from backend.app.db.models import Base, LogRecord,  LogEmbedding


def init_db():
    Base.metadata.create_all(bind=engine)
    print("Database tables initialized successfully.")


if __name__ == "__main__":
    init_db()