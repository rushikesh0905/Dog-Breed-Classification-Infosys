# model_loader.py
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Optional

import numpy as np
from PIL import Image

@dataclass
class LoadedModel:
    framework: str  # "keras" or "torch"
    model: Any
    device: Optional[Any]
    input_size: Tuple[int, int]
    labels: Dict[str, str]


def _detect_framework_from_path(model_path: str) -> Optional[str]:
    p = model_path.lower()
    if p.endswith(".h5") or p.endswith(".keras") or os.path.isdir(model_path):
        return "keras"
    if p.endswith(".pth") or p.endswith(".pt"):
        return "torch"
    return None


def load_labels(labels_path: str) -> Dict[str, str]:
    with open(labels_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) and not isinstance(data, list):
        raise ValueError("labels.json must be an object or a list mapping indices to names.")
    # Normalize to dict mapping str(index) -> label
    if isinstance(data, list):
        return {str(i): v for i, v in enumerate(data)}
    return data


def load_model_generic(
    model_path: str,
    labels_path: str,
    framework_override: Optional[str] = None,
    input_size: Tuple[int, int] = (224, 224),
) -> LoadedModel:
    """
    Robust loader that:
      - detects framework
      - supports TorchScript or state_dict
      - infers ResNet variant from fc shape
      - filters checkpoint params to only matching keys/shapes before load
    """
    print(f"\n[MODEL_LOADER] Loading model from: {model_path}")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found: {model_path}")
    if not os.path.exists(labels_path):
        raise FileNotFoundError(f"Labels file not found: {labels_path}")

    labels = load_labels(labels_path)
    print(f"[MODEL_LOADER] Loaded labels count = {len(labels)}")

    framework = framework_override or _detect_framework_from_path(model_path)
    if framework not in {"keras", "torch"}:
        raise ValueError("Could not detect framework. Use .h5/.keras/.pth/.pt or pass framework_override.")

    # ---------------- Keras ----------------
    if framework == "keras":
        import tensorflow as tf
        from tensorflow.keras.models import load_model as keras_load
        if os.path.isdir(model_path):
            model = tf.keras.models.load_model(model_path, compile=False)
        else:
            model = keras_load(model_path, compile=False)
        print("[MODEL_LOADER] Keras model loaded")
        return LoadedModel(framework="keras", model=model, device=None, input_size=input_size, labels=labels)

    # ---------------- PyTorch ----------------
    import torch
    import torch.nn as nn
    from torchvision import models as torch_models

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    num_labels = len(labels)

    # Try TorchScript first (fast and exact)
    try:
        print(f"[MODEL_LOADER] Trying to load TorchScript from {model_path}")
        ts = torch.jit.load(model_path, map_location=device)
        ts.eval()
        ts.to(device)
        print("[MODEL_LOADER] TorchScript model loaded.")
        return LoadedModel(framework="torch", model=ts, device=device, input_size=input_size, labels=labels)
    except Exception as e:
        print(f"[MODEL_LOADER] Not TorchScript (or failed): {e}. Falling back to checkpoint loading.")

    # Load checkpoint file
    try:
        ckpt = torch.load(model_path, map_location="cpu")
        print(f"[MODEL_LOADER] Checkpoint type: {type(ckpt)}")
    except Exception as e:
        raise RuntimeError(f"Failed to read checkpoint: {e}")

    # Extract state_dict from common wrappers
    state_dict = None
    if isinstance(ckpt, dict):
        for key in ("state_dict", "model_state", "model", "net", "model_state_dict"):
            if key in ckpt:
                state_dict = ckpt[key]
                print(f"[MODEL_LOADER] Using checkpoint['{key}']")
                break
        if state_dict is None:
            # if dict looks like state_dict (keys contain '.'), use it directly
            sample_keys = list(ckpt.keys())[:10]
            if sample_keys and any("." in k for k in sample_keys):
                state_dict = ckpt
                print("[MODEL_LOADER] Treating checkpoint dict as state_dict")
    else:
        state_dict = ckpt
        print("[MODEL_LOADER] Checkpoint appears to be a raw state_dict")

    if state_dict is None:
        raise RuntimeError("Unable to extract state_dict from checkpoint. Keys: " + ", ".join(list(ckpt.keys())[:30]))

    # strip 'module.' prefix if present
    def _strip_module(sd: Dict[str, Any]) -> Dict[str, Any]:
        out = {}
        for k, v in sd.items():
            if k.startswith("module."):
                out[k[7:]] = v
            else:
                out[k] = v
        return out

    if isinstance(state_dict, dict):
        state_dict = _strip_module(state_dict)

    print("[MODEL_LOADER] Sample keys:", list(state_dict.keys())[:30])

    # if checkpoint contains num_classes, prefer that
    if isinstance(ckpt, dict) and "num_classes" in ckpt:
        try:
            nc = int(ckpt["num_classes"])
            print(f"[MODEL_LOADER] checkpoint num_classes={nc}")
            num_labels = nc
        except Exception:
            pass

    # robust fc detection
    fc_candidates = ["fc.weight", ".fc.weight", "classifier.weight", ".classifier.weight", "head.weight", ".head.weight"]
    fc_key = None
    for cand in fc_candidates:
        for k in state_dict.keys():
            if k.endswith(cand):
                fc_key = k
                break
        if fc_key:
            break
    # last resort: find any 2D weight that might correspond to fc
    if not fc_key:
        fc_key = next((k for k, v in state_dict.items() if k.endswith(".weight") and hasattr(v, "dim") and v.dim() == 2), None)

    if not fc_key:
        print("[MODEL_LOADER] WARNING: unable to find fc weight key in checkpoint. Sample keys:", list(state_dict.keys())[:50])
        # We'll still try resnet50 as fallback
    else:
        print(f"[MODEL_LOADER] Found fc weight key: {fc_key} shape: {tuple(state_dict[fc_key].shape)}")

    # infer architecture by fc in-features when available
    fc_in = None
    fc_out = None
    if fc_key:
        try:
            shape = tuple(state_dict[fc_key].shape)
            fc_out, fc_in = int(shape[0]), int(shape[1])
            print(f"[MODEL_LOADER] fc_out={fc_out}, fc_in={fc_in}")
        except Exception:
            pass

    # build candidate model(s)
    model = None
    tried = []
    build_errors = []
    def _build_resnet(name: str, out_features: int):
        try:
            constructor = getattr(torch_models, name)
        except AttributeError:
            raise RuntimeError(f"{name} not available in torchvision")
        try:
            m = constructor(weights=None)
        except TypeError:
            m = constructor(pretrained=False)
        m.fc = nn.Linear(m.fc.in_features, out_features)
        return m

    candidate_names = []
    if fc_in == 2048:
        candidate_names.append(("resnet50", fc_out if fc_out is not None else num_labels))
    elif fc_in == 512:
        candidate_names.append(("resnet18", fc_out if fc_out is not None else num_labels))
    # fallback list
    candidate_names.extend([("resnet50", num_labels), ("resnet34", num_labels), ("resnet18", num_labels)])

    for name, outf in candidate_names:
        if (name, outf) in tried:
            continue
        tried.append((name, outf))
        try:
            print(f"[MODEL_LOADER] Attempting to build {name} (out_features={outf})")
            m = _build_resnet(name, outf)
            # If checkpoint conv1 expects single channel, we may need to patch after we check conv1 shape
            model = m
            break
        except Exception as e:
            build_errors.append((name, str(e)))
            print(f"[MODEL_LOADER] Failed to build {name}: {e}")
            model = None
            continue

    if model is None:
        raise RuntimeError(f"Failed to construct any candidate model. Errors: {build_errors}")

    # Now filter the checkpoint: only keep keys that exist in model.state_dict() AND have matching shape
    model_state = model.state_dict()
    filtered_ckpt = {}
    skipped_keys = []
    mismatched_keys = []
    for k, v in state_dict.items():
        if k in model_state:
            model_shape = tuple(model_state[k].shape)
            try:
                ck_shape = tuple(v.shape)
            except Exception:
                # If v is not a tensor-like, skip
                skipped_keys.append(k)
                continue
            if ck_shape == model_shape:
                filtered_ckpt[k] = v
            else:
                # shape mismatch -> skip (report)
                mismatched_keys.append((k, ck_shape, model_shape))
        else:
            skipped_keys.append(k)

    print(f"[MODEL_LOADER] Filtered checkpoint: keeping {len(filtered_ckpt)} params; skipped {len(skipped_keys)} keys; mismatched {len(mismatched_keys)} keys")

    if mismatched_keys:
        print("[MODEL_LOADER] Examples of mismatched keys (ck_shape -> model_shape):")
        for ex in mismatched_keys[:8]:
            print("   ", ex)

    # Load filtered parameters into the model
    try:
        # using strict=False ensures any remaining missing keys are ok
        missing, unexpected = model.load_state_dict(filtered_ckpt, strict=False)
        print(f"[MODEL_LOADER] After filtered load: missing={len(missing)} unexpected={len(unexpected)}")
        if len(missing) > 0:
            print("  Missing sample:", missing[:10])
        if len(unexpected) > 0:
            print("  Unexpected sample:", unexpected[:10])
    except Exception as e:
        # fallback: attempt to load using strict=False directly (should not raise if filtered correctly)
        raise RuntimeError(f"Loading filtered state_dict failed: {e}")

    # Move to device and quick forward test
    model.to(device)
    model.eval()
    try:
        # figure input channels from conv1 if available in checkpoint else default 3
        conv1_key = next((k for k in state_dict.keys() if k.endswith("conv1.weight")), None)
        in_ch = 3
        if conv1_key:
            try:
                conv1_shape = tuple(state_dict[conv1_key].shape)
                print(f"[MODEL_LOADER] checkpoint conv1 shape: {conv1_shape}")
                in_ch = int(conv1_shape[1])
                # If conv1 expects 1 channel but model conv1 expects 3, patch conv1 to accept 1
                if in_ch == 1 and hasattr(model, "conv1"):
                    old = model.conv1
                    model.conv1 = nn.Conv2d(1, old.out_channels, kernel_size=old.kernel_size,
                                            stride=old.stride, padding=old.padding, bias=(old.bias is not None))
                    model.to(device)
                    print("[MODEL_LOADER] Patched model.conv1 to accept 1 input channel.")
            except Exception:
                pass
        import torch as _torch
        dummy = _torch.randn(1, in_ch, input_size[0], input_size[1], device=device)
        with _torch.no_grad():
            out = model(dummy)
        if isinstance(out, (tuple, list)):
            out_shape = getattr(out[0], "shape", None)
        else:
            out_shape = getattr(out, "shape", None)
        print(f"[MODEL_LOADER] Forward test OK. Output shape: {out_shape}")
    except Exception as e:
        print(f"[MODEL_LOADER] Forward test failed (this may be OK depending on custom forward): {e}")

    print("[MODEL_LOADER] Model load complete.")
    return LoadedModel(framework="torch", model=model, device=device, input_size=input_size, labels=labels)


