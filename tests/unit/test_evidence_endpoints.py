import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import TimeoutError
from backend.app.api.v1 import evidence, configuration
from backend.app.db.models import Investigation, InvestigationEvidence, LogRecord
from backend.app.services.investigation_history_service import save_investigation


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        for table in (Investigation, LogRecord, InvestigationEvidence):
            table.__table__.create(self.engine)
        app = FastAPI()
        app.include_router(evidence.router, prefix='/api/v1')
        app.include_router(configuration.router, prefix='/api/v1')
        self.client = TestClient(app)
        self.patch = patch.object(evidence, 'engine', self.engine)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.engine.dispose()

    def test_snapshot_survives_source_change_and_refresh(self):
        with Session(self.engine) as db:
            db.add(LogRecord(id=1, dataset='Apache', message='<error> timeout', raw_log='original raw', source_file='test.log', line_number=4))
            db.commit()
            row = {'log_id': 1, 'dataset': 'Apache', 'message': '<error> timeout', 'timestamp': datetime(2026, 1, 1, tzinfo=timezone.utc)}
            saved = save_investigation(db, {'question': 'Why timeout?', 'dataset': 'Apache', 'relevant_logs': [row], 'context_logs': [row]})
            identifier = saved.id
            db.commit()
            db.get(LogRecord, 1).message = 'changed'
            db.commit()
        response = self.client.get(f'/api/v1/investigations/{identifier}/evidence')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'available')
        self.assertEqual(data['relevant_logs'][0]['message'], '<error> timeout')
        self.assertEqual(data['context_logs'][0]['source_file'], 'test.log')
        self.assertEqual(data['relevant_logs'][0]['raw_log'], 'original raw')
        self.assertEqual(data['relevant_logs'][0]['timestamp'], '2026-01-01T00:00:00+00:00')

    def test_legacy_empty_missing_and_validation(self):
        with Session(self.engine) as db:
            old = Investigation(question='Old question', normalized_question='old question', dataset='Apache')
            db.add(old)
            db.flush()
            old_id = old.id
            new = save_investigation(db, {'question': 'New question', 'dataset': 'Apache'})
            new_id = new.id
            db.commit()
        self.assertEqual(self.client.get(f'/api/v1/investigations/{old_id}/evidence').json()['status'], 'not_recorded')
        self.assertEqual(self.client.get(f'/api/v1/investigations/{new_id}/evidence').json()['status'], 'available')
        self.assertEqual(self.client.get('/api/v1/investigations/999/evidence').status_code, 404)
        self.assertEqual(self.client.get('/api/v1/investigations/0/evidence').status_code, 422)
        with patch.object(evidence, 'Session', side_effect=TimeoutError('busy')):
            self.assertEqual(self.client.get('/api/v1/investigations/1/evidence').status_code, 503)

    def test_rollback_is_atomic(self):
        with Session(self.engine) as db:
            saved = save_investigation(db, {'question': 'Rollback question', 'dataset': 'Apache'})
            identifier = saved.id
            db.rollback()
            self.assertIsNone(db.get(Investigation, identifier))
            self.assertIsNone(db.get(InvestigationEvidence, identifier))

    def test_configuration_allowlist(self):
        response = self.client.get('/api/v1/configuration')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {'model', 'retrieval_method', 'top_k', 'candidate_k', 'context_window'})
        self.assertEqual(response.json()['top_k'], configuration.TOP_K)
        self.assertEqual(response.json()['model'], configuration.settings.LLM_MODEL)
