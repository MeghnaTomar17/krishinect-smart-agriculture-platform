"""Build the documented, executable PlantVillage Stage 3C notebook."""
from pathlib import Path
import nbformat as nbf

cells = []
def md(s): cells.append(nbf.v4.new_markdown_cell(s.strip()))
def py(s): cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# PlantVillage Image Data Exploration — Stage 3C

This notebook audits the original RGB PlantVillage images from a pinned author-repository snapshot. It does not resize or normalize source files, create splits, augment, rebalance, delete duplicates, install PyTorch, or train a model.

License: CC BY-SA 3.0. The source authors state that diagnostic algorithms trained on these images should follow the same license. This acquisition is for personal academic and portfolio work under that condition. See the module attribution record before any public model distribution.

The scan decodes one image at a time. Near-neighbor search uses a BK-tree over unique 64-bit perceptual hashes rather than comparing every image pair.
""")
md("""
## 1. Configure paths and reproducibility

Record the source commit, selected raw/color Git tree object, paths, and sampling seed. Pinning the source and seed separates local measurements from publication facts and supports later repetition.
""")
py("""
from pathlib import Path
import json, sys, platform
from datetime import date
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image
from IPython.display import display

cwd = Path.cwd().resolve()
module_candidates = [cwd, *cwd.parents]
for base in [cwd, *cwd.parents]:
    module_candidates.extend([base / "ml-services" / "disease-detection", base / "disease-detection"])
MODULE = next((p for p in module_candidates
               if (p / "src" / "plantvillage_audit.py").is_file()
               and (p / "data/metadata/dataset_registry.json").is_file()), None)
if MODULE is None:
    raise FileNotFoundError(
        "Could not locate the disease-detection module from the Jupyter working directory "
        f"{cwd}. Open the notebook from the repository checkout or module folder."
    )
DATA = MODULE / "data/raw/plantvillage/raw/color"
FIGURES = MODULE / "reports/plantvillage_figures"
FIGURES.mkdir(parents=True, exist_ok=True)
import importlib.util
audit_path = MODULE / "src" / "plantvillage_audit.py"
audit_spec = importlib.util.spec_from_file_location("plantvillage_audit", audit_path)
if audit_spec is None or audit_spec.loader is None:
    raise ImportError(f"Could not load audit utilities from {audit_path}")
audit_module = importlib.util.module_from_spec(audit_spec)
sys.modules[audit_spec.name] = audit_module
audit_spec.loader.exec_module(audit_module)
scan_dataset = audit_module.scan_dataset
find_duplicate_groups = audit_module.find_duplicate_groups
duplicate_summary = audit_module.duplicate_summary
pick_deterministic_by_class = audit_module.pick_deterministic_by_class
parse_class_label = audit_module.parse_class_label
REGISTRY = json.loads((MODULE / "data/metadata/dataset_registry.json").read_text(encoding="utf-8"))
PV = next(x for x in REGISTRY["datasets"] if x["dataset_id"] == "plantvillage_color")
REVISION = PV["version_or_source_revision"]
TREE_OBJECT = PV["integrity_information"]["raw_color_tree_object"]
SEED, PHASH_RADIUS = 31415, 4
SOURCE = f"spMohanty/PlantVillage-Dataset raw/color @ {REVISION}"
assert DATA.is_dir() and REVISION == "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a"
print({"python": platform.python_version(), "commit": REVISION, "raw_color_tree": TREE_OBJECT,
       "dataset_path": str(DATA), "seed": SEED, "pHash_radius": PHASH_RADIUS})
""")
md("""
## 2. Build an image inventory

