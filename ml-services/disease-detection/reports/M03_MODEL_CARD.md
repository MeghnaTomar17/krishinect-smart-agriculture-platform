# M03 Plant Disease Detection - CNN-V1 candidate model card

Status: owner-trained, locally integrity-verified and CPU-inference-tested (27 December 2026 IST). Version `1.0.0-candidate`; not a production release, diagnosis or R08 integration approval.

## Provenance and selection

- PlantVillage original color snapshot `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`, 38 crop/disease combinations, 52,448 eligible images: train 36,715; validation 7,873; held-out test 7,860. Frozen group-aware split manifests and training-only normalization unchanged; original dataset and epoch-2 checkpoints preserved.
- CNN-V1, 427,174 trainable parameters, four convolutional blocks, 128x128 RGB inputs, Adam and original continuation configuration. Owner resumed after epoch 2; 20 epochs completed, selected epoch 18 by validation macro-F1, accuracy, negative loss, then deterministic CNN tie preference. MobileNetV3-Small (ImageNet pretrained frozen-head, two epochs) comparison was intentionally limited; no general architecture superiority claim.
- Colab Tesla T4, Python 3.13.18, PyTorch 2.14.1+cu130, Torchvision 0.29.1+cu130. Local Windows CPU PyTorch 2.14.1+cpu and Torchvision 0.29.1+cpu verified loading both exports and eager/TorchScript parity (synthetic probe and real validation image). TorchScript deprecation warnings remain; migrate only after explicit approval and parity verification.

| Metric | CNN-V1 | MobileNetV3-Small |
|---|---:|---:|
| Validation accuracy | 98.5774% | 93.3570% |
| Validation macro-F1 | 98.1395% | 91.1046% |
| Frozen test accuracy | 98.5369% (7,745/7,860) | Not evaluated |
| Test macro-F1 | 98.1144% | Not evaluated |
| Test macro precision | 98.6098% | Not evaluated |
| Test macro recall / balanced accuracy | 97.6904% | Not evaluated |
| Test weighted F1 | 98.5313% | Not evaluated |
| Test crop-level accuracy | 99.4148% | Not evaluated |

Metrics recomputed from saved predictions, not a new test-split inference pass. Frozen selection, class mapping, manifest digests, prediction identities, confusion matrix and per-class metrics checked locally. No test-set tuning.

## Export identity

| File | Bytes | SHA-256 |
|---|---:|---|
| Selected `cnn/best_model.pth` | 1,730,971 | `9728e6e1c8c098c7fce1ca4e6fff8efe4d32319d6e475102e871120f7d884076` |
| `export/model.pt` | 1,768,681 | `453b5104f71f1a985d2a133a9014da62670582454c942ed7084ff7a10861c579` |
| `export/weights.pth` | 1,723,675 | `58f6299d605ed792736774dc6c994afc556a2e123e726d93dd2dd2618e69658d` |

All five export manifest entries match pinned hashes and the eager state equals the selected checkpoint. The original ZIP was not accessible in the agent workspace; owner-extracted files were used, so archive CRC cannot be independently attested. 75 files (185,340,740 bytes) copied unchanged and individually hash-compared to the owner-extracted source. Both directories preserved; neither is to be staged. The service loads only the pinned export, not training checkpoints or Drive.

## Intended use and limitations

Academic/portfolio research and limited invited-user testing, subject to the existing owner scope and source terms. Controlled leaf images differ from real field conditions (lighting, background, complex symptoms, geography, unknown crops, multiple diseases). Softmax is not calibrated confidence; the classifier cannot reliably detect out-of-distribution inputs. Healthy means the predicted supported healthy class, not proof of health. Grad-CAM indicates relative model attention, not validated lesion localization. No treatment prescription or guaranteed diagnosis. Field validation, calibration/OOD assessment and public-distribution license review remain outstanding; no deployment approval.

Attribution: Hughes and Salathe, *An open access repository of images on plant health to enable the development of mobile disease diagnostics* (2015), arXiv:1511.08060; Mohanty, Hughes and Salathe (2016), DOI 10.3389/fpls.2016.01419; [PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset). Existing [attribution record](../data/metadata/plantvillage_attribution.md) identifies CC BY-SA 3.0 and source statements concerning derived algorithms; preserve attribution/share-alike and resolve redistribution boundaries before release. Not a legal determination.
