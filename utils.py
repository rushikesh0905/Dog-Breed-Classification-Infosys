from __future__ import annotations

from io import BytesIO
from typing import Dict, List, Sequence, Tuple, Optional

import numpy as np
from PIL import Image, ImageGrab


def load_image(file_or_bytes: bytes | BytesIO | str | Image.Image) -> Image.Image:
    """
    Load an image from file-like, bytes, path string, or PIL.Image.
    Returns an RGB PIL.Image.
    """
    if isinstance(file_or_bytes, Image.Image):
        img = file_or_bytes
    elif isinstance(file_or_bytes, (bytes, BytesIO)):
        img = Image.open(file_or_bytes)
    elif isinstance(file_or_bytes, str):
        img = Image.open(file_or_bytes)
    else:
        raise ValueError("Unsupported image input type.")
    return img.convert("RGB")


def try_clipboard_image() -> Optional[Image.Image]:
    """
    Attempt to read an image from the system clipboard (Windows/macOS).
    Returns a PIL.Image or None if not available.
    """
    try:
        clip = ImageGrab.grabclipboard()
        if isinstance(clip, Image.Image):
            return clip.convert("RGB")
        return None
    except Exception:
        return None


def enhance_image_for_prediction(img: Image.Image) -> Image.Image:
    """
    Enhance image quality for better model predictions.
    Applies basic image processing to improve clarity and contrast.
    """
    import numpy as np
    from PIL import ImageEnhance, ImageFilter
    
    # Convert to RGB if not already
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Enhance contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(1.2)
    
    # Enhance sharpness
    enhancer = ImageEnhance.Sharpness(img)
    img = enhancer.enhance(1.1)
    
    # Enhance brightness slightly
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(1.05)
    
    return img


def preprocess_for_keras(img: Image.Image, size: Tuple[int, int] = (224, 224)) -> np.ndarray:
    """
    Resize image, convert to array [H, W, C] float32 and apply ImageNet-style preprocessing.
    Enhanced with image quality improvements.
    """
    import numpy as _np
    import tensorflow as tf  # noqa: F401
    from tensorflow.keras.applications.resnet50 import preprocess_input

    # Enhance image quality first
    img = enhance_image_for_prediction(img)
    
    img_resized = img.resize(size, Image.BILINEAR)
    arr = _np.asarray(img_resized, dtype=_np.float32)
    # Scale to [0,1], then to expected range for preprocess_input
    arr = preprocess_input(arr)  # resnet50 preprocess handles raw [0,255] or [0,1] appropriately
    return _np.expand_dims(arr, axis=0)


def preprocess_for_torch(img: Image.Image, size: Tuple[int, int] = (224, 224)):
    """
    Returns a torch.FloatTensor normalized with ImageNet stats, shape [1, 3, H, W].
    Enhanced with image quality improvements.
    """
    from torchvision import transforms

    # Enhance image quality first
    img = enhance_image_for_prediction(img)

    transform = transforms.Compose([
        transforms.Resize(size),
        transforms.CenterCrop(size),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        ),
    ])
    return transform(img).unsqueeze(0)


def top_k_from_probs(
    probs: Sequence[float],
    labels: Dict[str, str],
    k: int
) -> List[Tuple[str, float]]:
    """
    Given probabilities (1D iterable) and a label map index->name as strings,
    return top-k (label_name, prob) sorted desc.
    """
    probs_array = np.array(probs, dtype=np.float32).flatten()
    k = max(1, min(k, probs_array.shape[0]))
    top_idx = np.argsort(-probs_array)[:k]
    result: List[Tuple[str, float]] = []
    for i in top_idx:
        label_name = labels.get(str(i), f"class_{i}")
        result.append((label_name, float(probs_array[i])))
    return result


def draw_gradcam_on_image(
    img: Image.Image,
    cam_heatmap: np.ndarray,
    alpha: float = 0.5
) -> Image.Image:
    """
    Overlay a Grad-CAM heatmap onto an image.

    cam_heatmap: 2D float array in [0,1] matching img size (H, W).
    """
    import cv2

    img_rgb = np.array(img.convert("RGB"))
    heatmap = (np.clip(cam_heatmap, 0.0, 1.0) * 255.0).astype(np.uint8)
    heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    heatmap_color = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)

    overlaid = (alpha * heatmap_color + (1 - alpha) * img_rgb).astype(np.uint8)
    return Image.fromarray(overlaid)


def calibrate_confidence(confidence: float, method: str = 'temperature') -> float:
    """
    Calibrate confidence scores to be more accurate.
    Applies temperature scaling or other calibration methods.
    """
    if method == 'temperature':
        # Temperature scaling - reduce overconfidence
        temperature = 1.5  # Adjust based on model calibration needs
        calibrated = 1.0 / (1.0 + np.exp(-(confidence - 0.5) / temperature))
        return min(calibrated, 0.99)  # Cap at 99%
    elif method == 'power':
        # Power scaling for underconfident models
        power = 0.8
        return min(confidence ** power, 0.99)
    else:
        return confidence


def process_prediction(predictions, labels_map, threshold=0.70):
    """
    Process predictions and return breed names and confidence values.
    Returns confidence as float (0-100) for percentage display.
    Only returns predictions above the threshold.
    Applies confidence calibration for better accuracy.
    """
    breed_names = []
    confidences = []
    
    for breed_name, conf in predictions:
        # Ensure conf is a float
        conf_float = float(conf) if not isinstance(conf, float) else conf
        
        # Apply confidence calibration
        conf_float = calibrate_confidence(conf_float)
        
        # Skip predictions below threshold
        if conf_float < threshold:
            continue
        
        # Format the breed name for display
        display_name = breed_name.replace('_', ' ').title()
        
        # Return confidence as percentage (0-100) for frontend
        confidences.append(conf_float * 100)
        breed_names.append(display_name)
    
    return breed_names, confidences
