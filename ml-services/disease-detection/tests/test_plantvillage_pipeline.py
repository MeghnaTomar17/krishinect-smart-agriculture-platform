import csv, tempfile, unittest, sys
from pathlib import Path
import torch
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from plantvillage_pipeline import (class_mappings,assign_splits,open_rgb,resize_rgb,streaming_channel_stats,image_transform,PlantVillageDataset,make_dataloaders,validate_split_manifest,filter_eligible)
class PipelineTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.data=self.root/'raw'; self.data.mkdir()
 def tearDown(self): self.tmp.cleanup()
 def test_stable_mappings(self):
  a=class_mappings(['Tomato___healthy','Apple___healthy']); b=class_mappings(['Apple___healthy','Tomato___healthy']); self.assertEqual(a,b); self.assertEqual(len(a['class_to_index']),2); self.assertTrue(a['class_is_healthy']['Apple___healthy'])
 def test_eligibility_filter_never_reinstates_quarantined_rows(self):
  rows=[{'relative_image_path':'a','training_eligibility_status':'eligible'},{'relative_image_path':'b','training_eligibility_status':'unresolved_review'},{'relative_image_path':'c','training_eligibility_status':'redundant_exact_duplicate'}]
  self.assertEqual([r['relative_image_path'] for r in filter_eligible(rows)],['a'])
  with self.assertRaisesRegex(ValueError,'Unknown eligibility'): filter_eligible([{'training_eligibility_status':'other'}])
 def test_split_complete_disjoint_deterministic_grouped_and_stratified(self):
  rows=[]
  for c in ('A___healthy','B___spot'):
   for i in range(20): rows.append({'relative_image_path':f'{c}/{i}.png','original_class_label':c,'training_eligibility_status':'eligible'})
  groups={'A___healthy/0.png':'g0','A___healthy/1.png':'g0'}
  a=assign_splits(rows,groups); b=assign_splits(rows,groups)
  self.assertEqual(a,b); self.assertEqual(len(a),40); self.assertEqual(len({x['relative_image_path'] for x in a}),40)
  self.assertEqual({s for x in a if x['relative_image_path'].endswith('/0.png') for s in [x['split']]},{s for x in a if x['relative_image_path'].endswith('/1.png') for s in [x['split']]})
  for c in ('A___healthy','B___spot'): self.assertEqual({x['split'] for x in a if x['original_class_label']==c},{'train','validation','test'})
 def test_split_hash_isolation_and_manifest_validation(self):
  rows=[{'relative_image_path':'a.png','original_class_label':'C___healthy','split':'train','group_id':'a','sha256':'same'}, {'relative_image_path':'b.png','original_class_label':'C___healthy','split':'test','group_id':'b','sha256':'same'}]
  with self.assertRaisesRegex(ValueError,'exact image hash crosses splits'): validate_split_manifest(rows)
  rows[1]['sha256']='different'
  with self.assertRaisesRegex(ValueError,'missing from a split'): validate_split_manifest(rows,expected_classes={'C___healthy'})
  rows.append({'relative_image_path':'c.png','original_class_label':'C___healthy','split':'validation','group_id':'c','sha256':'third'})
  self.assertEqual(validate_split_manifest(rows)['unique_path_count'],3)
 def test_rgb_and_rgba_modes(self):
  rgba=Image.new('RGBA',(3,2),(255,0,0,128)); rgba.save(self.data/'alpha.png')
  rgb=open_rgb(self.data/'alpha.png'); self.assertEqual(rgb.mode,'RGB'); self.assertEqual(rgb.getpixel((0,0)),(255,127,127)); self.assertEqual(resize_rgb(rgb).size,(128,128))
 def test_dataset_stats_and_loaders(self):
  rows=[]
  for i in range(6):
   p=self.data/f'{i}.png'; Image.new('RGB',(8,8),(i*20,40+i*2,80+i*3)).save(p)
   rows.append({'relative_image_path':p.name,'original_class_label':'A___healthy','class_index':0,'split':['train','train','train','validation','test','test'][i],'group_id':str(i),'sha256':str(i)})
  manifest=self.root/'split.csv'
  with manifest.open('w',newline='',encoding='utf-8') as f: w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
  train=[r for r in rows if r['split']=='train']; stats=streaming_channel_stats(train,self.data)
  self.assertEqual(len(stats['mean']),3); self.assertGreater(stats['std'][0],0); self.assertAlmostEqual(stats['mean'][0],(0+20/255+40/255)/3,places=6)
  transform=image_transform(stats['mean'],stats['std']); ds=PlantVillageDataset(manifest,self.data,{'A___healthy':0},'train',transform,True)
  x,y,meta=ds[0]; self.assertEqual(tuple(x.shape),(3,128,128)); self.assertEqual(x.dtype,torch.float32); self.assertEqual(y.dtype,torch.long); self.assertEqual(meta['split'],'train')
  loaders=make_dataloaders(manifest,self.data,{'A___healthy':0},stats['mean'],stats['std'],batch_size=2,num_workers=0)
  for loader in loaders.values():
   xb,yb=next(iter(loader)); self.assertEqual(xb.shape[1:],(3,128,128)); self.assertEqual(yb.dtype,torch.long)
 def test_missing_path_informative(self):
  manifest=self.root/'s.csv'
  with manifest.open('w',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=['relative_image_path','original_class_label','split']); w.writeheader(); w.writerow({'relative_image_path':'missing.jpg','original_class_label':'A___healthy','split':'train'})
  ds=PlantVillageDataset(manifest,self.data,{'A___healthy':0},'train')
  with self.assertRaisesRegex(FileNotFoundError,'Manifest image is missing'): ds[0]
if __name__=='__main__': unittest.main()
