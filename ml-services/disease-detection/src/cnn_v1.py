"""CNN-V1 architecture, training, metrics, checkpointing, and validation helpers."""
from __future__ import annotations
import csv, json, math, random, time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
import numpy as np
import torch
from torch import nn
from tqdm.auto import tqdm

class ConvBlock(nn.Sequential):
    """Conv2d -> BatchNorm -> ReLU -> 2x2 max pool."""
    def __init__(self, in_channels:int, out_channels:int):
        super().__init__(
            nn.Conv2d(in_channels,out_channels,kernel_size=3,stride=1,padding=1,bias=True),
            nn.BatchNorm2d(out_channels), nn.ReLU(inplace=True), nn.MaxPool2d(kernel_size=2,stride=2)
        )

class CustomPlantDiseaseCNN(nn.Module):
    """Four-block CNN returning unnormalized class logits."""
    def __init__(self,num_classes:int=38,dropout:float=0.3):
        super().__init__()
        if num_classes<2: raise ValueError("num_classes must be at least 2")
        self.num_classes=int(num_classes); self.dropout_probability=float(dropout)
        self.features=nn.Sequential(ConvBlock(3,32),ConvBlock(32,64),ConvBlock(64,128),ConvBlock(128,256))
        self.pool=nn.AdaptiveAvgPool2d((1,1))
        self.classifier=nn.Sequential(nn.Flatten(),nn.Linear(256,128),nn.ReLU(inplace=True),nn.Dropout(dropout),nn.Linear(128,num_classes))
        self.reset_parameters()
    def reset_parameters(self)->None:
        # Kaiming normal is matched to ReLU for convolutions and the hidden layer;
        # the final logits layer uses Xavier uniform. BatchNorm starts as identity.
        for module in self.modules():
            if isinstance(module,nn.Conv2d):
                nn.init.kaiming_normal_(module.weight,mode="fan_out",nonlinearity="relu")
                if module.bias is not None: nn.init.zeros_(module.bias)
            elif isinstance(module,nn.BatchNorm2d):
                nn.init.ones_(module.weight); nn.init.zeros_(module.bias)
            elif isinstance(module,nn.Linear):
                if module.out_features==self.num_classes: nn.init.xavier_uniform_(module.weight)
                else: nn.init.kaiming_normal_(module.weight,nonlinearity="relu")
                nn.init.zeros_(module.bias)
    def forward_features(self,x:torch.Tensor)->torch.Tensor:
        return self.features(x)
    def forward(self,x:torch.Tensor)->torch.Tensor:
        return self.classifier(self.pool(self.forward_features(x)))

def count_parameters(model:nn.Module)->dict[str,int]:
    total=sum(p.numel() for p in model.parameters())
    trainable=sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {"total_parameters":int(total),"trainable_parameters":int(trainable),"non_trainable_parameters":int(total-trainable)}

def seed_everything(seed:int,deterministic:bool=True)->None:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(seed)
    if hasattr(torch.backends,"cudnn"):
        torch.backends.cudnn.deterministic=bool(deterministic); torch.backends.cudnn.benchmark=False

def classification_metrics(y_true:Iterable[int],y_pred:Iterable[int],num_classes:int,class_names:list[str]|None=None)->dict[str,Any]:
    """Single-label multiclass metrics over a fixed complete class index space."""
    truth=np.asarray(list(y_true),dtype=np.int64); pred=np.asarray(list(y_pred),dtype=np.int64)
    if truth.shape!=pred.shape or truth.size==0: raise ValueError("y_true and y_pred must be non-empty vectors with equal length")
    if np.any((truth<0)|(truth>=num_classes)) or np.any((pred<0)|(pred>=num_classes)): raise ValueError("Class index outside configured range")
    matrix=np.zeros((num_classes,num_classes),dtype=np.int64); np.add.at(matrix,(truth,pred),1)
    support=matrix.sum(axis=1); predicted=matrix.sum(axis=0); tp=np.diag(matrix)
    precision=np.divide(tp,predicted,out=np.zeros(num_classes,dtype=float),where=predicted>0)
    recall=np.divide(tp,support,out=np.zeros(num_classes,dtype=float),where=support>0)
    f1=np.divide(2*precision*recall,precision+recall,out=np.zeros(num_classes,dtype=float),where=(precision+recall)>0)
    names=class_names or [str(i) for i in range(num_classes)]
    if len(names)!=num_classes: raise ValueError("class_names length must equal num_classes")
    per_class=[{"class_index":i,"class_name":names[i],"precision":float(precision[i]),"recall":float(recall[i]),"f1":float(f1[i]),"support":int(support[i])} for i in range(num_classes)]
    total=int(support.sum()); accuracy=float(tp.sum()/total)
    return {"accuracy":accuracy,"macro_precision":float(precision.mean()),"macro_recall":float(recall.mean()),"macro_f1":float(f1.mean()),"weighted_f1":float(np.average(f1,weights=support)) if total else 0.0,"balanced_accuracy":float(recall.mean()),"per_class":per_class,"confusion_matrix":matrix.tolist(),"support_total":total}

