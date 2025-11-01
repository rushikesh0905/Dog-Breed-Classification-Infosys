from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import tensorflow as tf
from tensorflow.keras import Model
from tensorflow.keras.layers import Layer


def _find_last_conv_layer(model: Model) -> Layer:
    last_conv = None
    for layer in model.layers[::-1]:
        if isinstance(layer, tf.keras.layers.Conv2D):
            last_conv = layer
            break
    if last_conv is None:
        raise ValueError("No Conv2D layer found in the model for Grad-CAM.")
    return last_conv


essential_keras_float = tf.keras.backend.floatx()


def gradcam_heatmap_keras(
    model: Model,
    img_array: np.ndarray,  # shape [1, H, W, C], preprocessed for model
    target_size: Tuple[int, int],
    class_index: Optional[int] = None,
    layer_name: Optional[str] = None
) -> np.ndarray:
    """
    Compute Grad-CAM heatmap for a Keras model.
    Returns heatmap in [0,1] with shape target_size (H, W).
    """
    last_conv_layer = model.get_layer(layer_name) if layer_name else _find_last_conv_layer(model)

    grad_model = Model([model.inputs], [last_conv_layer.output, model.output])

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array, training=False)
        if class_index is None:
            class_index = int(tf.argmax(predictions[0]))
        class_channel = predictions[:, class_index]

    grads = tape.gradient(class_channel, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

    conv_outputs = conv_outputs[0]  # [Hc, Wc, C]
    heatmap = tf.reduce_sum(tf.multiply(pooled_grads, conv_outputs), axis=-1)

    heatmap = tf.maximum(heatmap, 0)  # ReLU
    max_val = tf.reduce_max(heatmap)
    if tf.greater(max_val, 0):
        heatmap = heatmap / max_val

    heatmap = tf.image.resize(heatmap[..., tf.newaxis], target_size, method="bilinear")
    heatmap = tf.squeeze(heatmap).numpy().astype("float32")
    heatmap = np.clip(heatmap, 0.0, 1.0)
    return heatmap
