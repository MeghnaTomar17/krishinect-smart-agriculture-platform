"""Leakage-aware PlantVillage splits and lazy PyTorch input pipeline."""
from __future__ import annotations
import csv, hashlib, json, random
from collections import defaultdict
from pathlib import Path
from typing import Any
import numpy as np
import torch
from PIL import Image, ImageOps
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from torchvision.transforms import InterpolationMode

IMAGE_SIZE=(128,128)
SEED=42
RATIOS={"train":0.70,"validation":0.15,"test":0.15}

def read_csv(path: Path) -> list[dict[str,str]]:
    with Path(path).open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def write_csv(path:Path, rows:list[dict[str,Any]]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows)
def class_mappings(labels:list[str]) -> dict[str,Any]:
    ordered=sorted(set(labels),key=lambda s:(s.casefold(),s))
    c2i={name:i for i,name in enumerate(ordered)}
    c2crop={}; c2disease={}; healthy={}
    for label in ordered:
        if "___" not in label: raise ValueError(f"Invalid PlantVillage label: {label}")
        crop,disease=label.split("___",1); c2crop[label]=crop; c2disease[label]=disease
        healthy[label]=disease.casefold()=="healthy"
    return {"class_to_index":c2i,"index_to_class":{str(i):c for c,i in c2i.items()},"class_to_crop":c2crop,"class_to_disease":c2disease,"class_is_healthy":healthy,"class_health_status":{name:("healthy" if value else "diseased") for name,value in healthy.items()}}
def filter_eligible(rows:list[dict[str,str]])->list[dict[str,str]]:
    """Return only explicitly eligible manifest rows; never promote quarantine statuses."""
    allowed={"eligible","unresolved_review","redundant_exact_duplicate"}
    unknown=sorted({r.get("training_eligibility_status","") for r in rows}-allowed)
    if unknown: raise ValueError(f"Unknown eligibility status values: {unknown}")
    return [r for r in rows if r.get("training_eligibility_status")=="eligible"]

def assign_splits(eligible:list[dict[str,str]], groups:dict[str,str]|None=None, seed:int=SEED)->list[dict[str,Any]]:
    """Per-class seeded group allocation; each supported group stays intact."""
    groups=groups or {}; by_class=defaultdict(list)
    for row in eligible: by_class[row["original_class_label"]].append(row)
    group_classes=defaultdict(set)
    for row in eligible:
        group_classes[groups.get(row["relative_image_path"],"PATH:"+row["relative_image_path"])].add(row["original_class_label"])
    cross_class=[gid for gid,labels in group_classes.items() if len(labels)>1]
    if cross_class: raise ValueError(f"Grouping constraints cross class labels: {cross_class[:5]}")
    output=[]; rng=random.Random(seed)
    for label in sorted(by_class,key=lambda s:(s.casefold(),s)):
        units=defaultdict(list)
        for row in by_class[label]: units[groups.get(row["relative_image_path"],"PATH:"+row["relative_image_path"])].append(row)
        units_list=sorted(units.items()); rng.shuffle(units_list)
        # Greedily fill the most under-target split; preserve groups.
        counts={s:0 for s in RATIOS}; targets={s:len(by_class[label])*v for s,v in RATIOS.items()}
        for gid,members in sorted(units_list,key=lambda x:-len(x[1])):
            split=max(RATIOS,key=lambda s:(targets[s]-counts[s],-list(RATIOS).index(s)))
            for row in members: output.append({**row,"split":split,"group_id":gid})
            counts[split]+=len(members)
    output.sort(key=lambda x:(x["relative_image_path"].casefold(),x["relative_image_path"]))
    return output
def validate_split_manifest(rows:list[dict[str,Any]],expected_paths:set[str]|None=None,expected_classes:set[str]|None=None)->dict[str,int]:
    """Fail closed on incomplete paths, class omissions, duplicate leakage, or group crossings."""
    paths=[str(r["relative_image_path"]) for r in rows]
    if len(paths)!=len(set(paths)): raise ValueError("Split manifest contains duplicate image paths")
    if expected_paths is not None and set(paths)!=expected_paths:
        raise ValueError(f"Split path set differs: missing={len(expected_paths-set(paths))}, extra={len(set(paths)-expected_paths)}")
    valid=set(RATIOS)
    if any(r.get("split") not in valid for r in rows): raise ValueError("Manifest contains an unknown split name")
    group_splits=defaultdict(set); hash_splits=defaultdict(set); class_splits=defaultdict(set)
    for r in rows:
        group_splits[str(r.get("group_id",r["relative_image_path"]))].add(r["split"])
        digest=str(r.get("sha256") or "")
        if digest: hash_splits[digest].add(r["split"])
        class_splits[str(r["original_class_label"])].add(r["split"])
    if any(len(splits)>1 for splits in group_splits.values()): raise ValueError("A related-image group crosses splits")
    if any(len(splits)>1 for splits in hash_splits.values()): raise ValueError("An exact image hash crosses splits")
    required=expected_classes if expected_classes is not None else set(class_splits)
    missing={c:sorted(valid-class_splits.get(c,set())) for c in required if class_splits.get(c,set())!=valid}
    if missing: raise ValueError(f"Classes missing from a split: {missing}")
    return {"row_count":len(rows),"unique_path_count":len(set(paths)),"group_count":len(group_splits),"class_count":len(class_splits)}