def crop_accuracy(y_true:Iterable[int],y_pred:Iterable[int],index_to_class:dict[str,str],class_to_crop:dict[str,str])->float:
    truth=list(y_true); pred=list(y_pred)
    if not truth or len(truth)!=len(pred): raise ValueError("crop accuracy requires equal non-empty vectors")
    def crop(i:int)->str: return class_to_crop[index_to_class[str(int(i))]]
    return float(np.mean([crop(a)==crop(b) for a,b in zip(truth,pred)]))

@dataclass
class EarlyStopping:
    patience:int=5
    best_macro_f1:float=-math.inf
    best_accuracy:float=-math.inf
    best_val_loss:float=math.inf
    best_epoch:int=0
    bad_epochs:int=0
    def update(self,epoch:int,macro_f1:float,accuracy:float,val_loss:float)->tuple[bool,bool]:
        """Return (improved, should_stop). Exact ties retain the earlier epoch."""
        key=(float(macro_f1),float(accuracy),-float(val_loss))
        best=(self.best_macro_f1,self.best_accuracy,-self.best_val_loss)
        improved=key>best
        if improved:
            self.best_macro_f1=float(macro_f1); self.best_accuracy=float(accuracy); self.best_val_loss=float(val_loss)
            self.best_epoch=int(epoch); self.bad_epochs=0
        else: self.bad_epochs+=1
        return improved,self.bad_epochs>=self.patience
    def state_dict(self)->dict[str,Any]: return self.__dict__.copy()
    def load_state_dict(self,state:dict[str,Any])->None:
        for key in self.__dict__: setattr(self,key,state[key])

def _finite(t:torch.Tensor)->bool: return bool(torch.isfinite(t).all().item())
def _metric_payload(y_true:list[int],y_pred:list[int],num_classes:int,class_names:list[str],class_to_crop:dict[str,str],index_to_class:dict[str,str])->dict[str,Any]:
    result=classification_metrics(y_true,y_pred,num_classes,class_names)
    result["crop_level_accuracy"]=crop_accuracy(y_true,y_pred,index_to_class,class_to_crop)
    return result

def train_one_epoch(model:nn.Module,loader,optimizer,criterion,device:torch.device,epoch:int|None=None)->dict[str,Any]:
    model.train(); total_loss=0.0; total=0; ys=[]; ps=[]
    bar=tqdm(loader,desc=f"Train {epoch}" if epoch is not None else "Train",leave=False)
    for images,labels in bar:
        images=images.to(device,non_blocking=(device.type=="cuda")); labels=labels.to(device,non_blocking=(device.type=="cuda"))
        optimizer.zero_grad(set_to_none=True); logits=model(images)
        if not _finite(logits): raise FloatingPointError("Non-finite model logits detected; stopping training")
        loss=criterion(logits,labels)
        if not _finite(loss): raise FloatingPointError("Non-finite training loss detected; stopping training")
        loss.backward()
        if any(p.grad is not None and not _finite(p.grad) for p in model.parameters()): raise FloatingPointError("Non-finite gradient detected; stopping training")
        optimizer.step(); n=labels.size(0); total_loss+=float(loss.detach())*n; total+=n
        ys.extend(labels.detach().cpu().tolist()); ps.extend(logits.detach().argmax(1).cpu().tolist())
        bar.set_postfix(loss=f"{total_loss/max(total,1):.4f}")
    return {"loss":total_loss/total,"y_true":ys,"y_pred":ps,"samples":total}

