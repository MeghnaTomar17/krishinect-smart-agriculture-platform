"""Real frozen candidate checks; require locally imported artifacts and validation image."""
import base64
import csv
import io
import json
import sys
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / 'src'))
from inference import DEFAULT_EXPORT, MAX_BYTES, DiseaseModel, decode_image, digest
from service import create_app


@pytest.fixture(scope='module')
def validation_image():
    with (MODULE / 'data/metadata/plantvillage_split_manifest.csv').open(encoding='utf-8', newline='') as file:
        row = next(r for r in csv.DictReader(file) if r['split'] == 'validation')
    path = MODULE / 'data/raw/plantvillage/raw/color' / row['relative_image_path']
    assert digest(path) == row['sha256']
    return path.read_bytes()


@pytest.fixture(scope='module')
def client():
    with TestClient(create_app()) as test:
        assert test.get('/health/ready').status_code == 200
        yield test


def upload(client, data, query=''):
    return client.post('/predict' + query, files={'file': ('ignored.jpg', data, 'image/jpeg')})


def test_metadata_classes(client):
    assert client.get('/health').json() == {'status': 'ok', 'ready': True}
    assert client.get('/metadata').json()['best_epoch'] == 18
    classes = client.get('/classes').json()['classes']
    assert len(classes) == 38 and len({r['class_label'] for r in classes}) == 38
    assert any(r['healthy'] for r in classes) and any(not r['healthy'] for r in classes)


def test_real_prediction_repeatability(client, validation_image):
    first = upload(client, validation_image, '?top_k=5')
    assert first.status_code == 200
    result = first.json()
    assert result == upload(client, validation_image, '?top_k=5').json()
    assert result['prediction'] == result['top_k'][0]
    assert len(result['top_k']) == 5 and not result['confidence_calibrated']
    scores = [r['confidence'] for r in result['top_k']]
    assert scores == sorted(scores, reverse=True) and all(0 <= s <= 1 for s in scores)


def test_cpu_export_parity_real_image(validation_image):
    model = DiseaseModel()
    scripted = torch.jit.load(str(DEFAULT_EXPORT / 'model.pt'), map_location='cpu').eval()
    inputs = model.tensor(decode_image(validation_image)).unsqueeze(0)
    with torch.inference_mode():
        torch.testing.assert_close(model.model(inputs), scripted(inputs), rtol=1e-4, atol=1e-5)


def test_gradcam(client, validation_image):
    result = upload(client, validation_image, '?include_gradcam=true')
    assert result.status_code == 200
    explanation = result.json()['gradcam']
    with Image.open(io.BytesIO(base64.b64decode(explanation['data'], validate=True))) as image:
        assert image.size == (128, 128) and image.format == 'PNG'


@pytest.mark.parametrize('healthy', [True, False])
def test_known_validation_class(client, healthy):
    run = DEFAULT_EXPORT.parent
    predictions = json.loads((run / 'cnn/validation_full.json').read_text(encoding='utf-8'))['predictions']
    row = next(r for r in predictions if r['correct'] and r['max_softmax_score'] > .99
               and r['true_label'].endswith('___healthy') == healthy)
    path = MODULE / 'data/raw/plantvillage/raw/color' / row['relative_image_path']
    response = upload(client, path.read_bytes())
    assert response.status_code == 200
    result = response.json()['prediction']
    assert result['class_label'] == row['true_label'] and result['healthy'] == healthy


@pytest.mark.parametrize('data', [b'', b'not an image', b'GIF89a', b'\xff\xd8\xff'])
def test_invalid(client, data):
    assert upload(client, data).status_code == 422


def test_unsupported(client):
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10)).save(buffer, format='BMP')
    assert upload(client, buffer.getvalue()).status_code == 422


def test_size_limits(client):
    assert upload(client, b'x' * (MAX_BYTES + 1)).status_code == 413
    assert upload(client, b'x' * (MAX_BYTES + 100_000)).status_code == 413


def test_dimensions(client):
    buffer = io.BytesIO()
    Image.new('1', (4100, 4100)).save(buffer, format='PNG')
    assert upload(client, buffer.getvalue()).status_code == 422


def test_query_validation(client, validation_image):
    assert upload(client, validation_image, '?top_k=6').status_code == 422


def test_readiness_missing(tmp_path):
    with TestClient(create_app(tmp_path)) as test:
        assert not test.get('/health').json()['ready']
        assert test.get('/health/ready').status_code == 503
        assert upload(test, b'abc').status_code == 503


def test_readiness_tampering(tmp_path):
    (tmp_path / 'manifest.json').write_bytes((DEFAULT_EXPORT / 'manifest.json').read_bytes())
    (tmp_path / 'model.pt').write_bytes(b'tampered')
    with TestClient(create_app(tmp_path)) as test:
        assert test.get('/health/ready').status_code == 503
