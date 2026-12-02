from datetime import datetime, timezone

import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.db.models import Investigation
from backend.app.services.investigation_history_service import list_investigations


def db():
    engine = create_engine('sqlite://')
    Investigation.__table__.create(engine)
    with Session(engine) as session:
        for question, dataset, verdict in [
            ('Timeout 100% resolved', 'Apache', 'grounded'),
            ('Timeout on worker', 'Apache', 'not_grounded'),
            ('Session expired', 'Zookeeper', 'partially_grounded'),
            ('Unknown cause', 'Apache', None),
        ]:
            session.add(Investigation(
                question=question, normalized_question=question.lower(),
                dataset=dataset, grounding_verdict=verdict,
                is_grounded=verdict == 'grounded',
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            ))
        session.commit()
        yield session
    engine.dispose()


def test_pagination_and_stable_sort(db):
    first, total = list_investigations(db, page_size=2)
    second, _ = list_investigations(db, page=2, page_size=2)
    assert total == 4
    assert [r['investigation_id'] for r in first + second] == [4, 3, 2, 1]
    assert 'final_report' not in first[0]
    assert first[0]['created_at'] is not None
    assert list_investigations(db, page=3, page_size=2) == ([], 4)


def test_combined_filters_and_literal_search(db):
    rows, total = list_investigations(db, dataset='Apache', status='grounded', search='TIMEOUT')
    assert total == 1 and rows[0]['investigation_id'] == 1
    assert list_investigations(db, search='%')[1] == 1
    assert list_investigations(db, search='_')[1] == 0
    assert list_investigations(db, search='zookeeper')[1] == 1
    assert list_investigations(db, status='unknown')[0][0]['investigation_id'] == 4
    assert list_investigations(db, status='partially_grounded')[1] == 1
    assert list_investigations(db, dataset='missing') == ([], 0)


def test_sort_and_empty_table(db):
    rows, _ = list_investigations(db, sort_by='question', order='asc')
    assert [r['question'] for r in rows] == sorted(r['question'] for r in rows)
    db.query(Investigation).delete()
    assert list_investigations(db) == ([], 0)


class HistoryServiceTests(unittest.TestCase):
    def test_queries(self):
        for check in (test_pagination_and_stable_sort, test_combined_filters_and_literal_search, test_sort_and_empty_table):
            with self.subTest(check=check.__name__):
                fixture = db()
                session = next(fixture)
                try:
                    check(session)
                finally:
                    fixture.close()


if __name__ == '__main__':
    unittest.main()