@torch.no_grad()
def evaluate_model(model:nn.Module,loader,criterion,device:torch.device,num_classes:int,class_names:list[str],class_to_crop:dict[str,str],index_to_class:dict[str,str],return_predictions:bool=False)->dict[str,Any]:
    model.eval(); total_loss=0.0; total=0; ys=[]; ps=[]; probs=[]; paths=[]
    dataset=getattr(loader,"dataset",None); rows=getattr(dataset,"rows",None)
    for batch_idx,(images,labels) in enumerate(tqdm(loader,desc="Validation",leave=False)):
        images=images.to(device,non_blocking=(device.type=="cuda")); labels=labels.to(device,non_blocking=(device.type=="cuda"))
        logits=model(images)
        if not _finite(logits): raise FloatingPointError("Non-finite validation logits detected")
        loss=criterion(logits,labels)
        if not _finite(loss): raise FloatingPointError("Non-finite validation loss detected")
        n=labels.size(0); total_loss+=float(loss)*n; total+=n
        pred=logits.argmax(1); ys.extend(labels.cpu().tolist()); ps.extend(pred.cpu().tolist())
        probs.extend(torch.softmax(logits,dim=1).max(dim=1).values.cpu().tolist())
        if return_predictions and rows is not None:
            start=batch_idx*loader.batch_size; paths.extend(r["relative_image_path"] for r in rows[start:start+n])
    result=_metric_payload(ys,ps,num_classes,class_names,class_to_crop,index_to_class)
    result["loss"]=total_loss/total; result["y_true"]=ys; result["y_pred"]=ps
    if return_predictions:
        result["predictions"]=[{"relative_image_path":paths[i] if i<len(paths) else "","true_index":ys[i],"predicted_index":ps[i],"true_label":class_names[ys[i]],"predicted_label":class_names[ps[i]],"max_softmax_score":float(probs[i]),"correct":ys[i]==ps[i]} for i in range(len(ys))]
    return result

def _rng_state(train_loader)->dict[str,Any]:
    return {"python":random.getstate(),"numpy":np.random.get_state(),"torch_cpu":torch.get_rng_state(),"torch_cuda":torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,"loader_generator":train_loader.generator.get_state() if getattr(train_loader,"generator",None) is not None else None}
def _restore_rng(state:dict[str,Any],train_loader)->None:
    random.setstate(state["python"]); np.random.set_state(state["numpy"]); torch.set_rng_state(state["torch_cpu"])
    if state.get("torch_cuda") is not None and torch.cuda.is_available(): torch.cuda.set_rng_state_all(state["torch_cuda"])
    if state.get("loader_generator") is not None and getattr(train_loader,"generator",None) is not None: train_loader.generator.set_state(state["loader_generator"])
