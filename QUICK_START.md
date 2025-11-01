# 🚀 Quick Start - Train Your Model

## Fastest Way to Train

### Option 1: Double-click (Windows)
Just double-click `train_model.bat` and wait for training to complete!

### Option 2: Command Line
```bash
python train_improved.py
```

That's it! The script will:
- ✅ Use ResNet50 (best accuracy)
- ✅ Train for 30 epochs
- ✅ Save the model automatically
- ✅ Export TorchScript for fast inference

---

## What Happens During Training?

1. **Loading Data** (1-2 minutes)
   - Reads all images from `data/train_fixed/` and `data/val_fixed/`
   - Organizes them by breed

2. **Building Model** (1 minute)
   - Loads ResNet50 with pretrained ImageNet weights
   - Replaces final layer for 120 dog breeds

3. **Training** (2-6 hours depending on hardware)
   - Trains the model to recognize breeds
   - Saves best model after each epoch
   - Shows progress every 50 batches

4. **Export** (1 minute)
   - Saves best model checkpoint
   - Exports TorchScript model (`dog_cnn.pth`)
   - Creates labels file

---

## After Training

1. **Check Output:**
   ```
   models/
   ├── dog_cnn.pth              ← Use this in Flask app
   ├── best_model_resnet50.pth  ← Best checkpoint
   └── labels.json              ← Breed mappings
   ```

2. **Restart Flask App:**
   ```bash
   python app.py
   ```

3. **Test Predictions:**
   - Upload a dog image
   - See the breed predictions!

---

## Customize Training

```bash
# Train for longer (better accuracy)
python train_improved.py --epochs 50

# Faster training (slightly lower accuracy)
python train_improved.py --architecture resnet18 --epochs 20

# If you have limited GPU memory
python train_improved.py --batch_size 16
```

---

## Need Help?

See `TRAINING_GUIDE.md` for detailed instructions and troubleshooting.

**Happy Training! 🐕✨**

