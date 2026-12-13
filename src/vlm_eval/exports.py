"""Compact comparison views. JSON remains the complete evidence record."""
import csv
import re


def _cell(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def _label(value):
    return re.sub(r'([^a-zA-Z0-9 ])', lambda match: f'&#{ord(match[1])};', value)


def _metrics(side):
    perf = side['performance']
    cost = perf.get('cost', {})
    return {'model': side['model'], 'source_sha256': side['source_sha256'],
            'attempts': perf['attempts'], 'ok': perf['ok'], 'timed_rows': perf['timed_rows'],
            'p50_seconds': perf['latency_seconds']['p50'], 'p95_seconds': perf['latency_seconds']['p95'],
            'ok_per_second': perf['ok_per_second'], 'output_tokens_per_second': perf['output_tokens_per_second'],
            'rates_as_of': cost.get('rates', {}).get('as_of'),
            'known_subtotal_usd': cost.get('known_subtotal_usd'),
            'estimated_usd': cost.get('estimated_usd'), 'priced_rows': cost.get('priced_rows')}


def write_export(report, fmt, target):
    sides = ('baseline', 'candidate')
    if fmt == 'markdown':
        target.write(f"# Paired {report['by']} comparison\n\n")
        if report['configuration_changed']:
            target.write('Recorded configurations differ.\n\n')
        target.write('| Metric | Baseline | Candidate |\n|---|---|---|\n')
        left, right = (_metrics(report[s]) for s in sides)
        for key in left:
            values = [m[key] for m in (left, right)]
            if key == 'model':
                values = [_label(v) for v in values]
            values = [f'{v:.5g}' if isinstance(v, float) else v for v in values]
            a, b = ('—' if v is None else v for v in values)
            target.write(f'| {key} | {a} | {b} |\n')
        target.write('\nTimes are serial client measurements. Costs use supplied rates. '
                     'A dash indicates an unavailable value.\n')
        target.write('\n| Field | Baseline | Candidate | Delta (pp) | Gains | Regressions | Skips |\n'
                     '|---|---:|---:|---:|---:|---:|---:|\n')
        for name, counts in report['summary'].items():
            rates = ['—' if counts[k] is None else f'{counts[k]:.2%}'
                     for k in ('baseline_rate', 'candidate_rate')]
            rates.append('—' if counts['delta'] is None else f"{counts['delta'] * 100:+.2f}")
            target.write(f"| {_label(name)} | {' | '.join(rates)} | {counts['gain']} | "
                         f"{counts['regression']} | {counts['skip']} |\n")
        return

    writer = csv.writer(target)
    if fmt == 'items-csv':
        writer.writerow(['id', 'field', 'transition', 'baseline', 'candidate',
                         'baseline_status', 'candidate_status'])
        for row in report['rows']:
            for name, field in row['fields'].items():
                writer.writerow([_cell(row['id']), _cell(name), field['transition'],
                                 field['baseline'], field['candidate'],
                                 row['baseline_status'], row['candidate_status']])
        return
    columns = {f'{s}_{key}': _cell(value) for s in sides for key, value in _metrics(report[s]).items()}
    writer.writerow(['field', *next(iter(report['summary'].values())), 'configuration_changed', *columns])
    for name, counts in report['summary'].items():
        writer.writerow([_cell(name), *counts.values(), report['configuration_changed'], *columns.values()])
