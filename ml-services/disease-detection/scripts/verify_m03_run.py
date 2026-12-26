"""Read-only verification of owner-extracted continuation output; no test inference."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import torch

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / 'src'))
from cnn_v1 import classification_metrics, crop_accuracy
from inference import CHECKPOINT_SHA, DiseaseModel, digest, verified_export
from m03_continuation import verify_data


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def csv_rows(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_metrics(metrics, rows, mapping, csv_path):
    expected = {r['relative_image_path']: int(r['class_index']) for r in rows}
    predictions = metrics['predictions']
    require(len(predictions) == len(expected) == metrics['support_total'], 'Prediction count')
    require({r['relative_image_path']: r['true_index'] for r in predictions} == expected, 'Frozen paths/labels')
    truth, pred = [r['true_index'] for r in predictions], [r['predicted_index'] for r in predictions]
    require(truth == metrics['y_true'] and pred == metrics['y_pred'], 'Prediction vectors')
    names = [mapping['index_to_class'][str(i)] for i in range(38)]
    calculated = classification_metrics(truth, pred, 38, names)
    for key, value in calculated.items():
        if isinstance(value, float):
            require(math.isclose(value, metrics[key], abs_tol=1e-12), key)
        else:
            require(value == metrics[key], key)
    require(math.isclose(crop_accuracy(truth, pred, mapping['index_to_class'], mapping['class_to_crop']),
                         metrics['crop_level_accuracy'], abs_tol=1e-12), 'Crop accuracy')
    records = csv_rows(csv_path)
    require(len(records) == len(predictions), 'CSV length')
    for record, prediction in zip(records, predictions):
        require(all(record[k] == str(value) for k, value in prediction.items()), 'CSV prediction mismatch')


def verify(run):
    _, rows, mapping, pre, checks = verify_data(MODULE)
    export_mapping, export_pre, meta = verified_export(run / 'export')
    require(mapping == export_mapping and pre['image'] == export_pre, 'Export preprocessing/mapping')
    require(meta['split_checksums'] == checks, 'Export split checksums')
    require(digest(run / 'cnn/best_model.pth') == CHECKPOINT_SHA, 'Selected checkpoint hash')
    select = read(run / 'selection.json')
    require(select == read(run / 'validation_comparison.json'), 'Selection report mismatch')
    require(select['selected'] == 'cnn' and select['combined_manifest_sha256'] == checks['combined_split_manifest_sha256']
            and select['frozen_test_sha256'] == checks['frozen_test_split_sha256'], 'Selection provenance')
    summary = read(run / 'candidate_summaries.json')
    for name, completed in [('cnn', 20), ('transfer', 2)]:
        history = read(run / name / 'training_history.json')
        require([r['epoch'] for r in history] == list(range(1, completed+1)), 'Epoch history')
        best = max(history, key=lambda r: (r['val_macro_f1'], r['val_accuracy'], -r['val_loss']))
        require(best['epoch'] == summary[name]['best_epoch'], 'Best epoch')
        for record in (run / name / 'epochs').glob('*.json'):
            epoch = read(record)
            require(digest(record.with_suffix('.pth')) == epoch['sha256'], 'Epoch checkpoint integrity')
        metrics = read(run / name / 'validation_full.json')
        verify_metrics(metrics, [r for r in rows if r['split'] == 'validation'], mapping,
                       run / name / 'validation_predictions.csv')
        require(math.isclose(metrics['macro_f1'], summary[name]['macro_f1']), 'Validation macro F1')
    require(summary['cnn']['macro_f1'] > summary['transfer']['macro_f1'], 'Validation selection')
    report = read(run / 'test_full.json')
    require(report['checkpoint_sha256'] == CHECKPOINT_SHA and report['test_sha256'] == checks['frozen_test_split_sha256'], 'Test provenance')
    metrics = report['metrics']
    verify_metrics(metrics, [r for r in rows if r['split'] == 'test'], mapping, run / 'test_predictions.csv')
    for key, value in meta['held_out_test'].items():
        require(math.isclose(metrics[key], value, abs_tol=1e-12), 'Export test metadata')
    names = [mapping['index_to_class'][str(i)] for i in range(38)]
    matrix = csv_rows(run / 'test_confusion_matrix.csv')
    require([r['true_label'] for r in matrix] == names and
            [[int(row[n]) for n in names] for row in matrix] == metrics['confusion_matrix'], 'Confusion CSV')
    per_class = csv_rows(run / 'test_per_class.csv')
    require(len(per_class) == 38 and all(all(row[k] == str(v) for k, v in expected.items())
            for row, expected in zip(per_class, metrics['per_class'])), 'Per-class CSV')
    torch.set_num_threads(2)
    model = DiseaseModel(run / 'export')
    checkpoint = torch.load(run / 'cnn/best_model.pth', map_location='cpu', weights_only=True)
    state = checkpoint.get('model_state_dict', checkpoint)
    require(state.keys() == model.model.state_dict().keys() and all(torch.equal(v, model.model.state_dict()[k])
            for k, v in state.items()), 'Selected checkpoint/export weights')
    print('Verified frozen splits, class mapping, validation selection, saved test reports, checkpoints and CPU export parity.')
    print(json.dumps({k: v for k, v in metrics.items() if isinstance(v, (int, float))}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    verify(parser.parse_args().run)
