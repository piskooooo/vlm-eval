import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vlm_eval.__main__ import main
from vlm_eval.dataset import load_dataset
from vlm_eval.runner import run


DATA = Path('examples/shapes/dataset.json')
REPORT = Path('docs/reports/shapes-openai-2026-10-30.json')


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'run.json'
        self.out = self.root / 'out'
        self.card = self.root / 'rates.json'
        self.report = json.loads(REPORT.read_text())
        self.rates = {'as_of': '2026-01-01', 'interface': 'openai-responses',
                      'model': self.report['provider']['model'],
                      'input_usd_per_million': '2', 'output_usd_per_million': '5'}
        for row, seconds in zip(self.report['rows'], [3, 1, 2]):
            row['wall_seconds'] = seconds
            row['provider_metrics'] = dict(input_tokens=100, cached_tokens=20,
                                           output_tokens=10, reasoning_tokens=4)

    def cli(self, *args):
        self.source.write_text(json.dumps(self.report))
        self.card.write_text(json.dumps(self.rates))
        with patch('socket.socket', side_effect=AssertionError), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main([*map(str, args), '--out', str(self.out)])

    def stats(self, code=0):
        self.out.unlink(missing_ok=True)
        self.assertEqual(self.cli('stats', DATA, self.source, '--rates', self.card), code)
        return json.loads(self.out.read_text())['performance']

    def test_distribution_and_throughput_with_failure(self):
        self.report['rows'][0].update(status='invalid_response', prediction={})
        result = self.stats(1)
        self.assertEqual(result['latency_seconds'], dict(min=1, mean=2, p50=2, p90=3, p95=3, p99=3, max=3))
        self.assertEqual(result['attempts_per_second'], .5)
        self.assertAlmostEqual(result['ok_per_second'], 2/6)
        self.assertEqual(result['output_tokens_per_second'], 5)
        self.assertEqual(result['cost']['estimated_usd'], '0.00075')
        self.assertEqual(result['cost']['priced_rows'], 3)

    def test_cached_rate_partial_and_zero_usage(self):
        self.rates['cached_input_usd_per_million'] = '0.5'
        self.assertEqual(self.stats()['cost']['estimated_usd'], '0.00066')
        row = self.report['rows'][0]
        row['provider_metrics'].pop('cached_tokens')
        partial = self.stats()['cost']
        self.assertIsNone(partial['estimated_usd'])
        self.assertEqual(partial['known_subtotal_usd'], '0.00044')
        row['provider_metrics'] = {}
        self.assertIsNone(self.stats()['output_tokens_per_second'])
        for r in self.report['rows']:
            r.update(provider_metrics=dict(input_tokens=0, output_tokens=0, cached_tokens=0), wall_seconds=0)
        result = self.stats()
        self.assertEqual(result['cost']['estimated_usd'], '0')
        self.assertIsNone(result['attempts_per_second'])

    def test_missing_or_bad_measurements_do_not_invent_totals(self):
        for invalid in [True, -1, None, '3']:
            self.report['rows'][0].update(wall_seconds=invalid, provider_metrics={'input_tokens': True})
            result = self.stats()
            self.assertEqual(result['timed_rows'], 2)
            self.assertIsNone(result['attempts_per_second'])
            self.assertIsNone(result['cost']['estimated_usd'])
        for r in self.report['rows']:
            r.update(wall_seconds=None, provider_metrics={})
        result = self.stats()
        self.assertIsNone(result['latency_seconds']['mean'])
        self.assertIsNone(result['cost']['known_subtotal_usd'])

    def test_reject_invalid_rates_and_evidence(self):
        for changes in [dict(model='other'), dict(interface='other'), dict(as_of='2026-02-30'),
                        dict(input_usd_per_million='-1'), dict(input_usd_per_million=True),
                        dict(output_usd_per_million='NaN'), dict(secret='x')]:
            with self.subTest(changes=changes):
                original = self.rates
                self.rates = dict(original, **changes)
                self.assertEqual(self.cli('stats', DATA, self.source, '--rates', self.card), 2)
                self.assertFalse(self.out.exists())
                self.rates = original
        self.report['rows'].pop()
        self.assertEqual(self.cli('stats', DATA, self.source), 2)
        self.assertFalse(self.out.exists())

    def test_live_runner_and_local_token_mapping(self):
        class Local:
            metadata = {'interface': 'ollama-chat', 'model': 'fixture'}
            def generate(self, prompt, images):
                return {'message': {'content': '{}'}, 'prompt_eval_count': 9, 'eval_count': 4}
        result = run(load_dataset(DATA), Local())['performance']
        self.assertEqual((result['input_tokens'], result['output_tokens']), (27, 12))
        self.assertNotIn('cost', result)
        self.rates['interface'] = self.report['provider']['interface'] = 'llama-cpp-chat'
        for row in self.report['rows']:
            row['provider_metrics'] = dict(prompt_tokens=9, completion_tokens=4)
        self.assertEqual(self.stats()['cost']['estimated_usd'], '0.000114')

    def test_compare_formats_and_preservation(self):
        other = self.root / 'other'
        second = json.loads(REPORT.read_text())
        second['run_id'] = 'second'
        second['provider']['model'] = 'other'
        other.write_text(json.dumps(second))
        args = ['compare', DATA, self.source, other, '--by', 'model', '--baseline-rates', self.card]
        self.assertEqual(self.cli(*args), 0)
        result = json.loads(self.out.read_text())
        self.assertEqual(result['baseline']['performance']['cost']['estimated_usd'], '0.00075')
        self.assertNotIn('cost', result['candidate']['performance'])
        for fmt in ['csv', 'items-csv', 'markdown']:
            self.out.unlink()
            self.assertEqual(self.cli(*args, '--format', fmt), 0)
            text = self.out.read_text()
            self.assertNotIn('Inspect the single', text)
            self.assertNotIn('prediction', text)
            if fmt == 'markdown':
                self.assertIn('0.00075', text)
                self.assertIn('p95', text)
            else:
                rows = list(csv.DictReader(io.StringIO(text)))
                self.assertEqual(len(rows), 2 if fmt == 'csv' else 6)
                self.assertIn('field', rows[0])
            self.assertEqual(self.cli(*args, '--format', fmt), 2)
            self.assertEqual(self.out.read_text(), text)

    def test_contradictory_counts_are_unpriced(self):
        metrics = self.report['rows'][0]['provider_metrics']
        for extra in [dict(cached_tokens=101), dict(reasoning_tokens=11), dict(total_tokens=1)]:
            with self.subTest(extra=extra):
                self.report['rows'][0]['provider_metrics'] = dict(metrics, **extra)
                self.assertIsNone(self.stats()['cost']['estimated_usd'])

    def test_export_text_is_escaped_and_cost_is_dated(self):
        other = self.root / 'other'
        second = json.loads(REPORT.read_text())
        second['run_id'] = 'other'
        second['provider']['model'] = ' =1+1|<b>'
        other.write_text(json.dumps(second))
        args = ['compare', DATA, self.source, other, '--by', 'model', '--baseline-rates', self.card]
        self.assertEqual(self.cli(*args, '--format', 'csv'), 0)
        row = next(csv.DictReader(io.StringIO(self.out.read_text())))
        self.assertTrue(row['candidate_model'].startswith("'"))
        self.assertEqual(row['baseline_rates_as_of'], self.rates['as_of'])
        self.out.unlink()
        self.assertEqual(self.cli(*args, '--format', 'markdown'), 0)
        self.assertNotIn('<b>', self.out.read_text())
        self.assertIn(self.rates['as_of'], self.out.read_text())
