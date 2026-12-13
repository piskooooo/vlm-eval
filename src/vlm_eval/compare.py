"""Paired transitions for two trusted saved runs, without model access."""
import json

from . import __version__
from .dataset import digest, parse_json, text
from .performance import summarize
from .metadata import MetadataError
from .rescore import validate_run
from .runner import SCORING, score_row


class ComparisonError(ValueError):
    """Fixed messages safe for the CLI, without dataset or provider values."""


def _read(dataset, source, rates, allow_prompt_change=False):
    report = parse_json(source)
    if not isinstance(report, dict) or not text(report.get('prompt')):
        raise ComparisonError('expected a run with a prompt')
    provider = report.get('provider')
    if (not isinstance(provider, dict) or not text(provider.get('model'))
            or not text(provider.get('interface')) or not isinstance(provider.get('settings'), dict)):
        raise ComparisonError('missing provider configuration')
    manifest = dataset['manifest']
    if allow_prompt_change:
        manifest = dict(manifest, prompt=report['prompt'])
    try:
        rows = validate_run(dict(dataset, manifest=manifest), report)
    except MetadataError:
        raise
    except ValueError as exc:
        raise ComparisonError('check run schema, prompt, item IDs, fields and ordered images') from exc
    if any(rows[item['id']]['truth'] != item['truth'] for item in manifest['items']):
        raise ComparisonError('different ground truth')
    config = {k: v for k, v in provider.items() if k != 'model'}
    identity = {
        'performance': summarize(report, rates),
        'run_id': report['run_id'], 'source_sha256': digest(source),
        'manifest_sha256': report['dataset']['manifest_sha256'],
        'prompt_sha256': digest(report['prompt'].encode()),
        'configuration_sha256': digest(json.dumps(config, sort_keys=True).encode()),
        'interface': provider['interface'], 'model': provider['model'],
    }
    if 'reproducibility' in report:
        identity['reproducibility_sha256'] = report['reproducibility_sha256']
    return identity, rows, report.get('reproducibility', {})


def _transition(before, after):
    if before is None:
        return 'skip'
    if before['pass']:
        return 'both_pass' if after['pass'] else 'regression'
    return 'gain' if after['pass'] else 'both_fail'


def stats(dataset, source, rates=None):
    identity, _, _ = _read(dataset, source, rates)
    return {'stats_schema_version': 1, 'tool_version': __version__, **identity}


def compare(dataset, baseline, candidate, by, *, baseline_rates=None, candidate_rates=None):
    left, old, first = _read(dataset, baseline, baseline_rates)
    right, new, second = _read(dataset, candidate, candidate_rates, allow_prompt_change=by == 'prompt')
    differences = sorted(key for key in (first.keys() | second.keys()) - {'schema_version'}
                         if first.get(key) != second.get(key))
    changed = bool(differences) or left['configuration_sha256'] != right['configuration_sha256']
    if by not in ('model', 'prompt', 'configuration') or left['run_id'] == right['run_id']:
        raise ComparisonError('expected distinct runs and a comparison axis')
    if by == 'prompt':
        if changed or left['model'] != right['model'] or left['prompt_sha256'] == right['prompt_sha256']:
            raise ComparisonError('expected different prompts and identical model configuration')
    elif by == 'configuration':
        if left['model'] != right['model'] or not changed or first.keys() != second.keys():
            raise ComparisonError('expected same model, same metadata fields and different settings')
    elif left['model'] == right['model']:
        raise ComparisonError('expected different models')

    summary, rows = {}, []
    failures = {side: {'request_error': 0, 'invalid_response': 0}
                for side in ('baseline', 'candidate')}
    for item in dataset['manifest']['items']:
        key = item['id']
        before, after = old[key], new[key]
        for side, row in [('baseline', before), ('candidate', after)]:
            if row['status'] != 'ok':
                failures[side][row['status']] += 1
        a = score_row(item['truth'], before['prediction'], before['status'], {})
        b = score_row(item['truth'], after['prediction'], after['status'], {})
        fields = {}
        for name in item['truth']:
            transition = _transition(a[name], b[name])
            fields[name] = {
                'transition': transition,
                'baseline': a[name]['outcome'] if a[name] else None,
                'candidate': b[name]['outcome'] if b[name] else None,
            }
            counts = summary.setdefault(name, dict(gain=0, regression=0, both_pass=0, both_fail=0, skip=0))
            counts[transition] += 1
        rows.append({'id': key, 'baseline_status': before['status'],
                     'candidate_status': after['status'], 'fields': fields})

    for counts in summary.values():
        total = sum(counts.values()) - counts['skip']
        counts['scored'] = total
        counts['baseline_rate'] = (counts['both_pass'] + counts['regression']) / total if total else None
        counts['candidate_rate'] = (counts['both_pass'] + counts['gain']) / total if total else None
        counts['delta'] = (counts['gain'] - counts['regression']) / total if total else None
    return {
        'comparison_schema_version': 1, 'tool_version': __version__, 'scoring': SCORING,
        'by': by, 'dataset_id': dataset['manifest']['dataset_id'],
        'metadata_changes': differences,
        'baseline': left, 'candidate': right, 'configuration_changed': changed,
        'summary': summary, 'failures': failures, 'rows': rows,
    }
