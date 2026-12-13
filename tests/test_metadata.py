import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vlm_eval.__main__ import main
from vlm_eval.compare import compare
from vlm_eval.dataset import load_dataset, manifest_digest
from vlm_eval.rescore import rescore
from vlm_eval.runner import run


DATA = Path('examples/shapes/dataset.json')
META = {'schema_version': 1, 'quantization': 'Q4_K_M', 'model_sha256': 'a' * 64,
        'accelerator': 'Example GPU', 'context_tokens': 8192, 'thinking': False}


class Fixture:
    def __init__(self, model):
        self.metadata = {'interface': 'fixture', 'model': model, 'settings': {}}

    def generate(self, prompt, images):
        return {'message': {'content': '{}'}}


class MetadataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'metadata.json'
        self.out = self.path.with_name('report.json')
        self.data = load_dataset(DATA)

    def cli(self, command, path):
        args = [command, str(DATA), '--metadata', str(path)]
        if command == 'run':
            args += ['--model', 'fixture', '--out', str(self.out)]
        self.stdout, self.stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(self.stdout), contextlib.redirect_stderr(self.stderr), \
                patch('socket.socket', side_effect=AssertionError):
            return main(args)

    def test_cli_validate_and_run_without_transmitting_metadata(self):
        self.assertEqual(self.cli('validate', 'examples/metadata.json'), 0)
        self.path.write_text(json.dumps(META))
        self.assertEqual(self.cli('validate', self.path), 0)
        receipt = json.loads(self.stdout.getvalue())
        self.assertNotIn('Example GPU', self.stdout.getvalue())
        with patch('vlm_eval.providers.Ollama._request', return_value={'message': {'content': '{}'}}) as send:
            self.assertEqual(self.cli('run', self.path), 0)
            self.assertEqual(send.call_count, 3)
            self.assertNotIn('Example GPU', str(send.call_args_list))
        report = json.loads(self.out.read_text())
        self.assertEqual(report['reproducibility'], META)
        self.assertEqual(receipt['reproducibility_sha256'], report['reproducibility_sha256'])
        self.assertNotIn(str(self.path), self.out.read_text())

    def test_invalid_files_fail_before_provider_and_output(self):
        for value in [None, {}, {'schema_version': 1}, dict(META, schema_version=True),
                      dict(META, api_key='private-value'), dict(META, cpu='/private/path'),
                      dict(META, model_sha256='bad'), dict(META, thinking=1),
                      dict(META, context_tokens=True), dict(META, memory_gib=-1),
                      dict(META, threads=0), dict(META, quantization='')]:
            with self.subTest(value=value), patch('vlm_eval.__main__.Ollama') as provider:
                self.path.write_text(json.dumps(value))
                self.assertEqual(self.cli('run', self.path), 2)
                provider.assert_not_called()
                self.assertFalse(self.out.exists())
                self.assertNotIn('private-value', self.stderr.getvalue())
        for raw in ['{"schema_version":1,"cpu":"a","cpu":"b"}', ' ' * 65537 + json.dumps(META)]:
            self.path.write_text(raw)
            self.assertEqual(self.cli('run', self.path), 2)
            self.assertFalse(self.out.exists())

    def saved(self, metadata, model='a'):
        return json.dumps(run(self.data, Fixture(model), metadata=metadata)).encode()

    def test_hash_order_snapshot_and_rescore(self):
        fields = META.copy()
        report = run(self.data, Fixture('a'), metadata=fields)
        fields['thinking'] = True
        self.assertEqual(report['reproducibility'], META)
        reordered = self.saved(dict(reversed(list(META.items()))))
        self.assertEqual(rescore(self.data, reordered)['reproducibility_sha256'],
                         report['reproducibility_sha256'])
        self.assertNotIn('reproducibility', run(self.data, Fixture('a')))

    def test_inconsistent_metadata_is_rejected(self):
        report = json.loads(self.saved(META))
        report['reproducibility']['threads'] = 2
        for key in [None, 'reproducibility', 'reproducibility_sha256']:
            bad = report.copy()
            if key:
                del bad[key]
            with self.assertRaises(ValueError):
                rescore(self.data, json.dumps(bad))
            with self.assertRaises(ValueError):
                compare(self.data, json.dumps(bad), self.saved(META, 'b'), 'model')

    def test_configuration_differences_and_legacy_reports(self):
        base = self.saved(META)
        other = self.saved(dict(META, quantization='Q8_0'))
        result = compare(self.data, base, other, 'configuration')
        self.assertEqual(result['metadata_changes'], ['quantization'])
        self.assertTrue(result['configuration_changed'])
        self.assertNotIn('Example GPU', json.dumps(result))
        legacy = json.dumps(run(self.data, Fixture('b'))).encode()
        self.assertTrue(compare(self.data, base, legacy, 'model')['configuration_changed'])
        with self.assertRaises(ValueError):
            compare(self.data, base, self.saved(META), 'configuration')
        with self.assertRaises(ValueError):
            compare(self.data, base, self.saved(META, 'b'), 'configuration')

    def test_prompt_requires_matching_declarations(self):
        base = self.saved(META)
        dataset = self.data
        self.data = load_dataset(DATA)
        self.data['manifest']['prompt'] = 'Another prompt'
        self.data['manifest_sha256'] = manifest_digest(self.data['manifest'])
        self.assertFalse(compare(dataset, base, self.saved(META), 'prompt')['configuration_changed'])
        with self.assertRaises(ValueError):
            compare(dataset, base, self.saved(dict(META, context_tokens=4096)), 'prompt')

    def test_configuration_requires_same_prompt_and_declaration_coverage(self):
        base = self.saved(META)
        for other in [self.saved(None), self.saved(dict(META, threads=2))]:
            with self.assertRaises(ValueError):
                compare(self.data, base, other, 'configuration')
        dataset = self.data
        self.data = load_dataset(DATA)
        self.data['manifest']['prompt'] = 'Different'
        self.data['manifest_sha256'] = manifest_digest(self.data['manifest'])
        with self.assertRaises(ValueError):
            compare(dataset, base, self.saved(dict(META, threads=4)), 'configuration')

    def test_client_settings_alone_can_differ(self):
        base = self.saved(None)
        other = Fixture('a')
        other.metadata['settings']['seed'] = 42
        result = compare(self.data, base, json.dumps(run(self.data, other)).encode(), 'configuration')
        self.assertTrue(result['configuration_changed'])
        self.assertEqual(result['metadata_changes'], [])
