import json
import logging
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import torch
from PIL import Image
from truelens_image_detector import ImageDetector, ImageInputError, ModelError

from config import BASE_DIR
from services.common import format_id_number

MODEL_DIR = BASE_DIR / "model_ai"
logger = logging.getLogger("uvicorn.error")


@lru_cache(maxsize=1)
def load_detector() -> ImageDetector:
    if (ImageDetector.model_id, ImageDetector.model_version) != ("truelens-genmix-v3", "2.0.0"):
        raise ModelError("Instal truelens-image-detector v2.0.0 dari ai_package_v3.")
    torch.set_num_threads(4)
    if torch.get_num_interop_threads() != 1:
        torch.set_num_interop_threads(1)
    detector = ImageDetector(device="cpu")
    logger.info(
        "Memuat %s (%s, paket %s, threshold %s, CPU FP32) dari %s",
        detector.model_name, detector.model_id, detector.model_version,
        detector.threshold, detector.weights_path,
    )
    return detector


def get_metadata() -> dict:
    with open(MODEL_DIR / "model_truelens_metadata.json", "r", encoding="utf-8") as file:
        metadata = json.load(file)
    detector = load_detector()
    return {
        **metadata,
        "model_name": detector.model_name,
        "threshold": detector.threshold,
        "threshold_display": format_id_number(detector.threshold, 3),
    }


def map_probability_to_result(raw_prob: float, threshold: float) -> dict:
    ai_score_percent = raw_prob * 100.0
    confidence_score = round(ai_score_percent, 2)
    threshold_str = str(threshold).replace(".", ",")
    if raw_prob >= threshold:
        predicted_label = "AI-Generated"
        tier_code = "likely_ai"
        risk_tier = "AI-Generated (FAKE)"
        tier_desc = f"Skor Indikasi AI mencapai atau melampaui threshold {threshold_str}."
    else:
        predicted_label = "Real"
        tier_code = "likely_real"
        risk_tier = "Asli (REAL)"
        tier_desc = f"Skor Indikasi AI berada di bawah threshold {threshold_str}."

    return {
        "predicted_label": predicted_label,
        "confidence_score": confidence_score,
        "confidence_display": format_id_number(confidence_score, 1),
        "raw_prob": raw_prob,
        "raw_prob_display": format_id_number(raw_prob, 3),
        "ai_score_percent": ai_score_percent,
        "ai_score_display": format_id_number(ai_score_percent, 2),
        "threshold_percent": threshold * 100.0,
        "threshold_display": format_id_number(threshold * 100.0, 2),
        "tier_code": tier_code,
        "risk_tier": risk_tier,
        "tier_desc": tier_desc,
    }


def analyze_uploaded_image(file_path: Path) -> dict:
    detector = load_detector()
    file_bytes = file_path.read_bytes()
    prediction = detector.predict_bytes(file_bytes)
    file_size_kb = round(len(file_bytes) / 1024.0, 2)
    with Image.open(BytesIO(file_bytes)) as img:
        width, height = img.size

    threshold = prediction["threshold"]
    result = map_probability_to_result(prediction["fake_score"], threshold)
    result.update(
        {
            "resolution": f"{width}x{height}",
            "file_size_kb": file_size_kb,
            "file_size_display": f"{format_id_number(file_size_kb, 1)} KB",
            "model_name": detector.model_name,
            "model_id": prediction["model_id"],
            "model_version": prediction["model_version"],
            "threshold": threshold,
            "inference_mode": f"PyTorch EfficientNet-B0 ({detector.model_name}, Threshold {threshold})",
            "is_live_model": True,
        }
    )
    return result
