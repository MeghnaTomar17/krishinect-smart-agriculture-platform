# Dataset Research and Provenance — Module 03

**Review date:** 2026-12-13\
**Status:** Stage 3B research and Stage 3C image audit completed; Stage 3D integrity and training-readiness artifacts prepared. Current files match the local Stage 3C SHA-256 inventory; the baseline is not a signed attestation and cannot prove historical immutability. Training approval is pending owner approval and human review. Other candidates remain deferred.

## Candidate decisions

| Candidate | Published size and coverage | Source/license evidence | Decision |
|---|---|---|---|
| PlantVillage color | Author-linked card: 54,306 images; 14 crops; 38 classes | [Original release paper](https://arxiv.org/abs/1511.08060), [author repository](https://github.com/spMohanty/PlantVillage-Dataset), [author-linked dataset card](https://huggingface.co/datasets/mohanty/PlantVillage/blob/main/README.md); CC BY-SA 3.0 and paper’s trained-algorithm condition | Acquired at pinned source commit for owner-authorized academic/portfolio study and audit. Training approval remains pending audit review. |
| PlantDoc classification | Repository/paper: 2,598 images; 13 plant species; up to 17 disease labels | [Paper](https://arxiv.org/abs/1911.10317), [classification repository](https://github.com/pratikkayal/PlantDoc-Dataset); repo declares CC BY 4.0 | Deferred; internet-scraped photo rights are not independently established, taxonomy overlap is partial. |
| ICAR Rice & Maize | Catalog reports Version 1, 925.91 MB; 8 rice and 6 maize disease/pest categories | [Aikosh / IndiaAI catalog](https://aikosh.indiaai.gov.in/home/datasets/details/crop_disease_and_insect_pest_image_dataset_for_rice_and_maize.html); “ICAR Data Use License” label | Deferred pending license text, manifest/count, and source confirmation. |
| Cassava competition | 21,367 images; five cassava labels | [Kaggle 2020 competition](https://www.kaggle.com/competitions/cassava-leaf-disease-classification/overview), [iCassava paper](https://arxiv.org/abs/1908.02900); standalone dataset license not verified | Deferred pending terms for use outside the competition. |

## PlantVillage use and attribution

The owner clarified on 2026-12-13 that KrishiNect is a personal academic and portfolio project for internship/placement opportunities, including research, education, résumé demonstrations, and limited invited-user testing. There are no current plans for commercial distribution or commercialization of the disease model. The owner directed use under CC BY-SA 3.0 and acknowledged the dataset authors’ stated trained-algorithm condition. Acquisition and the read-only audit are authorized; this is not final approval to train or distribute a model.

The original paper states that the images are licensed CC BY-SA 3.0 and that algorithms trained on them fall under the same license. Preserve attribution and share-alike notices for any covered redistribution or adaptation. Do not change the root repository license or make licensing decisions for unrelated components. Resolve any remaining boundary questions before public model distribution. This record documents the authors’ statement and owner direction; it is not a legal determination.

Attribution: David P. Hughes and Marcel Salathé, “An open access repository of images on plant health to enable the development of mobile disease diagnostics,” 2015, [arXiv:1511.08060](https://arxiv.org/abs/1511.08060); Sharada P. Mohanty, David P. Hughes, and Marcel Salathé, “Using Deep Learning for Image-Based Plant Disease Detection,” 2016, [doi:10.3389/fpls.2016.01419](https://doi.org/10.3389/fpls.2016.01419). Dataset terms: [Creative Commons Attribution-ShareAlike 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Source: [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset).

## Pinned acquisition

- Variant: original RGB/color images under `raw/color`; grayscale, segmented, augmented, and third-party pre-split variants were excluded.
- Repository commit: `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`.
- `raw/color` tree object: `6985a76f66926faf50eeae1299ccc50bc01a0a4a`.
- Method: pinned sparse Git snapshot; no archive was used. Git pack bytes stored: 854,385,950. Archive SHA-256: not applicable.
- Local path: `data/raw/plantvillage/raw/color/` (Git-ignored).
- Download date: 2026-12-13. Local scan: 54,305 images, 38 folders, 14 crop species, 12 healthy classes, and 26 diseased classes; 850,785,369 image bytes. The local count is one below the author-linked card’s 54,306. The paper’s 54,309 and TensorFlow Datasets’ 54,303 describe different snapshots/variants.
- Per-image SHA-256, dimensions, modes, readability, and perceptual hashes are recorded in Git-ignored inventory outputs. See [`plantvillage_attribution.md`](../data/metadata/plantvillage_attribution.md), the registry, and the Stage 3C audit report.

## Other candidate notes

PlantDoc is an internet-sourced classification collection; the repository’s license notice does not prove rights for each third-party image. Its separate object-detection dataset is a different variant. The Aikosh ICAR listing attributes the rice/maize set to ICAR-IASRI / DARE-ICAR but readable catalog text does not provide license terms or a local image manifest. The optional Kaggle Cassava competition data should not be confused with Harvard Dataverse’s separately cataloged Makerere cassava dataset.

## Audit boundary

Stage 3C inventories and inspects original files without changing them. It does not resize, normalize, augment, rebalance, split, train, or approve deployment. PlantVillage was collected in controlled research-station settings; the original paper describes detached leaves and multiple images/sections from leaves. This creates a domain gap from field photography and a risk that image-level splits could leak views of the same leaf. Image hashes can find exact or visually similar candidates but cannot establish physical-leaf identity.

Stage 3D compares current file SHA-256 values with the saved Stage 3C image inventory. See `plantvillage_training_readiness.md` for the check result, exact duplicate representatives, expanded perceptual candidate counts, contact sheets, class-level eligibility counts, and leakage-aware split recommendation. No raw images were altered or deleted by the Stage 3D operations.
