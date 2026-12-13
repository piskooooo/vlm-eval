import contextlib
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


class Fixture:
    def __init__(self, model, answers):
        self.metadata = {'interface': 'fixture', 'model': model, 'settings': {'seed': 0}}
        self.answers = iter(answers)

    def generate(self, prompt, images):
        answer = next(self.answers)
        if answer is None:
            raise OSError
        return {'message': {'content': answer}}


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'comparison.json'
        self.path = Path('examples/shapes/dataset.json')
        self.dataset = load_dataset(self.path)
        self.left = run(self.dataset, Fixture('A', [
            '{"color":"blue","shape":"circle"}', '{"color":"green"}', '{}']))
        self.right = run(self.dataset, Fixture('B', [
            '{"color":"red","shape":"circle"}', '{}', '{}']))

    def invoke(self, by='model'):
        files = []
        for name, source in [('left', self.left), ('right', self.right)]:
            path = self.root / name
            path.write_text(json.dumps(source))
            files.append(str(path))
        self.stderr = io.StringIO()
        with patch('socket.socket', side_effect=AssertionError), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(self.stderr):
            return main(['compare', str(self.path), *files, '--by', by, '--out', str(self.out)])

    def test_equal_rates_hide_a_gain_and_regression(self):
        self.right['summary'] = {}
        self.left['rows'][0]['scores'] = {}
        self.assertEqual(self.invoke(), 0)
        result = json.loads(self.out.read_text())
        color = result['summary']['color']
        self.assertEqual((color['gain'], color['regression'], color['both_fail']), (1, 1, 1))
        self.assertEqual(color['delta'], 0)
        self.assertEqual(result['summary']['shape']['both_pass'], 1)
        self.assertEqual(result['rows'][1]['fields']['color']['candidate'], 'missing_field')
        self.assertFalse(result['configuration_changed'])
        self.assertNotIn('raw', result['rows'][0])
        self.assertEqual(self.invoke(), 2)

    def test_prompt_with_reordered_items_and_failures(self):
        manifest = json.loads(self.path.read_text())
        manifest['items'].reverse()
        manifest['prompt'] = 'Different prompt'
        # Build an independent manifest next to copies of the images.
        for image in self.path.parent.glob('*.png'):
            (self.root / image.name).write_bytes(image.read_bytes())
        path = self.root / 'new.json'
        path.write_text(json.dumps(manifest))
        self.right = run(load_dataset(path), Fixture('A', [None, 'bad', '{"color":"red"}']))
        self.assertEqual(self.invoke('prompt'), 1)
        result = json.loads(self.out.read_text())
        self.assertEqual(result['rows'][0]['fields']['color']['transition'], 'gain')
        self.assertEqual(result['rows'][2]['candidate_status'], 'request_error')
        self.assertEqual(result['failures']['candidate'], {'invalid_response': 1, 'request_error': 1})
        self.assertNotEqual(result['baseline']['prompt_sha256'], result['candidate']['prompt_sha256'])
        self.out.unlink()
        self.right['provider']['settings']['seed'] = 1
        self.assertEqual(self.invoke('prompt'), 2)
        self.right['provider']['model'] = 'B'
        self.assertEqual(self.invoke('model'), 2)

    def test_cross_provider_and_unknown_truth(self):
        shutil.copytree(self.path.parent, self.root / 'images')
        self.path = self.root / 'images/dataset.json'
        manifest = json.loads(self.path.read_text())
        for item in manifest['items']:
            item['truth']['color'] = {'state': 'unknown'}
            item['truth']['shape'] = {'state': 'absent'}
        self.path.write_text(json.dumps(manifest))
        data = load_dataset(self.path)
        self.left = run(data, Fixture('A', ['{}'] * 3))
        self.right = run(data, Fixture('B', ['{"shape":null}'] * 3))
        self.right['provider']['interface'] = 'other'
        self.assertEqual(self.invoke(), 0)
        result = json.loads(self.out.read_text())
        self.assertTrue(result['configuration_changed'])
        self.assertEqual(result['summary']['color']['skip'], 3)
        self.assertIsNone(result['summary']['color']['delta'])
        self.assertEqual(result['summary']['shape']['delta'], 1)

    def test_reject_unpaired_evidence(self):
        saved = json.dumps(self.right)
        for change in [
            lambda r: r.update(run_id=self.left['run_id']),
            lambda r: r['provider'].update(model='A'),
            lambda r: r['provider'].pop('settings'),
            lambda r: r['rows'].pop(),
            lambda r: r['rows'][1].update(id='001'),
            lambda r: r['rows'][0]['images'][0].update(sha256='bad'),
            lambda r: r.update(scoring='different'),
            lambda r: r.update(provider=[]),
        ]:
            with self.subTest(change=change):
                self.right = json.loads(saved)
                change(self.right)
                self.assertEqual(self.invoke(), 2)
                self.assertFalse(self.out.exists())

    def test_reject_valid_run_with_changed_truth(self):
        shutil.copytree(self.path.parent, self.root / 'images')
        path = self.root / 'images/dataset.json'
        manifest = json.loads(self.path.read_text())
        manifest['items'][0]['truth']['color']['value'] = 'private-label'
        path.write_text(json.dumps(manifest))
        self.right = run(load_dataset(path), Fixture('B', ['{}'] * 3))
        self.assertEqual(self.invoke(), 2)
        self.assertIn('ground truth', self.stderr.getvalue())
        self.assertNotIn('private-label', self.stderr.getvalue())
        self.assertFalse(self.out.exists())

    def test_baseline_failure_and_negative_delta(self):
        self.left = run(self.dataset, Fixture('A', [None, '{"color":"green"}', '{"color":"blue"}']))
        self.right = run(self.dataset, Fixture('B', ['{}'] * 3))
        self.assertEqual(self.invoke(), 1)
        result = json.loads(self.out.read_text())
        self.assertEqual(result['failures']['baseline']['request_error'], 1)
        color = result['summary']['color']
        self.assertEqual((color['scored'], color['delta']), (3, -2/3))
        self.assertEqual((color['baseline_rate'], color['candidate_rate']), (2/3, 0))
