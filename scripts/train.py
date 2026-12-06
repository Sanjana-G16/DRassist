"""Train a 5-class diabetic retinopathy classifier with TensorFlow/Keras.

Uses the existing folder-based dataset:

    dataset/train/{0,1,2,3,4}
    dataset/val/{0,1,2,3,4}

Folder names map directly to DR grades 0-4.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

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
    parser = argparse.ArgumentParser(description="Train DRassist MobileNetV2 classifier")
    parser.add_argument("--dataset", default=str(ROOT / "dataset"))
    parser.add_argument("--output", default=str(ROOT / "model" / "drassist_mobilenetv2.keras"))
    parser.add_argument("--img-size", type=int, default=224)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--fine-tune-epochs", type=int, default=3)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--fine-tune-lr", type=float, default=1e-5)
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=0,
        help="If >0, cap images per class in train/val (faster prototype training).",
    )
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def _limit_dataset(ds: tf.data.Dataset, max_per_class: int, num_classes: int) -> tf.data.Dataset:
    """Keep up to max_per_class examples per one-hot class. Runs in Python (prototype helper)."""
    if max_per_class <= 0:
        return ds

    counts = [0] * num_classes
    images, labels = [], []

    for batch_x, batch_y in ds:
        x_np = batch_x.numpy()
        y_np = batch_y.numpy()
        for i in range(len(x_np)):
            cls = int(y_np[i].argmax())
            if counts[cls] >= max_per_class:
                continue
            images.append(x_np[i])
            labels.append(y_np[i])
            counts[cls] += 1
        if all(c >= max_per_class for c in counts):
            break

    if not images:
        raise RuntimeError("No images collected after applying --max-per-class")

    out = tf.data.Dataset.from_tensor_slices((tf.stack(images), tf.stack(labels))).batch(32)
    print(f"Capped dataset class counts: {counts} (total {sum(counts)})")
    return out


def build_datasets(args: argparse.Namespace):
    train_dir = Path(args.dataset) / "train"
    val_dir = Path(args.dataset) / "val"

    common = dict(
        labels="inferred",
        label_mode="categorical",
        class_names=CLASS_NAMES,
        image_size=(args.img_size, args.img_size),
        batch_size=args.batch_size,
        seed=args.seed,
        shuffle=True,
    )

    train_ds = tf.keras.utils.image_dataset_from_directory(train_dir, **common)
    val_ds = tf.keras.utils.image_dataset_from_directory(val_dir, **{**common, "shuffle": False})

    if args.max_per_class > 0:
        # unbatch to filter, then rebatch
        train_ds = _limit_dataset(train_ds.unbatch().batch(args.batch_size), args.max_per_class, len(CLASS_NAMES))
        val_cap = max(args.max_per_class // 5, 40)
        val_ds = _limit_dataset(val_ds.unbatch().batch(args.batch_size), val_cap, len(CLASS_NAMES))

    augmentation = keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.08),
            layers.RandomZoom(0.08),
            layers.RandomContrast(0.08),
        ],
        name="augmentation",
    )

    preprocess = tf.keras.applications.mobilenet_v2.preprocess_input

    def prepare(ds: tf.data.Dataset, training: bool) -> tf.data.Dataset:
        def _map(x, y):
            x = tf.cast(x, tf.float32)
            if training:
                x = augmentation(x, training=True)
            x = preprocess(x)
            return x, y

        autotune = tf.data.AUTOTUNE
        ds = ds.map(_map, num_parallel_calls=autotune)
        if training:
            ds = ds.shuffle(1024, seed=args.seed)
        return ds.prefetch(autotune)

    return prepare(train_ds, True), prepare(val_ds, False)


def build_model(img_size: int, num_classes: int = 5) -> keras.Model:
    base = tf.keras.applications.MobileNetV2(
        input_shape=(img_size, img_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False
    inputs = keras.Input(shape=(img_size, img_size, 3))
    x = base(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="grade")(x)
    model = keras.Model(inputs, outputs, name="drassist_mobilenetv2")
    model.base = base  # type: ignore[attr-defined]
    return model


def save_metadata(output: Path, args: argparse.Namespace, history: dict) -> None:
    meta = {
        "architecture": "MobileNetV2 transfer learning",
        "class_names": CLASS_NAMES,
        "grade_names": GRADE_NAMES,
        "img_size": args.img_size,
        "preprocessing": "tf.keras.applications.mobilenet_v2.preprocess_input",
        "labeling": "folder-based grades 0-4",
        "history": {k: [float(v) for v in vals] for k, vals in history.items()},
        "notes": [
            "Metrics are from this training run only.",
            "They are not a clinically validated diagnostic performance claim.",
        ],
    }
    meta_path = output.with_suffix(".json")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Wrote metadata {meta_path}")


def main() -> None:
    args = parse_args()
    tf.keras.utils.set_random_seed(args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    print("TensorFlow", tf.__version__)
    print("GPUs", tf.config.list_physical_devices("GPU"))

    train_ds, val_ds = build_datasets(args)
    model = build_model(args.img_size)
    model.compile(
        optimizer=keras.optimizers.Adam(args.learning_rate),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.summary()

    ckpt = keras.callbacks.ModelCheckpoint(
        str(output),
        monitor="val_accuracy",
        save_best_only=True,
        verbose=1,
    )
    early = keras.callbacks.EarlyStopping(
        monitor="val_accuracy",
        patience=3,
        restore_best_weights=True,
        verbose=1,
    )

    history1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        callbacks=[ckpt, early],
    )

    if args.fine_tune_epochs > 0:
        base = model.get_layer("mobilenetv2_1.00_224")
        base.trainable = True
        for layer in base.layers[:-30]:
            layer.trainable = False
        model.compile(
            optimizer=keras.optimizers.Adam(args.fine_tune_lr),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )
        history2 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=args.fine_tune_epochs,
            callbacks=[ckpt, early],
        )
        history = {k: list(history1.history[k]) + list(history2.history[k]) for k in history1.history}
    else:
        history = {k: list(v) for k, v in history1.history.items()}

    model.save(output)
    save_metadata(output, args, history)
    print(f"Saved model to {output}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