Each recognized image receives a row with its original path and label, crop/disease interpretation, file size, dimensions, mode, channels, readability, SHA-256, and pHash. Unreadable files remain in the inventory with their error. Unexpected files and folders are reported separately instead of silently skipped.
""")
py("""
records, unexpected_rows = scan_dataset(DATA, SOURCE)
inventory = pd.DataFrame.from_records(records)
unexpected = pd.DataFrame.from_records(unexpected_rows, columns=["relative_path", "entry_type"])
class_dirs = sorted(p.name for p in DATA.iterdir() if p.is_dir())
inventory.to_csv(MODULE / "data/metadata/plantvillage_image_inventory.csv", index=False)
unexpected.to_csv(MODULE / "reports/plantvillage_unexpected_entries.csv", index=False)
print(f"Image rows: {len(inventory):,}; class directories: {len(class_dirs)}; unexpected entries: {len(unexpected)}")
display(inventory.head())
if len(unexpected):
    display(unexpected.groupby("entry_type").size().rename("count").to_frame())
""")
md("""
## 3. Reconcile observed counts and class distribution

Published totals refer to different snapshots and mirrors. We measure the pinned local tree independently. Class and crop counts are useful for spotting imbalance: overall accuracy can favor majority classes, while macro-F1 and minority recall can expose weak performance on smaller classes. The descriptive underrepresented threshold here is below one quarter of median class size; no balancing is applied.
""")
py("""
class_rows = []
for label in class_dirs:
    crop, disease, status = parse_class_label(label)
    class_rows.append({"original_class_label": label, "crop_name": crop, "disease_name": disease,
                       "health_status": status, "image_count": int((inventory.original_class_label == label).sum())})
classes = pd.DataFrame(class_rows)
classes["class_percentage"] = classes.image_count / len(inventory) * 100
median_count = float(classes.image_count.median())
classes["underrepresented_below_25pct_median"] = classes.image_count < median_count * .25
crops = inventory.groupby("crop_name").size().rename("image_count").reset_index().sort_values("image_count", ascending=False)
health_crop = inventory.pivot_table(index="crop_name", columns="health_status", values="relative_image_path", aggfunc="count", fill_value=0).reset_index()
for col in ["healthy", "diseased", "unknown"]:
    if col not in health_crop: health_crop[col] = 0
readable = inventory[inventory.readability_status == "readable"].copy()
unreadable = inventory[inventory.readability_status != "readable"].copy()
positive = classes.loc[classes.image_count > 0, "image_count"]
health_images = inventory.groupby("health_status").size().to_dict()
basic = {
 "images": int(len(inventory)), "class_directories": len(class_dirs), "crop_species": int(inventory.crop_name.nunique()),
 "healthy_classes": int((classes.health_status == "healthy").sum()), "diseased_classes": int((classes.health_status == "diseased").sum()),
 "readable_images": len(readable), "unreadable_images": len(unreadable), "total_image_bytes": int(inventory.file_size_bytes.sum()),
 "class_count_min": int(positive.min()), "class_count_max": int(positive.max()), "class_count_mean": float(classes.image_count.mean()),
 "class_count_median": median_count, "majority_minority_ratio": float(positive.max()/positive.min()),
 "underrepresented_threshold_images": median_count*.25,
 "underrepresented_classes": classes.loc[classes.underrepresented_below_25pct_median, "original_class_label"].tolist(),
 "published_author_card_images": PV["published_image_count"],
 "difference_vs_author_card_images": int(len(inventory)-PV["published_image_count"]),
 "published_2016_paper_images": 54309, "published_tfds_variant_images": 54303,
 "unexpected_entry_count": len(unexpected)
}
print(json.dumps(basic, indent=2))
display(classes)
display(health_crop.sort_values("crop_name"))
""")
md("""
## 4. Visualize class counts, crop coverage, and disease distribution

