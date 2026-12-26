"""CPU inference for the frozen M03 candidate; no training or remote downloads."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import warnings
from pathlib import Path

import numpy as np
import torch
from PIL import Image, UnidentifiedImageError

from cnn_v1 import CustomPlantDiseaseCNN
from m03_continuation import grad_cam

MODULE = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = MODULE / 'experiments/cnn_v1/runs/continuation_from_run_20261216_153918/export'
CHECKPOINT_SHA = '9728e6e1c8c098c7fce1ca4e6fff8efe4d32319d6e475102e871120f7d884076'
HASHES = {
    'model.pt': '453b5104f71f1a985d2a133a9014da62670582454c942ed7084ff7a10861c579',
    'weights.pth': '58f6299d605ed792736774dc6c994afc556a2e123e726d93dd2dd2618e69658d',
    'class_mapping.json': 'e9ebecb3778910081d0db37cd697516fadff69b312e2372268916e23c1562d64',
    'preprocessing.json': '641dab379151ab74eefa09c65e012e91ac64fef7a2e62165bc309c2225e6ea56',
    'model_metadata.json': '02df36c80da55a0a1b473db11ab062e86993cf67ebb53dc35ca3871770805852',
}
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000


def digest(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def verified_export(path: Path):
    manifest = json.loads((path / 'manifest.json').read_text(encoding='utf-8'))
    if manifest['sha256'] != HASHES:
        raise ValueError('Unapproved export manifest')
    for name, expected in HASHES.items():
        if digest(path / name) != expected:
            raise ValueError('Artifact checksum mismatch')
    return tuple(json.loads((path / name).read_text(encoding='utf-8')) for name in
                 ('class_mapping.json', 'preprocessing.json', 'model_metadata.json'))


class InvalidImage(ValueError):
    pass


def decode_image(data: bytes) -> Image.Image:
    if not data or len(data) > MAX_BYTES:
        raise InvalidImage('empty_or_oversized_image')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {'JPEG', 'PNG', 'WEBP'}:
                    raise InvalidImage('unsupported_image_format')
                if image.width * image.height > MAX_PIXELS or getattr(image, 'n_frames', 1) != 1:
                    raise InvalidImage('image_dimensions_or_frames_exceeded')
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                if image.mode == 'RGBA' or 'transparency' in image.info:
                    rgba = image.convert('RGBA')
                    image = Image.alpha_composite(Image.new('RGBA', rgba.size, 'white'), rgba)
                return image.convert('RGB').resize((128, 128), Image.Resampling.BILINEAR)
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise InvalidImage('invalid_or_unsafe_image') from exc


class DiseaseModel:
    def __init__(self, path: Path = DEFAULT_EXPORT):
        self.mapping, preprocessing, self.metadata = verified_export(path)
        if self.metadata['checkpoint_sha256'] != CHECKPOINT_SHA or self.metadata['class_count'] != 38:
            raise ValueError('Unapproved checkpoint metadata')
        self.mean = torch.tensor(preprocessing['normalization']['mean']).view(3, 1, 1)
        self.std = torch.tensor(preprocessing['normalization']['std']).view(3, 1, 1)
        self.model = CustomPlantDiseaseCNN(38, 0.3).eval()
        self.model.load_state_dict(torch.load(path / 'weights.pth', map_location='cpu', weights_only=True), strict=True)
        scripted = torch.jit.load(str(path / 'model.pt'), map_location='cpu').eval()
        with torch.inference_mode():
            sample = torch.linspace(-2, 2, 3 * 128 * 128).reshape(1, 3, 128, 128)
            eager, exported = self.model(sample), scripted(sample)
            if eager.shape != (1, 38) or not torch.isfinite(eager).all():
                raise ValueError('Invalid model logits')
            torch.testing.assert_close(eager, exported, rtol=1e-4, atol=1e-5)

    def tensor(self, image: Image.Image) -> torch.Tensor:
        tensor = torch.from_numpy(np.array(image, dtype=np.float32)).permute(2, 0, 1) / 255
        return (tensor - self.mean) / self.std

    def label(self, index: int) -> dict:
        name = self.mapping['index_to_class'][str(index)]
        return {'class_index': index, 'class_label': name, 'crop': self.mapping['class_to_crop'][name],
                'disease': self.mapping['class_to_disease'][name], 'healthy': self.mapping['class_is_healthy'][name]}

    def predict(self, data: bytes, top_k: int, include_gradcam: bool) -> dict:
        image = self.tensor(decode_image(data))
        with torch.inference_mode():
            probabilities = self.model(image.unsqueeze(0)).softmax(1)[0]
            if not torch.isfinite(probabilities).all():
                raise RuntimeError('Invalid probabilities')
            indices = torch.argsort(probabilities, descending=True, stable=True)[:top_k].tolist()
        ranked = [{**self.label(i), 'confidence': float(probabilities[i])} for i in indices]
        result = {'model_version': self.metadata['version'], 'prediction': ranked[0], 'top_k': ranked,
                  'confidence_calibrated': False, 'limitations': self.metadata['limitations'], 'gradcam': None}
        if include_gradcam:
            with torch.enable_grad():
                predicted, heatmap = grad_cam(self.model, self.model.features[-1], image)
            if predicted != indices[0] or not np.isfinite(heatmap).all():
                raise RuntimeError('Invalid explanation')
            buffer = io.BytesIO()
            Image.fromarray((heatmap.clip(0, 1) * 255).round().astype(np.uint8)).save(buffer, format='PNG')
            result['gradcam'] = {'media_type': 'image/png', 'width': 128, 'height': 128,
                                 'encoding': 'base64', 'data': base64.b64encode(buffer.getvalue()).decode('ascii'),
                                 'description': 'Relative model attention; not lesion localization or diagnosis.'}
        return result
