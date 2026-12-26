import sys, tempfile, unittest
from pathlib import Path
import torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from cnn_v1 import (CustomPlantDiseaseCNN,count_parameters,classification_metrics,crop_accuracy,EarlyStopping,save_history,load_best_model,fit)

class CNNV1Tests(unittest.TestCase):
 def test_architecture_shapes_parameters_and_logits(self):
  model=CustomPlantDiseaseCNN(num_classes=38,dropout=.3).eval()
  x=torch.randn(2,3,128,128)
  with torch.no_grad(): features=model.forward_features(x); y=model(x); single=model(torch.randn(1,3,128,128))
  self.assertEqual(tuple(features.shape),(2,256,8,8)); self.assertEqual(tuple(y.shape),(2,38)); self.assertEqual(tuple(single.shape),(1,38))
  self.assertTrue(torch.isfinite(y).all()); self.assertEqual(count_parameters(model),{'total_parameters':427174,'trainable_parameters':427174,'non_trainable_parameters':0})
  self.assertNotIsInstance(model(x),nn.Softmax)
 def test_loss_and_gradient_flow(self):
  model=CustomPlantDiseaseCNN(num_classes=4); x=torch.randn(2,3,128,128); labels=torch.tensor([0,3])
  loss=nn.CrossEntropyLoss()(model(x),labels); loss.backward()
  self.assertTrue(torch.isfinite(loss)); self.assertTrue(any(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()))
 def test_metrics_fixed_label_space_and_crop_accuracy(self):
  names=['Apple___a','Apple___b','Potato___healthy']
  m=classification_metrics([0,0,1,1,2,2],[0,1,1,1,0,2],3,names)
  self.assertAlmostEqual(m['accuracy'],4/6); self.assertAlmostEqual(m['balanced_accuracy'],2/3); self.assertEqual(len(m['per_class']),3); self.assertEqual(m['per_class'][2]['support'],2)
  self.assertAlmostEqual(crop_accuracy([0,0,1,1,2,2],[0,1,1,1,0,2],{str(i):n for i,n in enumerate(names)},{n:n.split('___')[0] for n in names}),5/6)
 def test_early_stopping_tie_break_and_patience(self):
  stop=EarlyStopping(patience=2)
  self.assertEqual(stop.update(1,.5,.6,.9),(True,False))
  self.assertEqual(stop.update(2,.5,.7,.9),(True,False)) # higher accuracy breaks F1 tie
  self.assertEqual(stop.update(3,.5,.7,.9),(False,False)) # exact tie keeps earlier epoch
  self.assertEqual(stop.update(4,.4,.9,.1),(False,True)); self.assertEqual(stop.best_epoch,2)
 def test_synthetic_single_epoch_writes_resume_checkpoints(self):
  with tempfile.TemporaryDirectory() as tmp:
   x=torch.randn(2,3,128,128); y=torch.tensor([0,1]); loader=DataLoader(TensorDataset(x,y),batch_size=2,shuffle=False,generator=torch.Generator().manual_seed(42))
   model=CustomPlantDiseaseCNN(num_classes=2,dropout=.3)
   config={'experiment_id':'CNN-V1','dataset_version':'synthetic','normalization':{'mean':[0,0,0]},'model':{'num_classes':2},'training':{'learning_rate':.001,'max_epochs':1,'early_stopping_patience':2}}
   result=fit(model,loader,loader,config,['A___x','B___y'],{'A___x':'A','B___y':'B'},{'0':'A___x','1':'B___y'},torch.device('cpu'),Path(tmp),{'train':'synthetic'})
   self.assertEqual(result['best_epoch'],1); self.assertTrue((Path(tmp)/'best_model.pth').is_file()); self.assertTrue((Path(tmp)/'last_checkpoint.pth').is_file())
   self.assertTrue((Path(tmp)/'training_history.csv').is_file()); self.assertEqual(len(result['history']),1)
 def test_checkpoint_roundtrip_and_history_serialization(self):
  with tempfile.TemporaryDirectory() as tmp:
   out=Path(tmp); model=CustomPlantDiseaseCNN(num_classes=3).eval(); x=torch.randn(1,3,128,128)
   with torch.no_grad(): expected=model(x)
   path=out/'best_model.pth'; torch.save({'experiment_id':'CNN-V1','epoch':2,'model_state_dict':model.state_dict(),'config':{'seed':42},'split_checksums':{'test':'abc'}},path)
   restored=CustomPlantDiseaseCNN(num_classes=3).eval(); info=load_best_model(restored,path,torch.device('cpu'))
   with torch.no_grad(): actual=restored(x)
   self.assertEqual(info['epoch'],2); self.assertTrue(torch.equal(expected,actual))
   history=[{'epoch':1,'train_loss':1.2,'val_macro_f1':.3}]; save_history(history,out)
   self.assertTrue((out/'training_history.csv').is_file()); self.assertIn('val_macro_f1',(out/'training_history.json').read_text())
if __name__=='__main__': unittest.main()
