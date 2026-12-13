"""Explicit, operator-declared inference metadata. No machine discovery."""
import re

from .dataset import manifest_digest, parse_json


class MetadataError(ValueError):
    """Only fixed messages and known field names may reach the CLI."""


_LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9 _.,+()-]{0,127}')
_SHA256 = re.compile(r'[0-9a-f]{64}')
_LABELS = {'revision', 'quantization', 'projector_quantization', 'cpu', 'accelerator',
           'architecture', 'os', 'runtime', 'runtime_version', 'backend', 'kv_cache_type'}
_HASHES = {'model_sha256', 'projector_sha256'}
_POSITIVE = {'memory_gib', 'accelerator_memory_gib', 'accelerator_count',
             'context_tokens', 'batch_size', 'threads', 'parallel_slots'}
_FLAGS = {'thinking', 'flash_attention'}


def validate_metadata(value):
    if (not isinstance(value, dict) or type(value.get('schema_version')) is not int
            or value['schema_version'] != 1 or len(value) < 2):
        raise MetadataError('Expected metadata schema_version 1 and at least one setting.')
    for key, item in value.items():
        if key == 'schema_version':
            continue
        if key in _LABELS:
            valid = isinstance(item, str) and _LABEL.fullmatch(item) and item == item.strip()
        elif key in _HASHES:
            valid = isinstance(item, str) and _SHA256.fullmatch(item)
        elif key in _POSITIVE or key == 'gpu_layers':
            valid = type(item) is int and (0 if key == 'gpu_layers' else 1) <= item <= 2147483647
        elif key in _FLAGS:
            valid = type(item) is bool
        else:
            raise MetadataError('Unknown metadata field. See the metadata schema in the README.')
        if not valid:
            raise MetadataError(f'Invalid metadata field {key}.')
    return dict(value)


def load_metadata(path):
    with path.open('rb') as source:
        data = source.read(65537)
    if len(data) > 65536:
        raise MetadataError('Metadata exceeds 64 KiB.')
    try:
        value = parse_json(data.decode('utf-8'))
    except (ValueError, RecursionError) as exc:
        raise MetadataError('Expected valid UTF-8 JSON metadata with unique keys.') from exc
    return validate_metadata(value)


def check_record(report):
    if 'reproducibility' not in report and 'reproducibility_sha256' not in report:
        return
    metadata = validate_metadata(report.get('reproducibility'))
    if report.get('reproducibility_sha256') != manifest_digest(metadata):
        raise MetadataError('Inconsistent reproducibility metadata digest.')