These charts show every original label and how its images are distributed among crops and health status. Low-count labels can be hard for a CNN to learn consistently. The chart is descriptive; it does not rebalance or alter the dataset.
""")
py("""
sns.set_theme(style="whitegrid")
fig, ax = plt.subplots(figsize=(11, 13))
sns.barplot(data=classes.sort_values("image_count"), x="image_count", y="original_class_label", hue="health_status", dodge=False, ax=ax)
ax.set(title="PlantVillage color images by original class", xlabel="Images", ylabel="Original class folder")
fig.tight_layout(); fig.savefig(FIGURES/"class_counts.png", dpi=150); plt.show()
fig, ax = plt.subplots(figsize=(10, 6))
sns.barplot(data=crops.sort_values("image_count"), x="image_count", y="crop_name", color="#398557", ax=ax)
ax.set(title="Images by crop", xlabel="Images", ylabel="Crop")
fig.tight_layout(); fig.savefig(FIGURES/"crop_counts.png", dpi=150); plt.show()
long = health_crop.melt(id_vars="crop_name", value_vars=["healthy","diseased"], var_name="status", value_name="images")
fig, ax = plt.subplots(figsize=(11, 6)); sns.barplot(data=long, x="crop_name", y="images", hue="status", ax=ax)
ax.tick_params(axis="x", rotation=55); ax.set(title="Healthy and diseased images by crop", xlabel="Crop", ylabel="Images")
fig.tight_layout(); fig.savefig(FIGURES/"healthy_diseased_by_crop.png", dpi=150); plt.show()
crop_names = sorted(classes.crop_name.dropna().unique())
fig, axes = plt.subplots(4, 4, figsize=(17, 16))
for ax, crop in zip(axes.flat, crop_names):
    subset = classes[classes.crop_name == crop].sort_values("image_count")
    sns.barplot(data=subset, x="image_count", y="disease_name", hue="health_status", dodge=False, ax=ax, legend=False)
    ax.set(title=crop, xlabel="Images", ylabel="Original disease label")
for ax in axes.flat[len(crop_names):]: ax.set_visible(False)
fig.suptitle("Class distribution within each crop", y=1.01); fig.tight_layout()
fig.savefig(FIGURES/"disease_distribution_by_crop.png", dpi=150, bbox_inches="tight"); plt.show()
classes.to_csv(MODULE/"reports/plantvillage_class_distribution.csv", index=False)
crops.to_csv(MODULE/"reports/plantvillage_crop_distribution.csv", index=False)
""")
md("""
## 5. Inspect image properties and quality

Dimensions, aspect ratios, modes, channels, extensions, and file bytes are measured on decoded originals. Review flags are heuristics only: short edge under 64 pixels, long edge above 2,048 pixels, aspect ratio outside 0.5–2.0, or non-RGB mode. A flag means “look at this example,” not “this image is defective.”
""")
py("""
for col in ["image_width","image_height","aspect_ratio","file_size_bytes","channel_count"]:
    readable[col] = pd.to_numeric(readable[col], errors="coerce")
extensions = inventory.groupby("file_extension").agg(images=("relative_image_path","size"), bytes=("file_size_bytes","sum")).reset_index()
modes = readable.groupby(["image_mode","channel_count"]).size().rename("images").reset_index()
readable["short_edge"] = readable[["image_width","image_height"]].min(axis=1)
readable["long_edge"] = readable[["image_width","image_height"]].max(axis=1)
readable["review_flag"] = ((readable.short_edge<64)|(readable.long_edge>2048)|(readable.aspect_ratio<.5)|(readable.aspect_ratio>2)|(readable.image_mode!="RGB"))
quality_rows=[]
for name, subset in [("readable",readable),("review_flagged",readable[readable.review_flag])]:
    for metric in ["image_width","image_height","aspect_ratio","file_size_bytes"]:
        values=subset[metric].dropna()
        if len(values):
            stat=values.describe(percentiles=[.25,.5,.75,.95])
            quality_rows.append({"subset":name,"metric":metric,**{k:float(stat[k]) for k in ["min","25%","50%","75%","95%","max","mean"]}})
