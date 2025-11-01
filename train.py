from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from typing import Tuple, List
import pathlib

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from torchvision import transforms
from torch.optim.lr_scheduler import CosineAnnealingLR
from model import create_model  # Import the model we created


@dataclass
class TrainConfig:
    train_dir: str
    val_dir: str
    output_dir: str
    batch_size: int = 32
    num_workers: int = 4
    epochs: int = 5
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    input_size: Tuple[int, int] = (224, 224)
    mixed_precision: bool = True
    use_pretrained: bool = True


# Define transforms
train_transform = transforms.Compose([
    transforms.RandomResizedCrop(224),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(20),
    transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
    transforms.RandomAdjustSharpness(sharpness_factor=2),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])


def build_transforms(size: Tuple[int, int]) -> Tuple[transforms.Compose, transforms.Compose]:
    train_tf = transforms.Compose([
        transforms.Resize(size, interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.RandomResizedCrop(size, antialias=True),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize(size, interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.CenterCrop(size),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, val_tf


def _count_images_in_dir(root: str) -> int:
    exts = {".jpg", ".jpeg", ".png", ".ppm", ".bmp", ".pgm", ".tif", ".tiff", ".webp"}
    root_path = pathlib.Path(root)
    if not root_path.exists():
        return 0
    count = 0
    for p in root_path.rglob("*"):
        if p.is_file() and p.suffix.lower() in exts:
            count += 1
    return count


def build_dataloaders(cfg: TrainConfig):
    train_tf, val_tf = build_transforms(cfg.input_size)

    # Always build training dataset from train_dir
    full_train_ds_for_train = datasets.ImageFolder(cfg.train_dir, transform=train_tf)

    # If val_dir missing or empty, auto-split from train_dir
    val_count = _count_images_in_dir(cfg.val_dir)
    if val_count == 0:
        print(f"[Info] No validation images found in '{cfg.val_dir}'. Auto-splitting from '{cfg.train_dir}'.")
        full_train_ds_for_val = datasets.ImageFolder(cfg.train_dir, transform=val_tf)
        num_samples = len(full_train_ds_for_train)
        n_val = max(1, int(0.1 * num_samples))

        # Create a deterministic split
        g = torch.Generator().manual_seed(42)
        perm = torch.randperm(num_samples, generator=g)
        val_idx = perm[:n_val].tolist()
        train_idx = perm[n_val:].tolist()

        from torch.utils.data import Subset
        train_ds = Subset(full_train_ds_for_train, train_idx)
        val_ds = Subset(full_train_ds_for_val, val_idx)
        class_names = full_train_ds_for_train.classes
    else:
        # Use provided validation directory
        train_ds = full_train_ds_for_train
        val_ds = datasets.ImageFolder(cfg.val_dir, transform=val_tf)
        class_names = train_ds.dataset.classes if hasattr(train_ds, "dataset") else train_ds.classes

    # Use pinned memory only when CUDA is available
    pin = torch.cuda.is_available()
    train_loader = DataLoader(train_ds, batch_size=cfg.batch_size, shuffle=True, num_workers=cfg.num_workers, pin_memory=pin)
    val_loader = DataLoader(val_ds, batch_size=cfg.batch_size, shuffle=False, num_workers=cfg.num_workers, pin_memory=pin)
    print(f"[Info] Train samples: {len(train_ds)} | Val samples: {len(val_ds)} | Classes: {len(class_names)}")
    return train_loader, val_loader, class_names


def build_model(num_classes: int, use_pretrained: bool = True) -> nn.Module:
    if use_pretrained:
        try:
            weights = models.ResNet18_Weights.DEFAULT
        except Exception:
            # Fallback if weights enum not available
            weights = None
    else:
        weights = None
    model = models.resnet18(weights=weights)
    in_feats = model.fc.in_features
    model.fc = nn.Linear(in_feats, num_classes)
    return model


def create_model():
    # Use pretrained ResNet50
    model = models.resnet50(pretrained=True)
    
    # Freeze early layers
    for param in model.parameters():
        param.requires_grad = False
        
    # Replace final layer
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, 120)  # 120 dog breeds
    
    return model


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[float, float]:
    criterion = nn.CrossEntropyLoss()
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    with torch.no_grad():
        for images, targets in loader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            outputs = model(images)
            loss = criterion(outputs, targets)
            running_loss += loss.item() * images.size(0)
            _, preds = outputs.max(1)
            correct += preds.eq(targets).sum().item()
            total += targets.size(0)
    avg_loss = running_loss / max(1, total)
    acc = correct / max(1, total)
    return avg_loss, acc


def train(cfg: TrainConfig):
    os.makedirs(cfg.output_dir, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_loader, val_loader, class_names = build_dataloaders(cfg)

    model = build_model(num_classes=len(class_names), use_pretrained=cfg.use_pretrained).to(device)
    optimizer = optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)
    criterion = nn.CrossEntropyLoss()
    # Version-compatible AMP setup: prefer torch.cuda.amp when available
    use_cuda = device.type == "cuda"
    use_amp = cfg.mixed_precision and use_cuda
    scaler = None
    if use_amp:
        try:
            from torch.cuda.amp import GradScaler, autocast
            scaler = GradScaler(enabled=True)
            autocast_cm = autocast
        except Exception:
            scaler = None
            autocast_cm = None
    else:
        autocast_cm = None

    best_acc = 0.0
    best_path = os.path.join(cfg.output_dir, "best_state_dict.pth")

    for epoch in range(1, cfg.epochs + 1):
        model.train()
        running_loss = 0.0
        total = 0
        correct = 0
        for batch_idx, (images, targets) in enumerate(train_loader, start=1):
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)

            optimizer.zero_grad(set_to_none=True)
            if scaler is not None and autocast_cm is not None:
                with autocast_cm():
                    outputs = model(images)
                    loss = criterion(outputs, targets)
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            else:
                outputs = model(images)
                loss = criterion(outputs, targets)
                loss.backward()
                optimizer.step()

            running_loss += loss.item() * images.size(0)
            _, preds = outputs.max(1)
            correct += preds.eq(targets).sum().item()
            total += targets.size(0)

            if batch_idx % 50 == 0 or batch_idx == 1:
                curr_loss = running_loss / max(1, total)
                curr_acc = correct / max(1, total)
                print(f"Epoch {epoch} | Batch {batch_idx}/{len(train_loader)} | loss {curr_loss:.4f} acc {curr_acc:.4f}", flush=True)

        train_loss = running_loss / max(1, total)
        train_acc = correct / max(1, total)

        val_loss, val_acc = evaluate(model, val_loader, device)

        print(f"Epoch {epoch}/{cfg.epochs} | Train loss {train_loss:.4f} acc {train_acc:.4f} | Val loss {val_loss:.4f} acc {val_acc:.4f}")

        if val_acc > best_acc:
            best_acc = val_acc
            torch.save({
                "model_state": model.state_dict(),
                "num_classes": len(class_names),
                "class_names": class_names,
            }, best_path)

    # Save labels.json mapping index -> name
    labels_path = os.path.join(cfg.output_dir, "labels.json")
    labels_map = {str(i): name for i, name in enumerate(class_names)}
    with open(labels_path, "w", encoding="utf-8") as f:
        json.dump(labels_map, f, ensure_ascii=False, indent=2)
    print(f"Saved labels to {labels_path}")

    # Load best and export TorchScript
    checkpoint = torch.load(best_path, map_location=device)
    model = build_model(num_classes=len(class_names), use_pretrained=False)
    model.load_state_dict(checkpoint["model_state"]) 
    model.eval()
    model.to(device)

    scripted = torch.jit.script(model)
    script_path = os.path.join(cfg.output_dir, "dog_cnn.pth")
    scripted.save(script_path)
    print(f"Exported TorchScript model to {script_path}")


def parse_args() -> TrainConfig:
    parser = argparse.ArgumentParser(description="Train dog breed classifier (ResNet18)")
    parser.add_argument("--train_dir", default=os.path.join("data", "train_fixed"))
    parser.add_argument("--val_dir", default=os.path.join("data", "val_fixed"))
    parser.add_argument("--output_dir", default=os.path.join("models"))
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--num_workers", type=int, default=4)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--weight_decay", type=float, default=1e-4)
    parser.add_argument("--input_size", type=int, nargs=2, default=(224, 224))
    parser.add_argument("--no_amp", action="store_true", help="Disable mixed precision on CUDA")
    parser.add_argument("--no_pretrained", action="store_true", help="Do not load pretrained ImageNet weights (avoids network download)")
    args = parser.parse_args()
    return TrainConfig(
        train_dir=args.train_dir,
        val_dir=args.val_dir,
        output_dir=args.output_dir,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
        epochs=args.epochs,
        learning_rate=args.lr,
        weight_decay=args.weight_decay,
        input_size=(args.input_size[0], args.input_size[1]),
        mixed_precision=not args.no_amp,
        use_pretrained=not args.no_pretrained,
    )


if __name__ == "__main__":
    cfg = parse_args()
    train(cfg)


