"""
Improved Dog Breed Classification Training Script
Uses ResNet50 with proper training strategies for high accuracy
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from typing import Tuple
import pathlib

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from torch.optim.lr_scheduler import ReduceLROnPlateau, CosineAnnealingLR
import time


@dataclass
class TrainConfig:
    train_dir: str
    val_dir: str
    output_dir: str
    batch_size: int = 16  # Smaller batch size for better gradient estimates
    num_workers: int = 4
    epochs: int = 50  # More epochs for better training
    learning_rate: float = 5e-4  # Slightly higher learning rate for EfficientNet
    weight_decay: float = 1e-4
    input_size: Tuple[int, int] = (224, 224)
    use_pretrained: bool = True
    architecture: str = "efficientnet_b4"  # Changed from resnet50 to efficientnet_b4 for better accuracy


def build_transforms(size: Tuple[int, int]) -> Tuple[transforms.Compose, transforms.Compose]:
    """Build training and validation transforms with ADVANCED data augmentation"""
    train_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.RandomResizedCrop(size, scale=(0.6, 1.0), antialias=True),  # More aggressive cropping
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(20),  # Increased rotation
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.15),  # More color variation
        transforms.RandomAffine(degrees=0, translate=(0.15, 0.15), scale=(0.9, 1.1)),  # More affine transforms
        transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 2.0)),  # Add blur augmentation
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        transforms.RandomErasing(p=0.2, scale=(0.02, 0.2)),  # More aggressive random erasing
    ])
    
    val_tf = transforms.Compose([
        transforms.Resize(size, antialias=True),
        transforms.CenterCrop(size),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, val_tf


def build_model(architecture: str, num_classes: int, use_pretrained: bool = True) -> nn.Module:
    """Build the model architecture"""
    print(f"[MODEL] Building {architecture} with {num_classes} classes (pretrained={use_pretrained})")
    
    if architecture == "resnet50":
        try:
            weights = models.ResNet50_Weights.IMAGENET1K_V2 if use_pretrained else None
            model = models.resnet50(weights=weights)
        except:
            # Fallback for older PyTorch versions
            model = models.resnet50(pretrained=use_pretrained)
        in_features = model.fc.in_features
        # Replace final layer with dropout for better generalization
        model.fc = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(in_features, num_classes)
        )
        
    elif architecture == "resnet18":
        try:
            weights = models.ResNet18_Weights.IMAGENET1K_V1 if use_pretrained else None
            model = models.resnet18(weights=weights)
        except:
            model = models.resnet18(pretrained=use_pretrained)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(in_features, num_classes)
        )
        
    elif architecture == "efficientnet_b4":
        try:
            weights = models.EfficientNet_B4_Weights.IMAGENET1K_V1 if use_pretrained else None
            model = models.efficientnet_b4(weights=weights)
        except:
            model = models.efficientnet_b4(pretrained=use_pretrained)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(in_features, num_classes)
        )
    else:
        raise ValueError(f"Unknown architecture: {architecture}")
    
    print(f"[MODEL] Model built successfully. Final layer: {in_features} -> {num_classes}")
    return model


def build_dataloaders(cfg: TrainConfig):
    """Build data loaders for training and validation"""
    train_tf, val_tf = build_transforms(cfg.input_size)
    
    # Load datasets
    train_ds = datasets.ImageFolder(cfg.train_dir, transform=train_tf)
    val_ds = datasets.ImageFolder(cfg.val_dir, transform=val_tf)
    
    # Verify class names match
    if train_ds.classes != val_ds.classes:
        raise ValueError("Train and validation datasets have different class names!")
    
    class_names = train_ds.classes
    print(f"[DATA] Found {len(class_names)} classes")
    print(f"[DATA] Train samples: {len(train_ds)} | Val samples: {len(val_ds)}")
    
    # Create data loaders
    pin_memory = torch.cuda.is_available()
    train_loader = DataLoader(
        train_ds, 
        batch_size=cfg.batch_size, 
        shuffle=True, 
        num_workers=cfg.num_workers, 
        pin_memory=pin_memory,
        persistent_workers=True if cfg.num_workers > 0 else False
    )
    val_loader = DataLoader(
        val_ds, 
        batch_size=cfg.batch_size, 
        shuffle=False, 
        num_workers=cfg.num_workers, 
        pin_memory=pin_memory,
        persistent_workers=True if cfg.num_workers > 0 else False
    )
    
    return train_loader, val_loader, class_names


def train_epoch(model, loader, criterion, optimizer, device, scaler=None, autocast=None):
    """Train for one epoch"""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0
    
    for batch_idx, (images, targets) in enumerate(loader):
        images = images.to(device, non_blocking=True)
        targets = targets.to(device, non_blocking=True)
        
        optimizer.zero_grad(set_to_none=True)
        
        if scaler is not None and autocast is not None:
            with autocast():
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
        
        if batch_idx % 50 == 0:
            curr_acc = correct / max(1, total)
            curr_loss = running_loss / max(1, total)
            print(f"  Batch {batch_idx}/{len(loader)} | Loss: {curr_loss:.4f} | Acc: {curr_acc:.4f}")
    
    epoch_loss = running_loss / max(1, total)
    epoch_acc = correct / max(1, total)
    return epoch_loss, epoch_acc


def validate(model, loader, criterion, device):
    """Validate the model"""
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
    
    epoch_loss = running_loss / max(1, total)
    epoch_acc = correct / max(1, total)
    return epoch_loss, epoch_acc


def train(cfg: TrainConfig):
    """Main training function"""
    os.makedirs(cfg.output_dir, exist_ok=True)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\n{'='*60}")
    print(f"DOG BREED CLASSIFICATION TRAINING")
    print(f"{'='*60}")
    print(f"Device: {device}")
    print(f"Architecture: {cfg.architecture}")
    print(f"Epochs: {cfg.epochs}")
    print(f"Batch size: {cfg.batch_size}")
    print(f"Learning rate: {cfg.learning_rate}")
    print(f"{'='*60}\n")
    
    # Build data loaders
    train_loader, val_loader, class_names = build_dataloaders(cfg)
    
    # Build model
    model = build_model(cfg.architecture, len(class_names), cfg.use_pretrained).to(device)
    
    # Setup optimizer and scheduler - IMPROVED for better convergence
    optimizer = optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)
    scheduler = CosineAnnealingLR(optimizer, T_max=cfg.epochs, eta_min=1e-6)  # Better scheduler for deep networks
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)  # Label smoothing for better generalization
    
    # Mixed precision training
    scaler = None
    autocast = None
    if device.type == "cuda":
        try:
            from torch.cuda.amp import GradScaler, autocast
            scaler = GradScaler()
            print("[TRAIN] Using mixed precision training")
        except:
            print("[TRAIN] Mixed precision not available")
    
    # Training loop
    best_val_acc = 0.0
    best_path = os.path.join(cfg.output_dir, "best_model_resnet50.pth")
    
    print("\nStarting training...\n")
    
    for epoch in range(1, cfg.epochs + 1):
        start_time = time.time()
        
        print(f"\nEpoch {epoch}/{cfg.epochs}")
        print("-" * 60)
        
        # Train
        train_loss, train_acc = train_epoch(
            model, train_loader, criterion, optimizer, device, scaler, autocast
        )
        
        # Validate
        val_loss, val_acc = validate(model, val_loader, criterion, device)
        
        # Update learning rate
        scheduler.step()  # CosineAnnealingLR steps every epoch
        current_lr = optimizer.param_groups[0]['lr']
        
        epoch_time = time.time() - start_time
        
        print(f"\nResults:")
        print(f"  Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.4f}")
        print(f"  Val Loss: {val_loss:.4f} | Val Acc: {val_acc:.4f}")
        print(f"  LR: {current_lr:.6f} | Time: {epoch_time:.2f}s")
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            print(f"\n✅ New best validation accuracy: {best_val_acc:.4f}")
            
            # Save state dict
            torch.save({
                "model_state": model.state_dict(),
                "num_classes": len(class_names),
                "class_names": class_names,
                "architecture": cfg.architecture,
                "epoch": epoch,
                "val_acc": val_acc,
                "train_acc": train_acc,
            }, best_path)
            print(f"💾 Saved checkpoint to {best_path}")
    
    print(f"\n{'='*60}")
    print(f"Training completed!")
    print(f"Best validation accuracy: {best_val_acc:.4f}")
    print(f"{'='*60}\n")
    
    # Load best model and save final versions
    print("Loading best model for final export...")
    checkpoint = torch.load(best_path, map_location=device)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    
    # Save labels
    labels_path = os.path.join(cfg.output_dir, "labels.json")
    labels_map = {str(i): name for i, name in enumerate(class_names)}
    with open(labels_path, "w", encoding="utf-8") as f:
        json.dump(labels_map, f, ensure_ascii=False, indent=2)
    print(f"✅ Saved labels to {labels_path}")
    
    # Export TorchScript (most reliable for inference)
    try:
        print("Exporting TorchScript model...")
        model.to(device)
        model.eval()
        
        # Trace the model
        dummy_input = torch.randn(1, 3, cfg.input_size[0], cfg.input_size[1]).to(device)
        with torch.no_grad():
            traced_model = torch.jit.trace(model, dummy_input)
        
        script_path = os.path.join(cfg.output_dir, "dog_cnn.pth")
        traced_model.save(script_path)
        print(f"✅ Exported TorchScript model to {script_path}")
    except Exception as e:
        print(f"⚠️  TorchScript export failed: {e}")
        print("You can still use the state_dict model")
    
    # Also save a copy of best_state_dict.pth for compatibility
    compatibility_path = os.path.join(cfg.output_dir, "best_state_dict.pth")
    torch.save(checkpoint, compatibility_path)
    print(f"✅ Saved compatibility checkpoint to {compatibility_path}")
    
    print("\n" + "="*60)
    print("MODEL TRAINING COMPLETE!")
    print("="*60)
    print(f"Best model: {best_path}")
    print(f"TorchScript model: {script_path if 'script_path' in locals() else 'N/A'}")
    print(f"Labels: {labels_path}")
    print("="*60)


def parse_args() -> TrainConfig:
    parser = argparse.ArgumentParser(
        description="Train high-accuracy dog breed classifier with ResNet50",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "--train_dir", 
        default=os.path.join("data", "train_fixed"),
        help="Directory containing training images organized by breed"
    )
    parser.add_argument(
        "--val_dir", 
        default=os.path.join("data", "val_fixed"),
        help="Directory containing validation images organized by breed"
    )
    parser.add_argument(
        "--output_dir", 
        default=os.path.join("models"),
        help="Directory to save trained models"
    )
    parser.add_argument(
        "--batch_size", 
        type=int, 
        default=32,
        help="Batch size for training"
    )
    parser.add_argument(
        "--num_workers", 
        type=int, 
        default=4,
        help="Number of data loader workers"
    )
    parser.add_argument(
        "--epochs", 
        type=int, 
        default=30,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--lr", 
        type=float, 
        default=1e-3,
        help="Initial learning rate"
    )
    parser.add_argument(
        "--weight_decay", 
        type=float, 
        default=1e-4,
        help="Weight decay for optimizer"
    )
    parser.add_argument(
        "--architecture",
        type=str,
        default="resnet50",
        choices=["resnet18", "resnet50", "efficientnet_b4"],
        help="Model architecture to use"
    )
    parser.add_argument(
        "--no_pretrained", 
        action="store_true",
        help="Don't use pretrained ImageNet weights"
    )
    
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
        input_size=(224, 224),
        use_pretrained=not args.no_pretrained,
        architecture=args.architecture,
    )


if __name__ == "__main__":
    cfg = parse_args()
    train(cfg)