quality=pd.DataFrame(quality_rows)
quality.to_csv(MODULE/"reports/plantvillage_image_quality.csv",index=False)
extensions.to_csv(MODULE/"reports/plantvillage_extensions.csv",index=False)
modes.to_csv(MODULE/"reports/plantvillage_image_modes.csv",index=False)
print("Extensions"); display(extensions); print("Modes and channels"); display(modes)
print(f"Unreadable: {len(unreadable):,}; review flags: {int(readable.review_flag.sum()):,}")
display(quality)
fig,axes=plt.subplots(1,2,figsize=(13,5))
for ax,col,title in [(axes[0],"image_width","Image widths"),(axes[1],"image_height","Image heights")]:
    sns.histplot(readable[col],bins=40,ax=ax); ax.set(title=title,xlabel="Pixels",ylabel="Images")
fig.tight_layout(); fig.savefig(FIGURES/"image_dimensions.png",dpi=150); plt.show()
fig,ax=plt.subplots(figsize=(8,5)); sns.histplot(readable.aspect_ratio,bins=40,ax=ax)
ax.set(title="Aspect ratios",xlabel="Width / height",ylabel="Images")
fig.tight_layout(); fig.savefig(FIGURES/"aspect_ratios.png",dpi=150); plt.show()
fig,ax=plt.subplots(figsize=(8,5)); sns.histplot(readable.file_size_bytes/1024,bins=40,ax=ax)
ax.set(title="File sizes",xlabel="KiB",ylabel="Images")
fig.tight_layout(); fig.savefig(FIGURES/"file_sizes.png",dpi=150); plt.show()
""")
md("""
## 6. View deterministic examples and pixel intensities

The seeded sampler shows one original image per class and healthy/diseased examples per crop where available. It also displays review-flagged examples and one image’s native RGB intensity counts. Visual inspection can reveal plain backgrounds, lighting patterns, and unusual dimensions, but cannot confirm disease labels.
""")
py("""
samples=pick_deterministic_by_class(records,seed=SEED,limit=1)
labels=sorted(samples,key=str.casefold)
fig,axes=plt.subplots(6,7,figsize=(18,16))
for ax,label in zip(axes.flat,labels):
    row=samples[label][0]
    with Image.open(DATA/row["relative_image_path"]) as im: ax.imshow(im,cmap="gray" if im.mode in ("L","1") else None)
    ax.set_title(label,fontsize=7); ax.axis("off")
for ax in axes.flat[len(labels):]: ax.axis("off")
fig.suptitle(f"One image per class — seed {SEED}"); fig.tight_layout()
fig.savefig(FIGURES/"class_gallery.png",dpi=140,bbox_inches="tight"); plt.show()
crop_classes={crop:sorted(classes.loc[classes.crop_name==crop,"original_class_label"]) for crop in crop_names}
for start in range(0,len(crop_classes),7):
    batch=list(crop_classes.items())[start:start+7]
    fig,axes=plt.subplots(len(batch),2,figsize=(9,max(3,2.4*len(batch))),squeeze=False)
    for i,(crop,labels_for_crop) in enumerate(batch):
        healthy=[x for x in labels_for_crop if parse_class_label(x)[2]=="healthy"]
        ill=[x for x in labels_for_crop if parse_class_label(x)[2]=="diseased"]
        for j,label in enumerate([healthy[0] if healthy else None,ill[0] if ill else None]):
            ax=axes[i,j]
            if label and samples.get(label):
                row=samples[label][0]
                with Image.open(DATA/row["relative_image_path"]) as im: ax.imshow(im,cmap="gray" if im.mode in ("L","1") else None)
                ax.set_title(label,fontsize=8)
            else: ax.text(.5,.5,"No class available",ha="center",va="center")
            ax.axis("off")
    fig.suptitle("Healthy and diseased examples by crop"); fig.tight_layout()
    fig.savefig(FIGURES/f"crop_health_comparison_{start//7+1}.png",dpi=140,bbox_inches="tight"); plt.show()
