"""Add evidence storage without changing or backfilling historical reports."""
from backend.app.db.database import engine
from backend.app.db.models import InvestigationEvidence

if __name__ == "__main__":
    InvestigationEvidence.__table__.create(engine, checkfirst=True)
    print("Investigation evidence storage is ready.")
