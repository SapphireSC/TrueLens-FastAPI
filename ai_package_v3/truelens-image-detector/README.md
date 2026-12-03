# TrueLens-GenMix v3

Local EfficientNet-B0 inference for TrueLens AI. Install from the repository root with the project virtual environment active and the CPU dependencies available:

```powershell
python -m pip install -e ./ai_package_v3/truelens-image-detector
python ./ai_package_v3/truelens-image-detector/smoke_test.py --device cpu
```

Use `ImageDetector(device="cpu").predict_bytes(image_bytes)` or `python -m truelens_image_detector image.jpg --device cpu`. The package verifies the local weights with SHA-256 before loading. The sigmoid score increases toward FAKE. The decision is FAKE at or above 0.3429914116859436 and REAL below it. See `model_info.json` for preprocessing and provenance.