sample=next(r for r in records if r["readability_status"]=="readable" and r["image_mode"]=="RGB")
with Image.open(DATA/sample["relative_image_path"]) as im: pixels=np.asarray(im)
fig,ax=plt.subplots(figsize=(9,5))
for channel,color,name in [(0,"red","Red"),(1,"green","Green"),(2,"blue","Blue")]:
    count,edge=np.histogram(pixels[:,:,channel],bins=np.arange(257)); ax.plot(edge[:-1],count,color=color,label=name)
ax.set(title=f"Native pixel counts — {sample['original_class_label']}",xlabel="8-bit intensity",ylabel="Pixels"); ax.legend()
fig.tight_layout(); fig.savefig(FIGURES/"representative_pixel_intensity.png",dpi=150); plt.show()
flagged=readable[readable.review_flag].sort_values(["long_edge","file_size_bytes"],ascending=False).head(12)
if len(flagged):
    rows=int(np.ceil(len(flagged)/4)); fig,axes=plt.subplots(rows,4,figsize=(16,4*rows),squeeze=False)
    for ax,(_,r) in zip(axes.flat,flagged.iterrows()):
        with Image.open(DATA/r.relative_image_path) as im: ax.imshow(im,cmap="gray" if im.mode in ("L","1") else None)
        ax.set_title(f"{r.original_class_label}\\n{r.image_width}×{r.image_height} {r.image_mode}",fontsize=8); ax.axis("off")
    for ax in axes.flat[len(flagged):]: ax.axis("off")
    fig.suptitle("Review examples; heuristic flags are not defect labels"); fig.tight_layout()
    fig.savefig(FIGURES/"unusual_review_examples.png",dpi=140,bbox_inches="tight"); plt.show()
""")
md("""
## 7. Investigate exact and perceptual duplicates

SHA-256 groups identify byte-identical files. Identical pHash groups and distinct hashes within Hamming distance 4 are reported separately. The BK-tree searches near hashes without an exhaustive quadratic image-pair pass. Similarity is only a review candidate: the same class can contain visually similar leaves, and pHash cannot prove that two photos show the same physical leaf or that a label is wrong.
""")
py("""
exact,same_phash,near=find_duplicate_groups(records,phash_radius=PHASH_RADIUS)
duplicate_counts=duplicate_summary(exact,same_phash,near)
for name,rows in [("plantvillage_exact_duplicate_groups.csv",exact),
                  ("plantvillage_identical_phash_groups.csv",same_phash),
                  ("plantvillage_perceptual_candidates.csv",near)]:
    pd.DataFrame(rows).to_csv(MODULE/"data/metadata"/name,index=False)
print(json.dumps(duplicate_counts,indent=2))
candidates=[r for r in near if r["cross_class_candidate"]][:8]
if candidates:
    fig,axes=plt.subplots(len(candidates),2,figsize=(10,max(3,2.7*len(candidates))),squeeze=False)
    for i,pair in enumerate(candidates):
        for j,(key,labelkey) in enumerate([("left_sample_paths","left_class_labels"),("right_sample_paths","right_class_labels")]):
            with Image.open(DATA/pair[key][0]) as im: axes[i,j].imshow(im,cmap="gray" if im.mode in ("L","1") else None)
            axes[i,j].set_title(f"{pair[labelkey]} — distance {pair['hamming_distance']}",fontsize=8); axes[i,j].axis("off")
    fig.suptitle("Cross-class perceptual candidates; manual review needed"); fig.tight_layout()
    fig.savefig(FIGURES/"cross_class_phash_candidates.png",dpi=140,bbox_inches="tight"); plt.show()
else: print("No distinct cross-class pHash pairs within the stated radius.")
""")
md("""
## 8. Save the audit summary and report

