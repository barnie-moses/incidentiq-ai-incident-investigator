from sqlalchemy import inspect

from backend.app.db.database import engine
from backend.app.db.models import Investigation


def create_investigations_table():

    inspector = inspect(engine)

    # Check whether the table already exists
    if inspector.has_table(Investigation.__tablename__):
        print("Investigations table already exists.")
        return

    # Create only the investigations table
    Investigation.__table__.create(bind=engine)

    print("Investigations table created successfully!")


if __name__ == "__main__":
    create_investigations_table()