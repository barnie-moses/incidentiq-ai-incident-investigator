"""Exercise the real router with the LLM service isolated from read-only tests."""
import importlib
import sys
import unittest
from types import ModuleType
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import TimeoutError


class HistoryEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stub = ModuleType('backend.app.services.investigation_service')
        stub.run_investigation = lambda **kwargs: None
        with patch.dict(sys.modules, {'backend.app.services.investigation_service': stub}):
            cls.routes = importlib.import_module('backend.app.api.v1.investigations')
        app = FastAPI()
        app.include_router(cls.routes.router, prefix='/api/v1')
        cls.client = TestClient(app)

    def test_empty_and_forwarded_filters(self):
        with patch.object(self.routes, 'Session'), patch.object(
            self.routes, 'list_investigations', return_value=([], 0)
        ) as listing:
            response = self.client.get('/api/v1/investigations', params={
                'page': 2, 'page_size': 5, 'dataset': 'Apache',
                'status': 'grounded', 'search': 'timeout',
                'sort_by': 'question', 'order': 'asc',
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'records': [], 'total': 0, 'page': 2, 'page_size': 5})
        self.assertEqual(listing.call_args.kwargs['search'], 'timeout')
        self.assertEqual(listing.call_args.kwargs['status'], 'grounded')

    def test_validation(self):
        for params in ({'page': 0}, {'page_size': 101}, {'status': 'invalid'},
                       {'sort_by': 'final_report'}, {'order': 'invalid'}, {'search': 'x' * 501}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get('/api/v1/investigations', params=params).status_code, 422)

    def test_database_unavailable(self):
        with patch.object(self.routes, 'Session', side_effect=TimeoutError('busy')):
            response = self.client.get('/api/v1/investigations')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers['retry-after'], '5')


if __name__ == '__main__':
    unittest.main()