The final JSON and Markdown keep published statistics separate from local results, list unreadable files and duplicate counts, and describe the audit heuristics. The per-image and per-pair CSVs can be large and are Git-ignored; compact class/quality tables, figures, summary JSON, report, and notebook remain reviewable.
""")
py("""
extensions_dict=extensions.set_index("file_extension")[["images","bytes"]].to_dict(orient="index")
mode_dict=modes.to_dict(orient="records")
dims={metric:{k:float(v) for k,v in readable[metric].describe(percentiles=[.25,.5,.75,.95]).to_dict().items()}
      for metric in ["image_width","image_height","aspect_ratio","file_size_bytes"]}
summary={
 "audit_date":date.today().isoformat(),"dataset_id":"plantvillage_color","license":"CC-BY-SA-3.0",
 "use_context":"Personal academic and portfolio work; trained algorithms shared under source-stated CC BY-SA 3.0 condition.",
 "source_repository":PV["authoritative_source_url"],"source_revision":REVISION,"source_tree_object_raw_color":TREE_OBJECT,
 "source_path":"raw/color","local_path":"data/raw/plantvillage/raw/color",
 "acquisition_method":"Pinned sparse Git snapshot; no archive used.","archive_sha256":None,
 "git_integrity_note":"Git checkout verified source objects against commit and tree object IDs.",
 **basic,"healthy_diseased_image_counts":{str(k):int(v) for k,v in health_images.items()},
 "extensions":extensions_dict,"image_modes":mode_dict,"dimension_statistics":dims,
 "review_flagged_images":int(readable.review_flag.sum()),"unreadable_image_paths":unreadable.relative_image_path.tolist(),
 "unexpected_entries_by_type":unexpected.entry_type.value_counts().to_dict() if len(unexpected) else {},
 "duplicate_detection":duplicate_counts,"duplicate_algorithm":f"SHA-256; 64-bit pHash BK-tree radius {PHASH_RADIUS}; no all-pairs scan.",
 "raw_image_mutation_operations_implemented":0,
 "stage3c_integrity_verification_status":"Not independently checked during Stage 3C; see reports/plantvillage_training_readiness.md for the later SHA-256 comparison and its historical limits.",
 "sampling_seed":SEED,
 "limitations":["Visual review does not verify labels.","pHash matches are candidates, not proof of same-leaf identity.",
                "Published counts refer to different variants.","No preprocessing, splitting, augmentation, balancing, or training was done."]}
