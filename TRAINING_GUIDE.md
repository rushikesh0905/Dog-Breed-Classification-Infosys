# 🐕 Dog Breed Classification - Complete Training Guide

## 📋 Step-by-Step Model Training Process

### Prerequisites
- Python 3.8+
- PyTorch installed
- Your dataset organized in folders

---

## Step 1: Verify Your Data Structure ✅

Your data should be organized like this:
```
data/
├── train_fixed/
│   ├── affenpinscher/
│   │   ├── image1.jpg
│   │   ├── image2.jpg
│   │   └── ...
│   ├── afghan_hound/
│   └── ... (120 breed folders)
└── val_fixed/
    ├── affenpinscher/
    ├── afghan_hound/
    └── ... (120 breed folders)
```

**Verify:**
```bash
python -c "from pathlib import Path; train = Path('data/train_fixed'); print(f'Breeds: {len(list(train.iterdir()))}'); print(f'Total images: {sum(len(list(f.iterdir())) for f in train.iterdir() if f.is_dir())}')"
```

---

## Step 2: Install Dependencies 📦

```bash
pip install torch torchvision pillow numpy
```

---

## Step 3: Train the Model 🚀

### Quick Start (Recommended Settings)

```bash
python train_improved.py
```

This will use:
- **Architecture**: ResNet50 (best accuracy)
- **Epochs**: 30
- **Batch size**: 32
- **Learning rate**: 0.001
- **Pretrained**: Yes (ImageNet weights)

### Custom Training

```bash
# Train with more epochs for better accuracy
python train_improved.py --epochs 50 --batch_size 32

# Use smaller batch size if you have limited GPU memory
python train_improved.py --batch_size 16 --num_workers 2

# Use ResNet18 for faster training (lower accuracy)
python train_improved.py --architecture resnet18 --epochs 20

# Custom learning rate
python train_improved.py --lr 0.0005 --epochs 40
```

### Full Command with All Options

```bash
python train_improved.py \
    --train_dir data/train_fixed \
    --val_dir data/val_fixed \
    --output_dir models \
    --batch_size 32 \
    --num_workers 4 \
    --epochs 30 \
    --lr 0.001 \
    --weight_decay 0.0001 \
    --architecture resnet50
```

---

## Step 4: Monitor Training Progress 📊

During training, you'll see:
```
Epoch 1/30
  Batch 0/156 | Loss: 4.2341 | Acc: 0.0312
  Batch 50/156 | Loss: 2.1234 | Acc: 0.4567
  ...

Results:
  Train Loss: 1.8234 | Train Acc: 0.5432
  Val Loss: 1.9876 | Val Acc: 0.5123
  LR: 0.001000 | Time: 45.32s

✅ New best validation accuracy: 0.5123
💾 Saved checkpoint to models/best_model_resnet50.pth
```

**What to expect:**
- **Epoch 1-5**: Rapid improvement (loss decreases, accuracy increases)
- **Epoch 5-15**: Steady improvement
- **Epoch 15-30**: Fine-tuning (smaller improvements)

**Good signs:**
- ✅ Validation accuracy increases over epochs
- ✅ Validation loss decreases
- ✅ No overfitting (val acc close to train acc)

---

## Step 5: Training Output Files 📁

After training completes, you'll find:

```
models/
├── best_model_resnet50.pth      # Best model checkpoint
├── best_state_dict.pth           # Compatibility checkpoint
├── dog_cnn.pth                  # TorchScript model (best for inference)
└── labels.json                  # Breed name mappings
```

---

## Step 6: Verify Model Works ✅

Test the trained model:

```python
from model_loader import load_model_generic
from PIL import Image

# Load the model
model = load_model_generic(
    model_path="models/dog_cnn.pth",
    labels_path="models/labels.json"
)

# Test with an image
img = Image.open("path/to/your/test_image.jpg")
predictions = predict_image(model, img, top_k=5)
print("Top 5 predictions:", predictions)
```

---

## Step 7: Use in Flask App 🌐

Your Flask app will automatically use the new model! Just restart:

```bash
python app.py
```

The app will:
1. Try to load `models/dog_cnn.pth` (TorchScript - fastest)
2. Fallback to `models/best_state_dict.pth` if needed

---

## 🎯 Training Tips for Best Accuracy

### 1. **More Epochs = Better Accuracy**
```bash
# For best accuracy, train for 40-50 epochs
python train_improved.py --epochs 50
```

### 2. **Adjust Batch Size Based on GPU Memory**
- **GPU with 8GB+**: `--batch_size 32`
- **GPU with 4-8GB**: `--batch_size 16`
- **CPU only**: `--batch_size 8 --num_workers 2`

### 3. **Learning Rate Tuning**
- **Start high**: `--lr 0.001` (default)
- **If not improving**: `--lr 0.0005`
- **If unstable**: `--lr 0.0001`

### 4. **Architecture Selection**
- **ResNet50** (default): Best accuracy, slower training
- **ResNet18**: Faster training, slightly lower accuracy
- **EfficientNet-B4**: Good balance, requires more memory

### 5. **Training Time Estimates**
- **ResNet18**: ~2-3 hours (30 epochs)
- **ResNet50**: ~4-6 hours (30 epochs)
- **With GPU**: Much faster (30-60 minutes)

---

## 🔧 Troubleshooting

### Out of Memory Error
```bash
# Reduce batch size
python train_improved.py --batch_size 16

# Or use ResNet18 instead
python train_improved.py --architecture resnet18 --batch_size 32
```

### Training Too Slow
```bash
# Reduce number of workers
python train_improved.py --num_workers 2

# Use smaller architecture
python train_improved.py --architecture resnet18
```

### Low Accuracy
- Train for more epochs: `--epochs 50`
- Check if validation accuracy is improving
- Make sure your data is properly organized

---

## 📈 Expected Results

After 30 epochs with ResNet50:
- **Training Accuracy**: 85-95%
- **Validation Accuracy**: 80-90%
- **Inference Speed**: <100ms per image (with GPU)

---

## ✅ Final Checklist

- [ ] Data organized correctly
- [ ] Dependencies installed
- [ ] Training started successfully
- [ ] Model files saved to `models/` directory
- [ ] Flask app loads model without errors
- [ ] Predictions work correctly

---

## 🎉 Success!

Once training completes and you see:
```
MODEL TRAINING COMPLETE!
Best model: models/best_model_resnet50.pth
TorchScript model: models/dog_cnn.pth
Labels: models/labels.json
```

Your model is ready to use! Just restart your Flask app and start making predictions! 🐕✨

