"""Evaluate a saved DRassist Keras model on dataset/test."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import tensorflow as tf

ROOT = Path(__file__).resolve().parents[1]
CLASS_NAMES = ["0", "1", "2", "3", "4"]
GRADE_NAMES = {
    "0": "No DR",
    "1": "Mild NPDR",
    "2": "Moderate NPDR",
    "3": "Severe NPDR",
    "4": "Proliferative DR",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate DRassist model")
    parser.add_argument("--dataset", default=str(ROOT / "dataset"))
    parser.add_argument("--model", default=str(ROOT / "model" / "drassist_mobilenetv2.keras"))
    parser.add_argument("--img-size", type=int, default=224)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--max-per-class", type=int, default=0)
    parser.add_argument("--json-out", default=str(ROOT / "model" / "evaluation.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model_path = Path(args.model)
    if not model_path.exists():
        raise SystemExit(f"Model not found: {model_path}. Train first with scripts/train.py")

    model = tf.keras.models.load_model(model_path)
    test_dir = Path(args.dataset) / "test"
    ds = tf.keras.utils.image_dataset_from_directory(
        test_dir,
        labels="inferred",
        label_mode="categorical",
        class_names=CLASS_NAMES,
        image_size=(args.img_size, args.img_size),
        batch_size=args.batch_size,
        shuffle=False,
    )

    preprocess = tf.keras.applications.mobilenet_v2.preprocess_input
    ds = ds.map(lambda x, y: (preprocess(tf.cast(x, tf.float32)), y))

    y_true = []
    y_pred = []
    for x, y in ds:
        probs = model.predict(x, verbose=0)
        y_true.extend(np.argmax(y.numpy(), axis=1).tolist())
        y_pred.extend(np.argmax(probs, axis=1).tolist())
        if args.max_per_class > 0:
            # rough early stop after enough samples
            if len(y_true) >= args.max_per_class * len(CLASS_NAMES):
                break

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    acc = float((y_true == y_pred).mean()) if len(y_true) else 0.0

    cm = np.zeros((5, 5), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t, p] += 1

    per_class = {}
    for i, name in enumerate(CLASS_NAMES):
        support = int((y_true == i).sum())
        correct = int(((y_true == i) & (y_pred == i)).sum())
        per_class[name] = {
            "grade_name": GRADE_NAMES[name],
            "support": support,
            "accuracy": (correct / support) if support else None,
        }

    report = {
        "model": str(model_path),
        "samples_evaluated": int(len(y_true)),
        "overall_accuracy": acc,
        "confusion_matrix": cm.tolist(),
        "per_class": per_class,
        "disclaimer": (
            "These figures are from the local test split of this prototype dataset. "
            "They are not a clinically validated diagnostic performance claim."
        ),
    }
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