def save_history(history:list[dict[str,Any]],output_dir:Path)->None:
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"training_history.json").write_text(json.dumps(history,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    if history:
        fields=list(history[0])
        with (output_dir/"training_history.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(history)
def _checkpoint_payload(model,optimizer,epoch,history,stopper,config,checksums,train_loader,elapsed_before):
    return {"experiment_id":"CNN-V1","epoch":epoch,"model_state_dict":model.state_dict(),"best_model_state_dict":model.state_dict() if stopper.best_epoch==epoch else None,"optimizer_state_dict":optimizer.state_dict(),"history":history,"early_stopping":stopper.state_dict(),"config":config,"split_checksums":checksums,"rng_state":_rng_state(train_loader),"total_prior_epoch_seconds":sum(float(row["epoch_seconds"]) for row in history)}
def fit(model:nn.Module,train_loader,val_loader,config:dict[str,Any],class_names:list[str],class_to_crop:dict[str,str],index_to_class:dict[str,str],device:torch.device,output_dir:Path,split_checksums:dict[str,Any],resume_from:Path|None=None)->dict[str,Any]:
    """Train with validation-only checkpoint selection; frozen test data is never accepted."""
    output_dir=Path(output_dir); output_dir.mkdir(parents=True,exist_ok=True)
    training_config=config.get("training",config)
    learning_rate=float(training_config["learning_rate"])
    max_epochs=int(training_config["max_epochs"])
    criterion=nn.CrossEntropyLoss(); optimizer=torch.optim.Adam(model.parameters(),lr=learning_rate)
    stopper=EarlyStopping(patience=int(training_config["early_stopping_patience"]))
    history=[]; start_epoch=1; prior_elapsed=0.0
    if resume_from is not None:
        checkpoint=torch.load(Path(resume_from),map_location=device,weights_only=False)
        if checkpoint.get("experiment_id")!="CNN-V1" or checkpoint.get("split_checksums")!=split_checksums: raise ValueError("Resume checkpoint belongs to another experiment or split revision")
        saved_config=checkpoint.get("config",{})
        for key in ("model","training","dataset_version","normalization"):
            if saved_config.get(key)!=config.get(key): raise ValueError(f"Resume checkpoint configuration mismatch for {key}")
        model.load_state_dict(checkpoint["model_state_dict"]); optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        history=checkpoint["history"]; stopper.load_state_dict(checkpoint["early_stopping"]); start_epoch=int(checkpoint["epoch"])+1
        prior_elapsed=sum(float(r["epoch_seconds"]) for r in history)
        if checkpoint.get("rng_state"): _restore_rng(checkpoint["rng_state"],train_loader)
        if checkpoint.get("best_model_state_dict") is not None:
            torch.save({"experiment_id":"CNN-V1","epoch":stopper.best_epoch,"model_state_dict":checkpoint["best_model_state_dict"],"config":config,"split_checksums":split_checksums},output_dir/"best_model.pth")
    started=time.perf_counter(); stopped_early=False
    for epoch in range(start_epoch,max_epochs+1):
        epoch_started=time.perf_counter(); train_raw=train_one_epoch(model,train_loader,optimizer,criterion,device,epoch)
        train_metrics=_metric_payload(train_raw["y_true"],train_raw["y_pred"],len(class_names),class_names,class_to_crop,index_to_class)
        val=evaluate_model(model,val_loader,criterion,device,len(class_names),class_names,class_to_crop,index_to_class)
        epoch_seconds=time.perf_counter()-epoch_started; elapsed=prior_elapsed+(time.perf_counter()-started)
        lr=float(optimizer.param_groups[0]["lr"]); improved,should_stop=stopper.update(epoch,val["macro_f1"],val["accuracy"],val["loss"])
        recent=history[-4:]+[{"epoch_seconds":epoch_seconds}]; avg_epoch=float(np.mean([r["epoch_seconds"] for r in recent])); eta=max(0,max_epochs-epoch)*avg_epoch
        record={"epoch":epoch,"train_loss":train_raw["loss"],"train_accuracy":train_metrics["accuracy"],"train_macro_precision":train_metrics["macro_precision"],"train_macro_recall":train_metrics["macro_recall"],"train_macro_f1":train_metrics["macro_f1"],"train_weighted_f1":train_metrics["weighted_f1"],"train_balanced_accuracy":train_metrics["balanced_accuracy"],"val_loss":val["loss"],"val_accuracy":val["accuracy"],"val_macro_precision":val["macro_precision"],"val_macro_recall":val["macro_recall"],"val_macro_f1":val["macro_f1"],"val_weighted_f1":val["weighted_f1"],"val_balanced_accuracy":val["balanced_accuracy"],"val_crop_accuracy":val["crop_level_accuracy"],"learning_rate":lr,"epoch_seconds":epoch_seconds,"elapsed_seconds":elapsed,"estimated_remaining_seconds":eta,"best_epoch_so_far":stopper.best_epoch,"checkpoint_improved":improved}
        history.append(record); save_history(history,output_dir)
        if improved:
            torch.save({"experiment_id":"CNN-V1","epoch":epoch,"model_state_dict":model.state_dict(),"config":config,"split_checksums":split_checksums,"selection_metric":"validation_macro_f1","selection_tie_break":"higher validation accuracy, then lower validation loss, then earlier epoch"},output_dir/"best_model.pth")
        payload=_checkpoint_payload(model,optimizer,epoch,history,stopper,config,split_checksums,train_loader,prior_elapsed)
        payload["best_model_state_dict"]=torch.load(output_dir/"best_model.pth",map_location="cpu",weights_only=False)["model_state_dict"]
        torch.save(payload,output_dir/"last_checkpoint.pth")
        print(f"Epoch {epoch}/{max_epochs} train_loss={record['train_loss']:.4f} val_loss={record['val_loss']:.4f} val_macro_f1={record['val_macro_f1']:.4f} best={stopper.best_epoch} duration={epoch_seconds:.1f}s ETA~{eta/60:.1f}m")
        if should_stop: stopped_early=True; print(f"Early stopping after {stopper.bad_epochs} non-improving epochs."); break
    return {"history":history,"best_epoch":stopper.best_epoch,"stopped_early":stopped_early,"elapsed_seconds":prior_elapsed+(time.perf_counter()-started),"best_checkpoint":output_dir/"best_model.pth","latest_checkpoint":output_dir/"last_checkpoint.pth"}

def load_best_model(model:nn.Module,path:Path,device:torch.device)->dict[str,Any]:
    payload=torch.load(path,map_location=device,weights_only=False); model.load_state_dict(payload["model_state_dict"]); model.to(device); return payload