def sha256_bytes(data:bytes)->str: return hashlib.sha256(data).hexdigest()
def manifest_checksum(rows:list[dict[str,Any]])->str:
    columns=["relative_image_path","original_class_label","class_index","split","group_id","sha256"]
    lines=[",".join(columns)]
    import io
    s=io.StringIO(newline=""); w=csv.writer(s,lineterminator="\n"); w.writerow(columns)
    for r in rows: w.writerow([r.get(k,"") for k in columns])
    return sha256_bytes(s.getvalue().encode("utf-8"))
def open_rgb(path:Path)->Image.Image:
    try:
        with Image.open(path) as im:
            im.load()
            if im.mode=="RGBA" or "transparency" in im.info:
                rgba=im.convert("RGBA"); bg=Image.new("RGBA",rgba.size,(255,255,255,255)); return Image.alpha_composite(bg,rgba).convert("RGB")
            return im.convert("RGB")
    except Exception as exc: raise OSError(f"Unable to read image {path}: {exc}") from exc
def resize_rgb(image:Image.Image,size:tuple[int,int]=IMAGE_SIZE)->Image.Image:
    # Direct square resize; all audited source images are square (256x256).
    return image.resize((int(size[0]),int(size[1])),resample=Image.Resampling.BILINEAR)
def streaming_channel_stats(rows:list[dict[str,Any]],root:Path,size:tuple[int,int]=IMAGE_SIZE)->dict[str,list[float]]:
    total=np.zeros(3,dtype=np.float64); squares=np.zeros(3,dtype=np.float64); pixels=0
    import time
    started=time.monotonic()
    for index,r in enumerate(rows,1):
        arr=np.asarray(resize_rgb(open_rgb(Path(root)/r["relative_image_path"]),size),dtype=np.float32)/255.0
        arr=arr.reshape(-1,3); total+=arr.sum(0,dtype=np.float64); squares+=(arr.astype(np.float64)**2).sum(0); pixels+=len(arr)
        if index % 2000 == 0 or index == len(rows): print(f"Train statistics streamed {index:,}/{len(rows):,} images ({time.monotonic()-started:.1f}s)",flush=True)
    mean=total/pixels; std=np.sqrt(np.maximum(squares/pixels-mean**2,0.0))
    return {"mean":[float(x) for x in mean],"std":[float(x) for x in std],"pixel_count_per_channel":pixels}
def image_transform(mean:list[float],std:list[float],size:tuple[int,int]=IMAGE_SIZE):
    return transforms.Compose([transforms.Resize(size,interpolation=InterpolationMode.BILINEAR,antialias=True),transforms.ToTensor(),transforms.Normalize(mean,std)])
class PlantVillageDataset(Dataset):
    def __init__(self,manifest_path:Path|str,root:Path|str,class_to_index:dict[str,int],split:str,transform=None,return_metadata:bool=False):
        self.root=Path(root); self.transform=transform; self.return_metadata=return_metadata
        self.rows=[r for r in read_csv(Path(manifest_path)) if r["split"]==split]
        if not self.rows: raise ValueError(f"No samples found for split {split!r}")
        self.class_to_index=class_to_index
    def __len__(self): return len(self.rows)
    def __getitem__(self,index):
        row=self.rows[index]; path=self.root/row["relative_image_path"]
        if not path.is_file(): raise FileNotFoundError(f"Manifest image is missing: {path}")
        label=row["original_class_label"]
        if label not in self.class_to_index: raise ValueError(f"Unmapped class {label!r} at {path}")
        image=resize_rgb(open_rgb(path))
        tensor=self.transform(image) if self.transform else transforms.ToTensor()(image)
        y=torch.tensor(self.class_to_index[label],dtype=torch.long)
        if self.return_metadata: return tensor,y,{"path":row["relative_image_path"],"class":label,"split":row["split"]}
        return tensor,y

def make_dataloaders(manifest_path,root,class_to_index,mean,std,batch_size=32,num_workers=0,seed=SEED):
    result={}
    for split in ("train","validation","test"):
        ds=PlantVillageDataset(manifest_path,root,class_to_index,split,image_transform(mean,std))
        generator=torch.Generator().manual_seed(seed)
        result[split]=DataLoader(ds,batch_size=batch_size,shuffle=(split=="train"),num_workers=num_workers,drop_last=False,pin_memory=False,generator=generator)
    return result
