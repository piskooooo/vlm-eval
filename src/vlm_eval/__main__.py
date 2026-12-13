"""Command-line entry point."""
import argparse
import json
import os
from pathlib import Path
import sys

from .compare import ComparisonError, compare, stats
from .exports import write_export
from .performance import RatesError, load_rates
from .dataset import load_dataset, manifest_digest
from .metadata import MetadataError, load_metadata
from .providers import Ollama, LlamaCpp
from .rescore import rescore
from .runner import run, validate_request_limit
from .nous_provider import Nous
from .openai_provider import OpenAI, OpenAIConfigurationError


def main(argv=None):
    parser = argparse.ArgumentParser(description='Evaluate structured vision answers with explicit ground truth.')
    commands = parser.add_subparsers(dest='command', required=True)
    validate = commands.add_parser('validate', help='validate a dataset without contacting a provider')
    validate.add_argument('dataset', type=Path)
    offline = commands.add_parser('rescore', help='score saved predictions against revised truth offline')
    offline.add_argument('dataset', type=Path)
    offline.add_argument('report', type=Path)
    offline.add_argument('--out', required=True, type=Path)
    metrics = commands.add_parser('stats', help='summarize saved timings and usage offline')
    metrics.add_argument('dataset', type=Path)
    metrics.add_argument('report', type=Path)
    metrics.add_argument('--rates', type=Path, help='optional dated USD rate card')
    metrics.add_argument('--out', required=True, type=Path)
    pair = commands.add_parser('compare', help='compare two saved runs offline against a baseline dataset')
    pair.add_argument('dataset', type=Path)
    pair.add_argument('baseline', type=Path)
    pair.add_argument('candidate', type=Path)
    pair.add_argument('--by', required=True, choices=['model', 'prompt', 'configuration'])
    pair.add_argument('--out', required=True, type=Path)
    pair.add_argument('--format', choices=['json', 'csv', 'items-csv', 'markdown'], default='json')
    pair.add_argument('--baseline-rates', type=Path)
    pair.add_argument('--candidate-rates', type=Path)
    evaluate = commands.add_parser('run', help='make one model request per dataset item')
    evaluate.add_argument('dataset', type=Path)
    evaluate.add_argument('--provider', choices=['ollama', 'llama-cpp', 'openai', 'nous'], default='ollama')
    evaluate.add_argument('--model', required=True, help='model identifier for the selected provider (OpenAI access is account-dependent)')
    evaluate.add_argument('--out', required=True, type=Path)
    evaluate.add_argument('--temperature', type=float, default=None, help='local providers: default 0; unsupported with OpenAI and Nous')
    evaluate.add_argument('--seed', type=int, default=None, help='local providers: default 0; unsupported with OpenAI and Nous')
    evaluate.add_argument('--max-tokens', type=int, default=512, help='per-request output cap (default 512); OpenAI includes reasoning tokens, minimum 16')
    evaluate.add_argument('--max-requests', type=int, help='maximum requests; required for OpenAI and Nous; oversized datasets fail before any calls')
    evaluate.add_argument('--timeout', type=float, default=120.0, help='per-network-operation timeout in seconds (default 120); no retries')
    for command in (validate, evaluate):
        command.add_argument('--metadata', type=Path, help='JSON declarations about the inference system (record only)')
    args = parser.parse_args(argv)
    try:
        dataset = load_dataset(args.dataset)
        metadata = load_metadata(args.metadata) if getattr(args, 'metadata', None) else None
        if args.command == 'validate':
            receipt = {'valid': True, 'items': len(dataset['manifest']['items']),
                       'manifest_sha256': dataset['manifest_sha256']}
            if metadata is not None:
                receipt['reproducibility_sha256'] = manifest_digest(metadata)
            print(json.dumps(receipt))
            return 0
        if args.command == 'stats':
            report = stats(dataset, args.report.read_bytes(), load_rates(args.rates))
        elif args.command == 'compare':
            report = compare(dataset, args.baseline.read_bytes(), args.candidate.read_bytes(), args.by,
                             baseline_rates=load_rates(args.baseline_rates),
                             candidate_rates=load_rates(args.candidate_rates))
            if args.by == 'model' and report['configuration_changed']:
                print('Recorded configuration also differs. Interpret as a system comparison.', file=sys.stderr)
        elif args.command == 'rescore':
            report = rescore(dataset, args.report.read_bytes())
        else:
            if args.provider in ('openai', 'nous'):
                adapter = Nous if args.provider == 'nous' else OpenAI
                provider = adapter(args.model, temperature=args.temperature, seed=args.seed,
                                  max_tokens=args.max_tokens, timeout=args.timeout)
            else:
                provider_class = Ollama if args.provider == 'ollama' else LlamaCpp
                default_url = 'http://127.0.0.1:11434' if args.provider == 'ollama' else 'http://127.0.0.1:8080'
                provider = provider_class(args.model, os.environ.get('VLM_EVAL_BASE_URL', default_url),
                                          api_key=os.environ.get('VLM_EVAL_API_KEY'),
                                          temperature=0.0 if args.temperature is None else args.temperature,
                                          seed=0 if args.seed is None else args.seed,
                                          max_tokens=args.max_tokens, timeout=args.timeout)
            validate_request_limit(dataset, provider, args.max_requests)
        # Reserve output before inference; never overwrite a previous run.
        args.out.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as target:
            if args.command == 'run':
                report = run(dataset, provider, max_requests=args.max_requests, metadata=metadata)
            if args.command == 'compare' and args.format != 'json':
                write_export(report, args.format, target)
            else:
                json.dump(report, target, indent=2, ensure_ascii=False, allow_nan=False)
                target.write('\n')
        if args.command == 'stats':
            perf = report['performance']
            print(json.dumps(perf))
            return int(perf['ok'] != perf['attempts'])
        print(json.dumps(report['summary']))
        if args.command == 'compare':
            return int(any(sum(counts.values()) for counts in report['failures'].values()))
        return 1 if any(row['status'] != 'ok' for row in report['rows']) else 0
    except (ComparisonError, MetadataError, RatesError, OpenAIConfigurationError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError):
        print('Evaluation could not complete: check dataset, configuration, and unused output path. No sensitive error details displayed.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
