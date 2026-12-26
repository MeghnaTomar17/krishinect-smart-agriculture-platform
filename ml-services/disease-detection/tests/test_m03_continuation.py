"""Tiny synthetic tests only; never load PlantVillage or train a real model."""
import json
import random
import zipfile
import numpy as np
import sys
import tempfile
import unittest
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from m03_continuation import (atomic_write, fit_candidate, grad_cam, TransferMobileNet,
    extract_frozen_archive, recover_checkpoint, capture_rng, restore_rng, sha256)
from cnn_v1 import CustomPlantDiseaseCNN


class ContinuationTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)

    def test_atomic_write_preserves_previous_file_on_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'state.json'
            target.write_text('old')
            def interrupted(path):
                path.write_text('partial')
                raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                atomic_write(target,interrupted)
            self.assertEqual(target.read_text(),'old')
            self.assertEqual(len(list(Path(tmp).iterdir())),1)

    def test_synthetic_resume_retains_epoch_and_freeze_blocks_training(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'cnn'
            names=[f'Crop___{i}' for i in range(38)]
            mapping={'index_to_class':{str(i):n for i,n in enumerate(names)},'class_to_crop':{n:'Crop' for n in names}}
            x=torch.randn(4,3,2,2);y=torch.tensor([0,1,2,3])
            def loader():
                return DataLoader(TensorDataset(x,y),batch_size=2,shuffle=True,generator=torch.Generator().manual_seed(42))
            def model():
                return nn.Sequential(nn.Flatten(),nn.Linear(12,38))
            cfg={'learning_rate':.001,'source':'synthetic'}
            fit_candidate(model(),loader(),loader(),mapping,cfg,folder,1,patience=5)
            before=torch.load(folder/'last_checkpoint.pth',weights_only=False,map_location='cpu')
            fit_candidate(model(),loader(),loader(),mapping,cfg,folder,2,patience=5)
            after=torch.load(folder/'last_checkpoint.pth',weights_only=False,map_location='cpu')
            self.assertEqual(after['epoch'],2)
            self.assertEqual(recover_checkpoint(folder)['epoch'],2)
            marker=folder/'epochs/epoch_0002.json'
            self.assertEqual(json.loads(marker.read_text())['sha256'],sha256(marker.with_suffix('.pth')))
            # A torn latest alias does not prevent recovery from the durable epoch journal.
            (folder/'last_checkpoint.pth').write_bytes(b'interrupted alias')
            self.assertEqual(recover_checkpoint(folder)['epoch'],2)
            # A corrupt newest generation must fall back rather than restart from scratch.
            (folder/'epochs/epoch_0002.pth').write_bytes(b'interrupted epoch')
            self.assertEqual(recover_checkpoint(folder)['epoch'],1)
            fit_candidate(model(),loader(),loader(),mapping,cfg,folder,2,patience=5)
            self.assertEqual(recover_checkpoint(folder)['epoch'],2)
            self.assertEqual(after['history'][0],before['history'][0])
            self.assertEqual({int(s['step']) for s in after['optimizer_state_dict']['state'].values()},{4})
            self.assertEqual([r['epoch'] for r in json.loads((folder/'training_history.json').read_text())],[1,2])
            (folder.parent/'selection.json').write_text('{}')
            with self.assertRaises(RuntimeError):
                fit_candidate(model(),loader(),loader(),mapping,cfg,folder,3,patience=5)

    def test_zip_extraction_reuses_frozen_paths_and_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            rows=[{'relative_image_path':'Crop/a.jpg'},{'relative_image_path':'Crop/b.jpg'}]
            for i, prefix in enumerate(('', 'color/')):
                archive=root/f'images{i}.zip'
                with zipfile.ZipFile(archive,'w') as z:
                    z.writestr(prefix+'Crop/a.jpg',b'a')
                    z.writestr(prefix+'Crop/b.jpg',b'b')
                    z.writestr(prefix+'Crop/extra.jpg',b'x')
                before=sha256(archive)
                result=extract_frozen_archive(archive,root/'runtime',rows,'manifest')
                self.assertEqual((result/'Crop/a.jpg').read_bytes(),b'a')
                self.assertFalse((result/'Crop/extra.jpg').exists())
                self.assertEqual(result,extract_frozen_archive(archive,root/'runtime',rows,'manifest'))
                self.assertEqual(sha256(archive),before)
            unsafe=root/'unsafe.zip'
            with zipfile.ZipFile(unsafe,'w') as z:
                z.writestr('../escape.jpg',b'x')
            with self.assertRaises(ValueError):
                extract_frozen_archive(unsafe,root/'runtime',rows,'manifest')
            self.assertFalse((root/'escape.jpg').exists())

    def test_rng_roundtrip_cpu_and_loader(self):
        loader=DataLoader(TensorDataset(torch.zeros(2,1)),generator=torch.Generator().manual_seed(42))
        state=capture_rng(loader,torch.device('cpu'))
        def sample():
            return random.random(),np.random.rand(),torch.rand(3),torch.rand(3,generator=loader.generator)
        expected=sample()
        restore_rng(state,loader,torch.device('cpu'))
        actual=sample()
        self.assertEqual(expected[:2],actual[:2])
        self.assertTrue(all(torch.equal(a,b) for a,b in zip(expected[2:],actual[2:])))

    @unittest.skipUnless(torch.cuda.is_available(),'CUDA runtime unavailable')
    def test_gpu_resume_from_cpu_and_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'cnn'
            names=[f'Crop___{i}' for i in range(38)]
            mapping={'index_to_class':{str(i):n for i,n in enumerate(names)},'class_to_crop':{n:'Crop' for n in names}}
            x=torch.randn(4,3,2,2); y=torch.tensor([0,1,2,3])
            def loader():
                return DataLoader(TensorDataset(x,y),batch_size=2,shuffle=True,generator=torch.Generator().manual_seed(42))
            def model():
                return nn.Sequential(nn.Flatten(),nn.Linear(12,38))
            cfg={'learning_rate':.001,'source':'synthetic'}
            for epoch, device in enumerate(('cpu','cuda','cuda','cpu'),1):
                fit_candidate(model(),loader(),loader(),mapping,cfg,folder,epoch,device=device)
                state=recover_checkpoint(folder)
                self.assertEqual(state['epoch'],epoch)
                self.assertEqual({int(v['step']) for v in state['optimizer_state_dict']['state'].values()},{epoch*2})
                self.assertTrue(all(v.device.type=='cpu' for v in state['model_state_dict'].values()))
                self.assertEqual(state['rng_state']['torch_cuda'] is not None,device=='cuda')

    def test_gradcam_and_export_tensor_shapes_both_architectures(self):
        norm={'mean':[.46,.48,.41],'std':[.18,.16,.20]}
        sample=torch.randn(2,3,128,128)
        for model in (CustomPlantDiseaseCNN(38),TransferMobileNet(norm)):
            model.eval()
            pred,cam=grad_cam(model,model.features[-1],sample[0])
            self.assertTrue(0<=pred<38)
            self.assertEqual(cam.shape,(128,128))
            self.assertTrue(torch.isfinite(torch.from_numpy(cam)).all())
            with torch.inference_mode():
                traced=torch.jit.trace(model,sample[:1],check_trace=True)
                self.assertTrue(torch.allclose(model(sample),traced(sample),rtol=1e-4,atol=1e-5))


if __name__=='__main__':
    unittest.main()
