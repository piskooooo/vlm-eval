"""Join a trusted saved run to revised annotations without model access."""
from . import __version__
from .dataset import digest, manifest_digest, parse_json, text
from .metadata import check_record
from .runner import SCORING, finish_summary, score_row


def validate_run(dataset, report):
    manifest = dataset['manifest']
    if (not isinstance(report, dict) or type(report.get('schema_version')) is not int
            or report['schema_version'] != 1 or report.get('scoring') != SCORING
            or report.get('prompt') != manifest['prompt'] or not text(report.get('run_id'))
            or not isinstance(report.get('rows'), list)):
        raise ValueError('incompatible run')
    check_record(report)
    previous = report.get('dataset')
    if (not isinstance(previous, dict) or previous.get('id') != manifest['dataset_id']
            or not text(previous.get('version'))):
        raise ValueError('incompatible dataset')

    # Reconstruct the original manifest in run order, even if labels were reordered.
    pending = {item['id']: item for item in manifest['items']}
    original = []
    by_id = {}
    for row in report['rows']:
        if not isinstance(row, dict) or not text(row.get('id')):
            raise ValueError('invalid row')
        key = row['id']
        item = pending.pop(key, None)
        if item is None or not isinstance(row.get('truth'), dict) or row['truth'].keys() != item['truth'].keys():
            raise ValueError('unexpected item or fields')
        expected = [{'path': img['path'], 'sha256': img['sha256']} for img in dataset['images'][key]]
        if row.get('images') != expected:
            raise ValueError('image identity mismatch')
        original.append({**item, 'truth': row['truth']})
        prediction = row.get('prediction')
        if (row.get('status') not in ('ok', 'invalid_response', 'request_error')
                or not isinstance(prediction, dict)
                or any(v is not None and not isinstance(v, str) for v in prediction.values())
                or (row['status'] != 'ok' and prediction)):
            raise ValueError('invalid prediction or status')
        by_id[key] = row
    prior = dict(manifest, version=previous['version'], items=original)
    if pending or manifest_digest(prior) != previous.get('manifest_sha256'):
        raise ValueError('incomplete or inconsistent run')

    return by_id


def rescore(dataset, source):
    report = parse_json(source)
    by_id = validate_run(dataset, report)
    manifest = dataset['manifest']
    rows, summary = [], {}
    for item in manifest['items']:
        row = by_id[item['id']]
        scores = score_row(item['truth'], row['prediction'], row['status'], summary)
        rows.append({'id': item['id'], 'status': row['status'], 'scores': scores})
    finish_summary(summary)
    return {
        'rescore_schema_version': 1, 'tool_version': __version__, 'scoring': SCORING,
        **({'reproducibility_sha256': report['reproducibility_sha256']}
           if 'reproducibility' in report else {}),
        'source_run_id': report['run_id'], 'source_sha256': digest(source),
        'dataset': {'id': manifest['dataset_id'], 'version': manifest['version'],
                    'manifest_sha256': dataset['manifest_sha256']},
        'rows': rows, 'summary': summary,
    }
