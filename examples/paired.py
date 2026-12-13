"""Generate four synthetic v1 reports for the offline comparison tutorial."""
import json
from pathlib import Path

from vlm_eval.dataset import load_dataset, manifest_digest
from vlm_eval.runner import run


class Synthetic:
    def __init__(self, model, colors):
        self.metadata = {'interface': 'synthetic', 'model': model, 'settings': {}}
        self.answers = zip(colors, ('circle', 'square', 'triangle'), strict=True)

    def generate(self, prompt, images):
        color, shape = next(self.answers)
        return {'message': {'content': json.dumps({'color': color, 'shape': shape})}}


def main():
    dataset = load_dataset(Path(__file__).parent / 'shapes/dataset.json')
    directory = Path('runs/paired')
    directory.mkdir(parents=True, exist_ok=False)
    for name, model, colors in [
        ('baseline', 'fixture-a', ['blue', 'green', 'blue']),
        ('model', 'fixture-b', ['red', 'red', 'blue']),
        ('configuration', 'fixture-a', ['red', 'green', 'blue']),
        ('prompt', 'fixture-a', ['red', 'green', 'blue']),
    ]:
        if name == 'prompt':
            dataset['manifest']['prompt'] += ' Check the fill color carefully.'
            dataset['manifest_sha256'] = manifest_digest(dataset['manifest'])
        # Illustrative declarations only. The fixture performs no inference.
        metadata = {'schema_version': 1, 'quantization': 'Q8_0' if name == 'configuration' else 'Q4_K_M'}
        report = run(dataset, Synthetic(model, colors), metadata=metadata)
        with (directory / f'{name}.json').open('x') as output:
            json.dump(report, output, indent=2)


if __name__ == '__main__':
    main()