(MODULE/"reports/plantvillage_audit_summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\\n",encoding="utf-8")
table="| Class | Crop | Disease | Status | Images | Share % | Underrepresented |\\n|---|---|---|---|---:|---:|---|\\n"
table+="\\n".join(f"| {r.original_class_label} | {r.crop_name} | {r.disease_name} | {r.health_status} | {r.image_count} | {r.class_percentage:.2f} | {r.underrepresented_below_25pct_median} |" for r in classes.itertuples())
errors="\\n".join(f"- {r.relative_image_path}: {r.readability_error}" for r in unreadable.itertuples()) or "None found."
report=f'''# PlantVillage Dataset Audit — Stage 3C

**Audit date:** {summary['audit_date']}{chr(92)}
**Commit:** {REVISION}{chr(92)}
**raw/color tree object:** {TREE_OBJECT}{chr(92)}
**License:** CC BY-SA 3.0; see data/metadata/plantvillage_attribution.md.{chr(92)}
**Training approval:** not granted; evidence is presented for owner review.

## Acquisition and integrity
- Source: {PV['authoritative_source_url']} at raw/color; local path data/raw/plantvillage/raw/color.
- Pinned Git snapshot; no archive. Git pack objects stored during acquisition: 854,385,950 bytes. Local image bytes: {summary['total_image_bytes']:,} ({summary['total_image_bytes']/1024**3:.3f} GiB).
- Image SHA-256 hashes are in the Git-ignored per-image inventory.

## Published and local counts
Author-linked card: {PV['published_image_count']:,}; original paper snapshot (2016): 54,309; TensorFlow Datasets republished variant: 54,303. Local pinned tree: **{summary['images']:,}** images in **{summary['class_directories']}** class directories; local minus author card: {summary['difference_vs_author_card_images']:+,}. These are distinct snapshots/variants, not interchangeable counts.

## Class and crop distribution
Observed crops: {summary['crop_species']}; healthy/diseased classes: {summary['healthy_classes']}/{summary['diseased_classes']}. Healthy/diseased image counts: {health_images.get('healthy',0):,}/{health_images.get('diseased',0):,}. Class size min/mean/median/max: {summary['class_count_min']:,}/{summary['class_count_mean']:.1f}/{summary['class_count_median']:.1f}/{summary['class_count_max']:,}; majority/minority ratio: {summary['majority_minority_ratio']:.2f}:1. Underrepresented means less than 25% of median ({summary['underrepresented_threshold_images']:.1f}) for descriptive review only.

{table}

See plantvillage_class_distribution.csv, plantvillage_crop_distribution.csv, and figures class_counts.png, crop_counts.png, healthy_diseased_by_crop.png, disease_distribution_by_crop.png. Imbalance can make accuracy favor majority labels and suppress minority recall or macro-F1. No balancing was performed.

## Image properties and quality
Readable/unreadable: {summary['readable_images']:,}/{summary['unreadable_images']:,}. Extensions: {json.dumps(extensions_dict)}. Modes/channels: {json.dumps(mode_dict)}. Width range {dims['image_width']['min']:.0f}–{dims['image_width']['max']:.0f}px (median {dims['image_width']['50%']:.0f}); height {dims['image_height']['min']:.0f}–{dims['image_height']['max']:.0f}px (median {dims['image_height']['50%']:.0f}); aspect ratio {dims['aspect_ratio']['min']:.3f}–{dims['aspect_ratio']['max']:.3f}; file bytes {dims['file_size_bytes']['min']:.0f}–{dims['file_size_bytes']['max']:.0f}. Review flags: {summary['review_flagged_images']:,}, heuristics only. Unexpected entries: {json.dumps(summary['unexpected_entries_by_type']) if summary['unexpected_entries_by_type'] else 'none'}.

Unreadable files:
{errors}

See plantvillage_image_quality.csv, plantvillage_extensions.csv, plantvillage_image_modes.csv and the dimension, aspect, file-size, and native intensity figures.

## Visual exploration, duplicates, and limitations
Seed {SEED} drives the per-class gallery and crop comparisons. Visual inspection does not confirm disease labels. Exact/pHash results (radius {PHASH_RADIUS}): {json.dumps(duplicate_counts)}. Detailed groups and candidate pairs remain in ignored CSVs. The 310 cross-class pHash count is a hash-bucket-pair count, not an image-pair count; these candidates need manual review. This audit implements no raw-image write or delete operation; it did not perform an independent before/after integrity check. See reports/plantvillage_training_readiness.md for the subsequent comparison with the saved Stage 3C SHA-256 inventory and its historical limits. Source images include controlled research-station captures and repeated views/sections of a leaf, so field generalization and image-level split leakage are concerns. Hashes cannot establish physical-leaf identity.

Before preprocessing, review count discrepancies, inspect cross-class matches, investigate leaf-level grouping, and keep all transformations in a separately versioned processed-data area. This report does not approve training.
'''
(MODULE/"reports/plantvillage_dataset_audit.md").write_text(report,encoding="utf-8")
print("Saved audit summary JSON, report, class/quality tables, figures, and locally ignored detailed CSVs.")
print(json.dumps({**basic,"duplicates":duplicate_counts},indent=2))
"""),

nb = nbf.v4.new_notebook(cells=cells, metadata={
 "kernelspec":{"display_name":"Python 3 (disease-detection)","language":"python","name":"python3"},
 "language_info":{"name":"python","version":"3.12"}
})
nbf.write(nb, Path(__file__).resolve().parents[1]/"notebooks/01_plantvillage_data_exploration.ipynb")
