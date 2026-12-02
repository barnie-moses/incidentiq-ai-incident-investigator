"""Contract and diagram checks without PostgreSQL, model downloads, or Gemini."""
from pathlib import Path
import unittest
from xml.etree import ElementTree

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.api.v1.architecture import router
from backend.app.content.architecture import ARCHITECTURE
from backend.app.schemas.architecture import ArchitectureResponse
from backend.app.services.architecture_service import render_workflow_svg


class ArchitectureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router, prefix='/api/v1')
        cls.client = TestClient(app)

    def test_contract_and_repository_references(self):
        response = self.client.get('/api/v1/architecture/decisions')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        ArchitectureResponse.model_validate(data)
        self.assertEqual(data['kind'], 'reviewed_documentation')
        self.assertEqual(data['dataset']['url'], 'https://github.com/logpai/loghub')
        self.assertGreaterEqual(len(data['sections']), 7)
        root = Path(__file__).resolve().parents[2]

        def check(value):
            if isinstance(value, dict):
                if 'path' in value:
                    path = (root / value['path']).resolve()
                    self.assertTrue(path.is_relative_to(root))
                    self.assertTrue(path.is_file(), value['path'])
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
        check(data)

    def test_image_matches_contract(self):
        data = self.client.get('/api/v1/architecture/decisions').json()
        response = self.client.get(data['workflow']['image_url'])
        self.assertEqual(response.status_code, 200)
        self.assertIn('image/svg+xml', response.headers['content-type'])
        svg = ElementTree.fromstring(response.content)
        ns = {'s': 'http://www.w3.org/2000/svg'}
        texts = [node.text for node in svg.findall('.//s:text', ns)]
        for node in data['workflow']['nodes']:
            self.assertIn(node['label'], texts)
        self.assertEqual(svg.find('s:desc', ns).text, data['workflow']['alt_text'])

    def test_invalid_graph_references_and_duplicate_ids_rejected(self):
        data = ARCHITECTURE.model_dump()
        data['workflow']['edges'][0]['target'] = 'missing'
        with self.assertRaises(ValidationError):
            ArchitectureResponse.model_validate(data)
        data = ARCHITECTURE.model_dump()
        data['sections'].append(data['sections'][0])
        with self.assertRaises(ValidationError):
            ArchitectureResponse.model_validate(data)

    def test_svg_escapes_text(self):
        workflow = ARCHITECTURE.workflow.model_copy(deep=True)
        workflow.nodes[0].label = '<script>alert("x")</script>'
        svg = ElementTree.fromstring(render_workflow_svg(workflow))
        self.assertFalse(any(e.tag.endswith('script') for e in svg.iter()))


if __name__ == '__main__':
    unittest.main()
