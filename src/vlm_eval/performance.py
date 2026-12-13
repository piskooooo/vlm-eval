"""Serial client measurements and optional offline USD estimates."""
from datetime import date
import math
import re

from .dataset import parse_json, text


class RatesError(ValueError):
    """Fixed rate-card diagnostics."""


_TOKENS = {
    'openai-responses': ('input_tokens', 'output_tokens'),
    'nous-chat': ('prompt_tokens', 'completion_tokens'),
    'llama-cpp-chat': ('prompt_tokens', 'completion_tokens'),
    'ollama-chat': ('prompt_eval_count', 'eval_count'),
}
_INPUT = 'input_usd_per_million'
_OUTPUT = 'output_usd_per_million'
_CACHE = 'cached_input_usd_per_million'


def load_rates(path):
    if path is None:
        return None
    with path.open('rb') as source:
        raw = source.read(16385)
    if len(raw) > 16384:
        raise RatesError('Rate card exceeds 16 KiB.')
    try:
        card = parse_json(raw.decode('utf-8'))
        required = {'interface', 'model', 'as_of', _INPUT, _OUTPUT}
        if not isinstance(card, dict) or set(card) not in (required, required | {_CACHE}):
            raise ValueError
        if card['interface'] not in _TOKENS or not text(card['model']):
            raise ValueError
        if date.fromisoformat(card['as_of']).isoformat() != card['as_of']:
            raise ValueError
        for key in set(card) & {_INPUT, _OUTPUT, _CACHE}:
            if not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,9})?', card[key]):
                raise ValueError
    except (ValueError, TypeError, RecursionError) as exc:
        raise RatesError('Invalid rate card. Check provider, date and decimal strings.') from exc
    return card


def _units(price):
    # Billionths of a dollar per million tokens. Integer arithmetic throughout.
    whole, _, fraction = price.partition('.')
    return int(whole + fraction.ljust(9, '0'))


def _usd(amount):
    whole, fraction = divmod(amount, 10**15)
    return f'{whole}.{fraction:015d}'.rstrip('0').rstrip('.')


def _count(value):
    return value if type(value) is int and 0 <= value < 2**63 else None


def _estimate(usage, rates):
    subtotal = priced = 0
    for incoming, outgoing, cached in usage:
        if incoming is None or outgoing is None:
            continue
        if _CACHE in rates:
            if cached is None:
                continue
            subtotal += cached * _units(rates[_CACHE])
            incoming -= cached
        subtotal += incoming * _units(rates[_INPUT]) + outgoing * _units(rates[_OUTPUT])
        priced += 1
    return {'rates': rates, 'priced_rows': priced, 'unpriced_rows': len(usage) - priced,
            'known_subtotal_usd': _usd(subtotal) if priced else None,
            'estimated_usd': _usd(subtotal) if priced == len(usage) else None}


def summarize(report, rates=None):
    provider = report['provider']
    interface = provider.get('interface')
    if rates and any(rates[key] != provider.get(key) for key in ('interface', 'model')):
        raise RatesError('Rate card must match the requested model and interface.')
    rows = report['rows']
    times, usage = [], []
    names = _TOKENS.get(interface)
    for row in rows:
        t = row.get('wall_seconds')
        if type(t) in (int, float) and 0 <= t <= 1e12:
            times.append(t)
        metrics = row.get('provider_metrics')
        incoming = outgoing = cached = None
        if names and isinstance(metrics, dict):
            incoming, outgoing = (_count(metrics.get(key)) for key in names)
            if ('total_tokens' in metrics and incoming is not None and outgoing is not None
                    and _count(metrics['total_tokens']) != incoming + outgoing):
                incoming = outgoing = None
            if interface in ('openai-responses', 'nous-chat'):
                cached = _count(metrics.get('cached_tokens'))
                reasoning = _count(metrics.get('reasoning_tokens'))
                if outgoing is not None and reasoning is not None and reasoning > outgoing:
                    outgoing = None
                if incoming is not None and cached is not None and cached > incoming:
                    incoming = None
        usage.append((incoming, outgoing, cached))

    times.sort()
    n = len(times)
    total = math.fsum(times) if n == len(rows) else None
    ok = sum(row['status'] == 'ok' for row in rows)

    def speed(count):
        if not total or count is None:
            return None
        value = count / total
        return value if math.isfinite(value) else None

    def tokens(index):
        values = [item[index] for item in usage]
        return sum(values) if None not in values else None

    latency = {'min': times[0] if n else None, 'mean': math.fsum(times) / n if n else None,
               'max': times[-1] if n else None}
    for p in (50, 90, 95, 99):
        latency[f'p{p}'] = times[(n * p - 1) // 100] if n else None
    output = tokens(1)
    result = {
        'attempts': len(rows), 'ok': ok, 'timed_rows': n, 'wall_seconds': total,
        'latency_seconds': latency, 'attempts_per_second': speed(len(rows)),
        'ok_per_second': speed(ok), 'input_tokens': tokens(0), 'output_tokens': output,
        'output_tokens_per_second': speed(output),
    }
    if rates:
        result['cost'] = _estimate(usage, rates)
    return result
