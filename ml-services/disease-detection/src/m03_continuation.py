"""Restartable, validation-selected M03 continuation; no data preparation or training on import."""

from __future__ import annotations

import hashlib
import json
import os
import random
import shutil
import stat
import zipfile
import tempfile
import time
from pathlib import Path, PurePosixPath

import numpy as np
import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from cnn_v1 import (CustomPlantDiseaseCNN, EarlyStopping,
                    classification_metrics, evaluate_model, train_one_epoch)
from plantvillage_pipeline import manifest_checksum, read_csv


def sha256(path: Path) -> str:
    with Path(path).open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def atomic_write(path: Path, writer) -> None:
    """Write beside the destination and replace only a fully flushed file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    os.close(fd)
    try:
        writer(Path(name))
        with open(name, 'rb+') as file:
            os.fsync(file.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def write_json(path, value):
    atomic_write(path, lambda p: p.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8'))


def save_torch(path, value):
    atomic_write(path, lambda p: torch.save(value, p))


def verify_data(module: Path):
    meta = module/'data/metadata'
    split = meta/'plantvillage_split_manifest.csv'
    mapping = json.loads((meta/'plantvillage_class_mapping.json').read_text(encoding='utf-8'))
    pre = json.loads((meta/'plantvillage_preprocessing_config.json').read_text(encoding='utf-8'))
    checks = json.loads((module/'reports/plantvillage_split_manifest_checksums.json').read_text(encoding='utf-8'))
    rows = read_csv(split)
    if manifest_checksum(rows) != checks['combined_split_manifest_sha256'] or len(rows) != checks['split_rows']:
        raise ValueError('Frozen split manifest differs')
    if (mapping['class_to_index'] != pre['class_to_index'] or len(mapping['class_to_index']) != 38
        or mapping['index_to_class'] != {str(i):name for name,i in mapping['class_to_index'].items()}
        or pre['actual_counts'] != checks['split_counts']):
        raise ValueError('Class mapping mismatch')
    if len({r['relative_image_path'] for r in rows}) != len(rows):
        raise ValueError('Duplicate manifest paths')
    for name in ('train', 'validation', 'test'):
        subset = [r for r in rows if r['split'] == name]
        if len(subset) != checks['split_counts'][name] or manifest_checksum(subset) != checks['per_split_sha256'][name]:
            raise ValueError(f'Frozen {name} split mismatch')
        if any(int(r['class_index']) != mapping['class_to_index'][r['original_class_label']] for r in subset):
            raise ValueError('Manifest labels differ from mapping')
    if checks['per_split_sha256']['test'] != checks['frozen_test_split_sha256']:
        raise ValueError('Test checksum mismatch')
    groups, digests = {}, {}
    for row in rows:
        for key, seen in [('group_id', groups), ('sha256', digests)]:
            if seen.setdefault(row[key], row['split']) != row['split']:
                raise ValueError(f'Cross-split {key}')
    return split, rows, mapping, pre, checks


def extract_frozen_archive(archive, runtime_root, rows, manifest_digest):
    """Extract only frozen manifest members into a new local directory; never edit the ZIP."""
    archive, runtime_root = Path(archive), Path(runtime_root).resolve()
    archive_digest = sha256(archive)
    identity = {'archive_sha256': archive_digest, 'manifest_sha256': manifest_digest}
    target = runtime_root/f'color-{archive_digest[:16]}-{manifest_digest[:16]}'
    marker = target/'.extraction_complete.json'
    if target.exists():
        if marker.is_file() and json.loads(marker.read_text(encoding='utf-8')) == identity and all(
            (target/r['relative_image_path']).is_file() for r in rows
        ):
            return target
        raise ValueError(f'Incomplete or mismatched extraction: {target}; use a fresh runtime root')
    runtime_root.mkdir(parents=True, exist_ok=True)
    required = {r['relative_image_path'] for r in rows}
    with zipfile.ZipFile(archive) as z:
        members = {}
        for info in z.infolist():
            name = info.filename.rstrip('/')
            parts = PurePosixPath(name).parts
            if (not parts or '\\' in name or name.startswith('/') or ':' in name
                or any(part in ('..', '.') for part in name.split('/'))
                or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError(f'Unsafe ZIP member: {info.filename}')
            if info.is_dir():
                continue
            if name in members:
                raise ValueError(f'Duplicate ZIP member: {name}')
            members[name] = info
        prefixes = [prefix for prefix in ('', 'color/') if all(prefix+p in members for p in required)]
        if len(prefixes) != 1:
            raise ValueError('ZIP must contain every frozen path under exactly one root: class folders or color/')
        prefix = prefixes[0]
        needed = sum(members[prefix+p].file_size for p in required)
        if shutil.disk_usage(runtime_root).free < needed + 512*2**20:
            raise RuntimeError('Insufficient runtime disk space for frozen image extraction')
        with tempfile.TemporaryDirectory(dir=runtime_root, prefix='extract-') as temp:
            staging = Path(temp)/'color'
            staging.mkdir()
            for path in sorted(required):
                dest = (staging/path).resolve()
                if not dest.is_relative_to(staging.resolve()):
                    raise ValueError('Unsafe frozen manifest path')
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(members[prefix+path]) as src, dest.open('xb') as dst:
                    shutil.copyfileobj(src, dst)
            write_json(staging/'.extraction_complete.json', identity)
            os.replace(staging, target)
    return target


def cpu_state(value):
    """Make checkpoint tensors portable without changing the live optimizer/model."""
    if isinstance(value, torch.Tensor):
        return value.detach().cpu()
    if isinstance(value, dict):
        return {k: cpu_state(v) for k, v in value.items()}
    if isinstance(value, list):
        return [cpu_state(v) for v in value]
    if isinstance(value, tuple):
        return tuple(cpu_state(v) for v in value)
    return value


def capture_rng(loader, device):
    return {'python': random.getstate(), 'numpy': np.random.get_state(),
            'torch_cpu': torch.get_rng_state(),
            'torch_cuda': torch.cuda.get_rng_state_all() if device.type == 'cuda' else None,
            'loader_generator': loader.generator.get_state()}


def restore_rng(state, loader, device):
    """Restore saved streams; deterministically initialize CUDA if no compatible stream exists."""
    random.setstate(state['python'])
    np.random.set_state(state['numpy'])
    torch.set_rng_state(state['torch_cpu'].cpu())
    loader.generator.set_state(state['loader_generator'].cpu())
    if device.type == 'cuda':
        cuda = state.get('torch_cuda')
        if cuda is not None and len(cuda) == torch.cuda.device_count():
            torch.cuda.set_rng_state_all([v.cpu() for v in cuda])
            return 'saved CUDA streams'
        seed = int.from_bytes(hashlib.sha256(state['torch_cpu'].cpu().numpy().tobytes()).digest()[:8], 'big')
        torch.cuda.manual_seed_all(seed)
        return 'CUDA initialized deterministically from saved CPU RNG (not bitwise CPU continuation)'
    return 'saved CPU and loader streams'


def recover_checkpoint(folder):
    """Recover newest hash-verified epoch; tolerate interrupted writes and legacy local runs."""
    folder = Path(folder)
    journal = folder/'epochs'
    markers = sorted(journal.glob('epoch_*.json'), reverse=True)
    for marker in markers:
        try:
            meta = json.loads(marker.read_text(encoding='utf-8'))
            checkpoint = marker.with_suffix('.pth')
            if sha256(checkpoint) != meta['sha256']:
                raise ValueError('digest mismatch')
            state = torch.load(checkpoint, map_location='cpu', weights_only=False)
            if state['epoch'] != meta['epoch'] or marker.stem != f"epoch_{state['epoch']:04d}":
                raise ValueError('epoch mismatch')
            return state
        except (OSError, ValueError, KeyError, RuntimeError, EOFError) as exc:
            print(f'Incomplete/corrupt committed checkpoint {marker.name}: {exc}; checking previous epoch')
    if markers:
        raise RuntimeError('No valid committed epoch remains; inspect Drive backups before resuming')
    latest = folder/'last_checkpoint.pth'
    return torch.load(latest, map_location='cpu', weights_only=False) if latest.exists() else None


def commit_epoch(folder, payload):
    """Write an immutable generation, then its checksum commit marker, before updating aliases."""
    journal = Path(folder)/'epochs'
    checkpoint = journal/f"epoch_{payload['epoch']:04d}.pth"
    marker = checkpoint.with_suffix('.json')
    if marker.exists():
        try:
            meta = json.loads(marker.read_text(encoding='utf-8'))
            if meta['epoch'] == payload['epoch'] and sha256(checkpoint) == meta['sha256']:
                raise RuntimeError(f'Attempt to overwrite committed epoch: {checkpoint.name}')
        except (OSError, ValueError, KeyError):
            pass  # replace only an incomplete/corrupt generation
    save_torch(checkpoint, cpu_state(payload))
    write_json(marker, {'epoch': payload['epoch'], 'sha256': sha256(checkpoint)})


def verify_images(rows, root: Path, splits):
    """Optional raw-byte verification; call on test only after selection is frozen."""
    root = root.resolve()
    count = 0
    for row in rows:
        if row['split'] not in splits:
            continue
        path = (root/row['relative_image_path']).resolve()
        if not path.is_relative_to(root) or not path.is_file() or sha256(path) != row['sha256']:
            raise ValueError(f'Image integrity mismatch: {row["relative_image_path"]}')
        count += 1
    return count


def load_original(module, mapping, pre, checks):
    """Deserialize only the two known, locally trusted checkpoints after digest verification."""
    run = module/'experiments/cnn_v1/runs/run_20261216_153918'
    expected = {'last_checkpoint.pth': 'e7810c85360702b78f4dc74abc74c46a172e54f45ef8c45b80eb0dea3e581651',
                'best_model.pth': '5f4779bedffa9d324648f7a72cf5102e6a4423d0ee382ebd1021e36d9e102182'}
    for name, digest in expected.items():
        if sha256(run/name) != digest:
            raise ValueError(f'Original checkpoint checksum mismatch: {name}')
    latest = torch.load(run/'last_checkpoint.pth', map_location='cpu', weights_only=False)
    best = torch.load(run/'best_model.pth', map_location='cpu', weights_only=False)
    config = latest['config']
    if (latest['epoch'] != 2 or best['epoch'] != 2 or config['class_mapping'] != mapping
        or config['normalization'] != pre['image']['normalization'] or config['dataset_version'] != pre['dataset_version']
        or latest['split_checksums'] != checks or best['split_checksums'] != checks or best['config'] != config
        or [r['epoch'] for r in latest['history']] != [1, 2] or latest['early_stopping']['best_epoch'] != 2):
        raise ValueError('Original checkpoint metadata mismatch')
    if not all(torch.equal(v, best['model_state_dict'][k]) for k,v in latest['best_model_state_dict'].items()):
        raise ValueError('Best weights disagree')
    optimizer = validate_optimizer(CustomPlantDiseaseCNN(38, .3), latest, .001)
    expected_steps = 2*((checks['split_counts']['train']+31)//32)
    if {int(item['step']) for item in optimizer.state.values()} != {expected_steps}:
        raise ValueError('Original optimizer step count mismatch')
    if set(latest['rng_state']) != {'python','numpy','torch_cpu','torch_cuda','loader_generator'} or latest['rng_state']['loader_generator'] is None:
        raise ValueError('Original RNG state incomplete')
    return latest, expected


def validate_optimizer(model, state, lr):
    model.load_state_dict(state['model_state_dict'], strict=True)
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad), lr=lr)
    optimizer.load_state_dict(state['optimizer_state_dict'])
    if len(optimizer.state) != sum(p.requires_grad for p in model.parameters()) or any(g['lr'] != lr for g in optimizer.param_groups):
        raise ValueError('Optimizer state missing or learning rate mismatch')
    for p, item in optimizer.state.items():
        if item['exp_avg'].shape != p.shape or item['exp_avg_sq'].shape != p.shape or item['exp_avg'].device != p.device or item['exp_avg_sq'].device != p.device or not all(torch.isfinite(item[k]).all() for k in ('exp_avg','exp_avg_sq','step')):
            raise ValueError('Incompatible or nonfinite optimizer moments')
    return optimizer


class TransferMobileNet(nn.Module):
    """Frozen ImageNet feature extractor, train only a compact head on the same frozen splits."""
    def __init__(self, norm, pretrained_state=None):
        super().__init__()
        base = mobilenet_v3_small(weights=None)
        if pretrained_state is not None:
            base.load_state_dict(pretrained_state, strict=True)
        self.features = base.features
        for p in self.features.parameters():
            p.requires_grad_(False)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.head = nn.Linear(576, 38)
        self.register_buffer('pv_mean', torch.tensor(norm['mean']).reshape(1,3,1,1))
        self.register_buffer('pv_std', torch.tensor(norm['std']).reshape(1,3,1,1))
        self.register_buffer('im_mean', torch.tensor([.485,.456,.406]).reshape(1,3,1,1))
        self.register_buffer('im_std', torch.tensor([.229,.224,.225]).reshape(1,3,1,1))

    def train(self, mode=True):
        super().train(mode)
        self.features.eval()  # freeze BatchNorm running state too
        return self

    def forward(self, x):
        x = (x*self.pv_std+self.pv_mean-self.im_mean)/self.im_std
        return self.head(self.pool(self.features(x)).flatten(1))


def transfer_weights(allow_download=False):
    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    cache = Path(torch.hub.get_dir())/'checkpoints'/weights.url.rsplit('/',1)[-1]
    if not cache.exists() and not allow_download:
        return None, None
    if cache.exists() and not sha256(cache).startswith(cache.stem.rsplit('-',1)[-1]):
        raise ValueError('Cached transfer weights checksum mismatch')
    state = weights.get_state_dict(progress=True, check_hash=True)
    # Verify downloaded/cached bytes against the official filename prefix.
    digest = sha256(cache)
    if not digest.startswith(cache.stem.rsplit('-',1)[-1]):
        raise ValueError('Cached transfer weights checksum mismatch')
    return state, {'source': weights.url, 'sha256': digest, 'weights': str(weights)}


def fit_candidate(model, train_loader, val_loader, mapping, config, folder, epoch_limit, initial=None, patience=5, device=None):
    """Latest atomic checkpoint is authoritative; derived files are restored on resume."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    if (folder.parent/'selection.json').exists():
        raise RuntimeError('Selection frozen; training no longer allowed in this run')
    latest_path = folder/'last_checkpoint.pth'
    recovered = recover_checkpoint(folder)
    state = recovered if recovered is not None else initial
    names = [mapping['index_to_class'][str(i)] for i in range(38)]
    device = torch.device(device or 'cpu')
    model.to(device); lr = float(config['learning_rate'])
    stopper = EarlyStopping(patience=patience)
    history = []
    if state is not None:
        if recovered is not None and state['continuation_config'] != config:
            raise ValueError('Resume configuration differs')
        optimizer = validate_optimizer(model, state, lr)
        history = list(state['history']); stopper.load_state_dict(state['early_stopping'])
        if stopper.patience != patience or [r['epoch'] for r in history] != list(range(1,int(state['epoch'])+1)):
            raise ValueError('Checkpoint history or early stopping mismatch')
        rng_mode = restore_rng(state['rng_state'], train_loader, device)
        print(f'Resuming completed epoch {state["epoch"]} on {device}: {rng_mode}', flush=True)
        best = {k:v.detach().cpu().clone() for k,v in state['best_model_state_dict'].items()}
    else:
        optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad), lr=lr)
        best = None
    criterion = nn.CrossEntropyLoss()

    def persist(epoch, commit=True):
        payload = {'epoch':epoch, 'model_state_dict':model.state_dict(), 'optimizer_state_dict':optimizer.state_dict(),
                   'best_model_state_dict':best, 'early_stopping':stopper.state_dict(), 'history':history,
                   'rng_state':capture_rng(train_loader, device), 'continuation_config':config,
                   'training_device':str(device)}
        if commit:
            commit_epoch(folder,payload)
        save_torch(latest_path,cpu_state(payload))
        save_torch(folder/'best_model.pth',{'model_state_dict':best,'epoch':stopper.best_epoch,'config':config})
        write_json(folder/'training_history.json',history)
        import pandas as pd
        atomic_write(folder/'training_history.csv',lambda p:pd.DataFrame(history).to_csv(p,index=False))

    if state is not None:
        persist(int(state['epoch']), commit=not (folder/'epochs'/f"epoch_{int(state['epoch']):04d}.json").exists())  # recover derived files
    if epoch_limit < len(history):
        raise ValueError('Epoch limit precedes completed epochs')
    for epoch in range(len(history)+1,epoch_limit+1):
        if stopper.bad_epochs >= patience:
            break
        started=time.perf_counter()
        train=train_one_epoch(model,train_loader,optimizer,criterion,device,epoch)
        tm=classification_metrics(train['y_true'],train['y_pred'],38,names)
        val=evaluate_model(model,val_loader,criterion,device,38,names,mapping['class_to_crop'],mapping['index_to_class'])
        elapsed=time.perf_counter()-started
        improved, stop=stopper.update(epoch,val['macro_f1'],val['accuracy'],val['loss'])
        if improved:
            best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
        record={'epoch':epoch,'train_loss':train['loss'],'val_loss':val['loss'],'epoch_seconds':elapsed,
                'elapsed_seconds':sum(float(r['epoch_seconds']) for r in history)+elapsed,
                'training_device':str(device),'best_epoch_so_far':stopper.best_epoch,'checkpoint_improved':improved,'learning_rate':lr}
        for metric in ('accuracy','macro_precision','macro_recall','macro_f1','weighted_f1','balanced_accuracy'):
            record['train_'+metric]=tm[metric]; record['val_'+metric]=val[metric]
        record['val_crop_accuracy']=val['crop_level_accuracy']
        record['estimated_remaining_seconds']=(epoch_limit-epoch)*float(np.mean([r['epoch_seconds'] for r in history[-4:] if r.get('training_device') == str(device)]+[elapsed]))
        history.append(record);persist(epoch)
        print(f'{folder.name} epoch {epoch}/{epoch_limit}: macro-F1={val["macro_f1"]:.4f}, best epoch={stopper.best_epoch}, ETA={record["estimated_remaining_seconds"]/3600:.2f} h',flush=True)
        if stop: break
    if best is None:
        raise RuntimeError('No candidate checkpoint produced')
    return {'best_epoch':stopper.best_epoch,'macro_f1':stopper.best_macro_f1,'accuracy':stopper.best_accuracy,
            'loss':stopper.best_val_loss,'completed_epoch':len(history),'stopped_early':stopper.bad_epochs>=patience}


def grad_cam(model, layer, image):
    """Predicted-class Grad-CAM, including frozen feature extractors."""
    activation = []
    handle = layer.register_forward_hook(lambda _m,_i,out:activation.append(out))
    try:
        model.eval()
        x=image.unsqueeze(0).to(next(model.parameters()).device).detach().clone().requires_grad_(True)
        logits=model(x); pred=int(logits.argmax(1).item())
        gradients=torch.autograd.grad(logits[0,pred],activation[0])[0]
        cam=(gradients.mean((2,3),keepdim=True)*activation[0]).sum(1,keepdim=True).relu()
        cam=nn.functional.interpolate(cam,size=x.shape[-2:],mode='bilinear',align_corners=False)[0,0]
        return pred,(cam/(cam.max().clamp_min(1e-12))).detach().cpu().numpy()
    finally:
        handle.remove()
