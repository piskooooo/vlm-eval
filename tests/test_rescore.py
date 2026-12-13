import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from vlm_eval.__main__ import main
from vlm_eval.dataset import load_dataset
from vlm_eval.runner import run


class OfflineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree('examples/shapes', root / 'shapes')
        self.dataset = root / 'shapes/dataset.json'
        self.source = root / 'source.json'
        self.out = root / 'out.json'
        self.data = json.loads(self.dataset.read_text())
        self.data['items'][0]['images'].append('002.png')
        self.dataset.write_text(json.dumps(self.data))
        answers = iter(['{"color":"cyan"}', 'bad', OSError()])

        class Fixture:
            metadata = {'interface': 'fixture'}

            def generate(self, prompt, images):
                value = next(answers)
                if isinstance(value, Exception):
                    raise value
                return {'message': {'content': value}}

        self.report = run(load_dataset(self.dataset), Fixture())

    def invoke(self):
        self.source.write_text(json.dumps(self.report))
        self.dataset.write_text(json.dumps(self.data))
        with patch('socket.socket', side_effect=AssertionError), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(['rescore', str(self.dataset), str(self.source), '--out', str(self.out)])

    def test_corrected_labels_and_failed_requests(self):
        self.data['version'] = '2'
        self.data['items'][0]['truth']['color']['value'] = 'CYAN'
        for item in self.data['items']:
            item['truth']['shape'] = {'state': 'unknown'}
        self.data['items'].reverse()
        self.report['summary'] = {}
        self.assertEqual(self.invoke(), 1)
        result = json.loads(self.out.read_text())
        self.assertEqual(result['source_sha256'], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(result['summary']['color'], {'pass': 1, 'fail': 2, 'skip': 0, 'rate': 1/3})
        self.assertIsNone(result['summary']['shape']['rate'])
        self.assertEqual([r['scores']['color']['outcome'] for r in result['rows']],
                         ['request_error', 'invalid_response', 'exact'])
        self.assertNotIn('raw', result['rows'][0])
        original = self.out.read_bytes()
        self.assertEqual(self.invoke(), 2)
        self.assertEqual(self.out.read_bytes(), original)

    def test_reject_mismatches_before_writing(self):
        rows = self.report['rows']
        for change in [
            lambda: rows[1].update(id='001'),
            lambda: rows.pop(),
            lambda: rows[0]['truth']['color'].update(value='forged'),
            lambda: self.report['dataset'].update(manifest_sha256='bad'),
            lambda: rows[0]['images'].reverse(),
            lambda: rows[0].update(status='other'),
            lambda: rows[0].update(prediction={'color': False}),
            lambda: self.report.update(schema_version=True),
            lambda: self.report.update(prompt='different'),
            lambda: self.data.update(dataset_id='different'),
            lambda: self.data['items'][0]['truth'].pop('shape'),
            lambda: (self.dataset.parent / '001.png').write_bytes(
                (self.dataset.parent / '002.png').read_bytes()),
        ]:
            with self.subTest(change=change):
                saved = json.dumps([self.report, self.data])
                change()
                self.assertEqual(self.invoke(), 2)
                self.assertFalse(self.out.exists())
                self.report, self.data = json.loads(saved)
                rows = self.report['rows']

    def test_published_example(self):
        self.dataset.write_bytes(Path('examples/shapes/dataset.json').read_bytes())
        self.data = json.loads(self.dataset.read_text())
        self.report = json.loads(Path('docs/reports/shapes-openai-2026-10-30.json').read_text())
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(json.loads(self.out.read_text())['summary'], self.report['summary'])
