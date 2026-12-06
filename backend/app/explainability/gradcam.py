"""Real Grad-CAM from the trained TensorFlow/Keras model."""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf

from app.ml.predictor import load_model, preprocess_image

logger = logging.getLogger("drassist")

_grad_parts: tuple[tf.keras.Model, tf.keras.Model] | None = None


def _backbone(model: tf.keras.Model) -> tf.keras.Model:
    for layer in model.layers:
        if isinstance(layer, tf.keras.Model):
            return layer
    raise RuntimeError("Expected a nested convolutional backbone")


def _split_conv_and_classifier(model: tf.keras.Model) -> tuple[tf.keras.Model, tf.keras.Model]:
    global _grad_parts
    if _grad_parts is not None:
        return _grad_parts

    base = _backbone(model)
    # Spatial feature map at the end of MobileNetV2 (7x7x1280 for 224 input)
    conv_model = tf.keras.Model(base.inputs, base.output, name="gradcam_conv")

    feat_shape = tuple(int(d) for d in base.output.shape[1:])
    classifier_input = tf.keras.Input(shape=feat_shape, name="gradcam_feat")
    x = classifier_input
    after_base = False
    for layer in model.layers:
        if layer is base or layer.name == base.name:
            after_base = True
            continue
        if not after_base or isinstance(layer, tf.keras.layers.InputLayer):
            continue
        x = layer(x)
    classifier_model = tf.keras.Model(classifier_input, x, name="gradcam_head")
    _grad_parts = (conv_model, classifier_model)
    logger.info("Built Grad-CAM models from backbone %s output", base.name)
    return _grad_parts


def generate_gradcam(image_path: str | Path, output_path: str | Path, class_index: int | None = None) -> Path:
    model = load_model()
    if model is None:
        raise FileNotFoundError("Trained model is not available for Grad-CAM.")

    img_array = preprocess_image(image_path)
    conv_model, classifier_model = _split_conv_and_classifier(model)

    with tf.GradientTape() as tape:
        conv_outputs = conv_model(img_array, training=False)
        tape.watch(conv_outputs)
        predictions = classifier_model(conv_outputs, training=False)
        if class_index is None:
            class_index = int(tf.argmax(predictions[0]))
        class_channel = predictions[:, class_index]

    grads = tape.gradient(class_channel, conv_outputs)
    if grads is None:
        raise RuntimeError("Gradients are None — Grad-CAM graph is not connected.")

    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0]
    heatmap = tf.reduce_sum(tf.multiply(pooled_grads, conv_outputs), axis=-1)
    heatmap = tf.maximum(heatmap, 0) / (tf.reduce_max(heatmap) + 1e-8)
    heatmap = heatmap.numpy()

    orig = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if orig is None:
        raise RuntimeError("Could not read original image for overlay")
    heatmap_resized = cv2.resize(heatmap, (orig.shape[1], orig.shape[0]))
    heatmap_uint8 = np.uint8(255 * heatmap_resized)
    heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(orig, 0.55, heatmap_color, 0.45, 0)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), overlay):
        raise RuntimeError("Failed to write Grad-CAM overlay")
    logger.info("Wrote Grad-CAM overlay to %s (class %s)", out, class_index)
    return out
