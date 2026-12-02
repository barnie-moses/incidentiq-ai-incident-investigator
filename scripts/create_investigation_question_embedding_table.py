
from backend.app.db.database import engine
from backend.app.db.models import InvestigationQuestionEmbedding


def main():
    """
    Create the investigation question embeddings table
    without modifying existing database tables.
    """

    InvestigationQuestionEmbedding.__table__.create(
        bind=engine,
        checkfirst=True
    )

    print(
        "Table created or already exists:",
        InvestigationQuestionEmbedding.__tablename__
    )


if __name__ == "__main__":
    main()
