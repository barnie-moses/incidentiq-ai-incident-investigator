
from sqlalchemy import create_engine

from backend.app.core.config import settings


# Read database connection URL from centralized settings.
DATABASE_URL = settings.DATABASE_URL


# Create the SQLAlchemy engine.
engine = create_engine(
    DATABASE_URL,

    # Number of persistent connections in the pool.
    pool_size=5,

    # Additional temporary connections when needed.
    max_overflow=10,

    # Maximum seconds to wait for a free connection.
    pool_timeout=30,

    # Check connections before reusing them.
    pool_pre_ping=True,

    # Recycle connections older than 30 minutes.
    pool_recycle=1800,
)
