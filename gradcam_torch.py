from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


def _find_last_conv_module(model: nn.Module) -> nn.Module:
    last_conv = None
    for module in model.modules():
        if isinstance(module, nn.Conv2d):
            last_conv = module
    if last_conv is None:
        raise ValueError("No Conv2d module found in the model for Grad-CAM.")
    return last_conv


def gradcam_heatmap_torch(
    model: nn.Module,
    input_tensor: torch.Tensor,  # shape [1, 3, H, W], preprocessed for model
    target_size: Tuple[int, int],
    class_index: Optional[int] = None,
    conv_module: Optional[nn.Module] = None,
    device: Optional[torch.device] = None
) -> np.ndarray:
    """
    Compute Grad-CAM heatmap for a PyTorch model.
    Returns heatmap in [0,1] with shape target_size (H, W).
    """
    model.eval()
    if device is None:
        device = input_tensor.device

    conv_module = conv_module or _find_last_conv_module(model)

    activations = []
    gradients = []

    def fwd_hook(module, inp, out):
        activations.append(out.detach())

    def bwd_hook(module, grad_in, grad_out):
        gradients.append(grad_out[0].detach())

    fh = conv_module.register_forward_hook(fwd_hook)
    bh = conv_module.register_backward_hook(bwd_hook)

    input_tensor = input_tensor.to(device)
    logits = model(input_tensor)
    if class_index is None:
        class_index = int(torch.argmax(logits, dim=1).item())

    model.zero_grad()
    score = logits[:, class_index]
    score.backward(retain_graph=True)

    fh.remove()
    bh.remove()

    if not activations or not gradients:
        raise RuntimeError("Failed to capture activations/gradients for Grad-CAM.")

    act = activations[-1]           # [1, C, Hc, Wc]
    grad = gradients[-1]            # [1, C, Hc, Wc]
    weights = torch.mean(grad, dim=(2, 3), keepdim=True)  # [1, C, 1, 1]
    cam = torch.sum(weights * act, dim=1, keepdim=True)   # [1, 1, Hc, Wc]
    cam = F.relu(cam)

    cam = F.interpolate(cam, size=target_size, mode="bilinear", align_corners=False)
    cam = cam[0, 0]
    cam -= cam.min()
    cam_max = cam.max()
    if cam_max > 0:
        cam /= cam_max
    heatmap = cam.cpu().numpy().astype("float32")
    heatmap = np.clip(heatmap, 0.0, 1.0)
    return heatmap
