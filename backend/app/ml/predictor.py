"""Load the saved Keras model once and run 5-class DR screening inference."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import numpy as np
import tensorflow as tf

from app.config import get_settings
from app.constants import GRADE_NAMES, STATUS_AI_SCREENING, STATUS_REQUIRES_REVIEW

logger = logging.getLogger("drassist")

_model = None
_lock = threading.Lock()
_last_conv_layer_name: str | None = None


def preprocess_image(image_path: str | Path, img_size: int | None = None) -> np.ndarray:
    settings = get_settings()
    size = img_size or settings.img_size
    img = tf.keras.utils.load_img(image_path, target_size=(size, size))
    arr = tf.keras.utils.img_to_array(img)
    arr = tf.keras.applications.mobilenet_v2.preprocess_input(arr)
    return np.expand_dims(arr, axis=0)


def find_last_conv_layer(model: tf.keras.Model) -> str:
    global _last_conv_layer_name
    if _last_conv_layer_name:
        return _last_conv_layer_name
    conv_name = None
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.Model):
            for sub in reversed(layer.layers):
                if isinstance(sub, tf.keras.layers.Conv2D):
                    conv_name = sub.name
                    break
            if conv_name:
                break
        if isinstance(layer, tf.keras.layers.Conv2D):
            conv_name = layer.name
            break
    if not conv_name:
        raise RuntimeError("No Conv2D layer found for Grad-CAM")
    _last_conv_layer_name = conv_name
    logger.info("Grad-CAM target conv layer: %s", conv_name)
    return conv_name


def load_model() -> tf.keras.Model | None:
    global _model
    if _model is not None:
        return _model
    with _lock:
        if _model is not None:
            return _model
        path = get_settings().model_file
        if not path.exists():
            logger.warning("Keras model not found at %s", path)
            return None
        _model = tf.keras.models.load_model(path)
        logger.info("Loaded Keras model from %s", path)
        try:
            find_last_conv_layer(_model)
        except Exception as exc:
            logger.warning("Could not resolve conv layer at load: %s", exc)
        return _model


def model_loaded() -> bool:
    return load_model() is not None


def predict_grade(image_path: str | Path) -> dict:
    model = load_model()
    if model is None:
        raise FileNotFoundError(
            "Trained model is not available. Run: python scripts/train.py"
        )
    settings = get_settings()
    batch = preprocess_image(image_path)
    probs = model.predict(batch, verbose=0)[0]
    probs = np.asarray(probs, dtype=np.float64)
    grade = int(np.argmax(probs))
    confidence = float(probs[grade])
    class_probabilities = {
        str(i): round(float(probs[i]), 6) for i in range(len(probs))
    }
    status = (
        STATUS_REQUIRES_REVIEW
        if confidence < settings.confidence_threshold
        else STATUS_AI_SCREENING
    )
    return {
        "predicted_grade": grade,
        "grade_name": GRADE_NAMES[grade],
        "confidence": round(confidence, 6),
        "class_probabilities": class_probabilities,
        "status": status,
    }
