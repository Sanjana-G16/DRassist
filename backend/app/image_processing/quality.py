"""OpenCV retinal image quality checks. Thresholds are prototype defaults, not clinically validated."""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

from app.config import get_settings

logger = logging.getLogger("drassist")


def _retinal_visibility(gray: np.ndarray) -> float:
    """Fraction of pixels that are not near-black (proxy for visible fundus content)."""
    mask = gray > 18
    return float(mask.mean())


def assess_image_quality(image_path: str | Path) -> dict:
    settings = get_settings()
    path = Path(image_path)
    reasons: list[str] = []

    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        return {
            "valid": False,
            "passed": False,
            "score": 0.0,
            "blur_laplacian": 0.0,
            "brightness": 0.0,
            "contrast": 0.0,
            "width": 0,
            "height": 0,
            "retinal_visibility": 0.0,
            "reasons": ["File is not a readable image."],
        }

    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    contrast = float(gray.std())
    visibility = _retinal_visibility(gray)

    if w < settings.quality_min_side or h < settings.quality_min_side:
        reasons.append(f"Image is smaller than {settings.quality_min_side}px on a side.")
    if blur < settings.quality_min_laplacian:
        reasons.append("Image appears out of focus (low Laplacian variance).")
    if brightness < settings.quality_brightness_min:
        reasons.append("Image is too dark.")
    if brightness > settings.quality_brightness_max:
        reasons.append("Image is too bright / washed out.")
    if contrast < settings.quality_contrast_min:
        reasons.append("Image contrast is too low.")
    if visibility < 0.25:
        reasons.append("Limited retinal content visible (too much dark/empty area).")

    # Configurable composite score in [0, 1] — not a clinical quality index.
    blur_score = min(blur / max(settings.quality_min_laplacian * 3.0, 1.0), 1.0)
    if settings.quality_brightness_min <= brightness <= settings.quality_brightness_max:
        bright_score = 1.0
    else:
        bright_score = 0.2
    contrast_score = min(contrast / max(settings.quality_contrast_min * 2.5, 1.0), 1.0)
    size_score = 1.0 if (w >= settings.quality_min_side and h >= settings.quality_min_side) else 0.0
    score = float(
        0.30 * blur_score
        + 0.20 * bright_score
        + 0.20 * contrast_score
        + 0.20 * min(visibility / 0.6, 1.0)
        + 0.10 * size_score
    )

    passed = score >= settings.quality_min_score and not reasons
    # If reasons exist, fail even if score is high — clearer recapture UX.
    if reasons:
        passed = False

    return {
        "valid": True,
        "passed": passed,
        "score": round(score, 4),
        "blur_laplacian": round(blur, 3),
        "brightness": round(brightness, 3),
        "contrast": round(contrast, 3),
        "width": int(w),
        "height": int(h),
        "retinal_visibility": round(visibility, 4),
        "reasons": reasons,
    }
