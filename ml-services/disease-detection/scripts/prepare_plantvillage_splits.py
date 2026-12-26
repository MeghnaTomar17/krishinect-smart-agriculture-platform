"""Prepare Stage 4 mappings, grouped splits, train-only stats, and smoke checks."""
from __future__ import annotations
import csv,json,sys
from collections import Counter,defaultdict
from datetime import date
from pathlib import Path
MODULE=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(MODULE/"src"))
from plantvillage_pipeline import *
RAW=MODULE/"data/raw/plantvillage/raw/color"; META=MODULE/"data/metadata"; REPORTS=MODULE/"reports"
def main():
    inv={r["relative_image_path"]:r for r in read_csv(META/"plantvillage_image_inventory.csv")}
    elig=read_csv(META/"plantvillage_training_eligibility.csv")
    states=Counter(r["training_eligibility_status"] for r in elig)
    if states!={"eligible":52448,"unresolved_review":1836,"redundant_exact_duplicate":21}: raise RuntimeError(f"Unexpected eligibility reconciliation: {states}")
    eligible=filter_eligible(elig)
    if len({r["relative_image_path"] for r in eligible})!=len(eligible): raise RuntimeError("Duplicate paths in eligible manifest")
    if any(r["relative_image_path"] not in inv for r in eligible): raise RuntimeError("Eligible manifest path absent from inventory")
    labels=sorted({r["original_class_label"] for r in eligible},key=lambda s:(s.casefold(),s))
    if len(labels)!=38: raise RuntimeError(f"Expected 38 eligible classes, found {len(labels)}")
    mapping=class_mappings(labels); c2i=mapping["class_to_index"]
    # Group all members of any provisional filename-series/leaf group together.
    leaf_path=REPORTS/"plantvillage_filename_leaf_group_manifest.csv"; group_for={}
    if leaf_path.exists():
        for row in read_csv(leaf_path):
            path=row["relative_image_path"]
            if path in {r["relative_image_path"] for r in eligible}: group_for[path]=row["filename_leaf_group_id"]
    # Exact SHA and known pHash links are independently asserted absent among eligible samples.
    bysha=defaultdict(list)
    for r in eligible: bysha[inv[r["relative_image_path"]]["sha256"]].append(r["relative_image_path"])
    exact_leaks=[g for g in bysha.values() if len(g)>1]
    if exact_leaks: raise RuntimeError(f"Eligible exact duplicate group remains: {exact_leaks[:3]}")
    candidates=[]
    for candidate_file in ("plantvillage_perceptual_review_manifest.csv","plantvillage_within_class_similarity_manifest.csv"):
        if (REPORTS/candidate_file).exists(): candidates.extend(read_csv(REPORTS/candidate_file))
    ep={r["relative_image_path"] for r in eligible}; remaining=[]
    for row in candidates:
        for side in ("left_relative_path","right_relative_path"):
            if row.get(side) in ep: remaining.append(row.get(side))
    if remaining: raise RuntimeError(f"Known similarity candidate remains eligible: {remaining[:5]}")
    splits=assign_splits(eligible,group_for,SEED)
    for row in splits:
        row["class_index"]=c2i[row["original_class_label"]]; row["sha256"]=inv[row["relative_image_path"]]["sha256"]
    # Check each supported group maps to only one split.
    group_splits=defaultdict(set)
    for row in splits: group_splits[row["group_id"]].add(row["split"])
    if any(len(v)>1 for v in group_splits.values()): raise RuntimeError("Group crossed split boundaries")
    class_splits=defaultdict(set)
    for row in splits: class_splits[row["original_class_label"]].add(row["split"])
    missing_class_splits={c:sorted(set(RATIOS)-v) for c,v in class_splits.items() if set(RATIOS)-v}
    if missing_class_splits: raise RuntimeError(f"Group sizes conflict with class representation across splits: {missing_class_splits}")
    validate_split_manifest(splits,{r["relative_image_path"] for r in eligible},set(labels))
    split_path=META/"plantvillage_split_manifest.csv"; write_csv(split_path,splits)
    (META/"plantvillage_class_mapping.json").write_text(json.dumps(mapping,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    class_counts=defaultdict(Counter)
    for r in splits: class_counts[r["original_class_label"]][r["split"]]+=1
    availability=defaultdict(Counter)
    for r in elig: availability[r["original_class_label"]][r["training_eligibility_status"]]+=1
    for label in inv.values(): availability[label["original_class_label"]]["raw_total"]+=1
    classes=[]
    for label in labels:
        raw=availability[label]["raw_total"]; eligible_n=availability[label]["eligible"]
        classes.append({"class":label,"crop":mapping["class_to_crop"][label],"disease":mapping["class_to_disease"][label],"healthy":mapping["class_is_healthy"][label],"raw_count":raw,"eligible_count":eligible_n,"unresolved_review_count":availability[label]["unresolved_review"],"redundant_exact_duplicate_count":availability[label]["redundant_exact_duplicate"],"excluded_total":raw-eligible_n,"eligible_retention_fraction":eligible_n/raw,"train":class_counts[label]["train"],"validation":class_counts[label]["validation"],"test":class_counts[label]["test"]})
    split_counts=Counter(r["split"] for r in splits)
    checks={"combined_split_manifest_sha256":manifest_checksum(splits),"split_rows":len(splits),"split_counts":dict(split_counts),"frozen_test_split_sha256":manifest_checksum([r for r in splits if r["split"]=="test"])}
    checks["per_split_sha256"]={s:manifest_checksum([r for r in splits if r["split"]==s]) for s in RATIOS}
    (REPORTS/"plantvillage_split_manifest_checksums.json").write_text(json.dumps(checks,indent=2)+"\n",encoding="utf-8")
    stats=streaming_channel_stats([r for r in splits if r["split"]=="train"],RAW)
    runtime={"dataset_id":"plantvillage_color","dataset_version":"7f7ecc7e1eaca78107e3affe7cb5abd9427e139a","eligibility_manifest":"data/metadata/plantvillage_training_eligibility.csv","split_manifest":"data/metadata/plantvillage_split_manifest.csv","class_mapping":"data/metadata/plantvillage_class_mapping.json","random_seed":SEED,"target_ratios":RATIOS,"actual_counts":dict(split_counts),"actual_ratios":{k:split_counts[k]/len(splits) for k in RATIOS},"class_count":len(labels),"class_to_index":c2i,"grouping_policy":"Filename-indicated series/Leaf candidate groups are held intact when present; they are provisional image relationships, not authenticated specimen identity. All other eligible images are singleton groups. Any exact-hash or existing pHash review candidate in eligible set stops this script.","eligible_group_count":len(group_splits),"group_member_count":sum(len(v) for v in group_splits.values()),"split_checksums":checks,"image":{"size":[128,128],"channels":["red","green","blue"],"resize":"Pillow BILINEAR direct square resize; source dimensions audit is 256x256 square; no crop or aspect distortion for current data","tensor":"float32 CHW, values initially [0,1]","normalization":{"method":"streaming population mean/std over resized train split only","mean":stats["mean"],"std":stats["std"],"pixel_count_per_channel":stats["pixel_count_per_channel"]}},"dataloader":{"batch_size":32,"num_workers":0,"pin_memory":False,"train_shuffle":True,"validation_test_shuffle":False,"drop_last":False,"worker_policy":"0 workers for Windows and low available memory; configurable"},"runtime_versions":{"python":sys.version.split()[0],"torch":__import__("torch").__version__,"torchvision":__import__("torchvision").__version__,"cuda_build":__import__("torch").version.cuda,"cuda_available":__import__("torch").cuda.is_available()}}
    (META/"plantvillage_preprocessing_config.json").write_text(json.dumps(runtime,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    summary={"stage":"4","generated_date":date.today().isoformat(),"dataset_version":runtime["dataset_version"],"raw_inventory_count":len(inv),"eligibility_counts":dict(states),"eligible_count":len(eligible),"class_count":len(labels),"class_impact":classes,"split_counts":dict(split_counts),"split_ratios":runtime["actual_ratios"],"group_count":len(group_splits),"eligible_images_in_leaf_groups":sum(1 for p in group_for if p in ep),"group_split_leaks":0,"eligible_exact_hash_duplicate_groups":0,"eligible_similarity_candidate_endpoints":0,"unresolved_images_reinstated":0,"normalization":runtime["image"]["normalization"],"integrity_baseline":"See Stage 3D inventory comparison; final Stage 4 SHA-256 comparison will be recorded in report.","config":runtime}
    (REPORTS/"plantvillage_preprocessing_summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"counts":dict(split_counts),"class_count":len(labels),"min_class":min(x["eligible_count"] for x in classes),"groups":len(group_splits),"stats":stats,"checksums":checks},indent=2))
if __name__=="__main__": main()