# ---------------- Prediction helpers ----------------
def predict_image(
    loaded: LoadedModel,
    img: Image.Image,
    top_k: int = 5
) -> List[Tuple[str, float]]:
    labels = loaded.labels
    if loaded.framework == "keras":
        from utils import preprocess_for_keras
        arr = preprocess_for_keras(img, size=loaded.input_size)
        preds = loaded.model.predict(arr, verbose=0)
        if preds.ndim == 2 and preds.shape[0] == 1:
            probs = _softmax(preds[0])
        else:
            probs = _softmax(np.asarray(preds).squeeze())
        return _top_k_from_probs_np(probs, labels, top_k)
    elif loaded.framework == "torch":
        import torch
        from utils import preprocess_for_torch
        with torch.no_grad():
            tensor = preprocess_for_torch(img, size=loaded.input_size).to(loaded.device)
            logits = loaded.model(tensor)
            if isinstance(logits, (tuple, list)):
                logits = logits[0]
            probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
        return _top_k_from_probs_np(probs, labels, top_k)
    else:
        raise ValueError("Unknown framework.")


def get_model_info(loaded: LoadedModel) -> Dict[str, Any]:
    device_name = None
    if loaded.framework == "torch" and loaded.device is not None:
        device_name = str(loaded.device)
    return {
        "framework": loaded.framework,
        "input_size": loaded.input_size,
        "device": device_name,
        "num_labels": len(loaded.labels) if loaded.labels else None,
    }


# ---------------- Utilities ----------------
def _softmax(x: np.ndarray) -> np.ndarray:
    x = x.astype(np.float32)
    x = x - np.max(x)
    ex = np.exp(x)
    return ex / np.sum(ex)


def _top_k_from_probs_np(
    probs: np.ndarray,
    labels: Dict[str, str],
    k: int
) -> List[Tuple[str, float]]:
    k = max(1, min(k, probs.shape[0]))
    idx = np.argsort(-probs)[:k]
    return [(labels.get(str(i), f"class_{i}"), float(probs[i])) for i in idx]
