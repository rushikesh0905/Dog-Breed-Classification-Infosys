# Dog Breed Classifier (Flask Web App)

A simple, beautiful Flask web application that predicts a dog breed from an input image using your saved CNN model. It supports both Keras/TensorFlow (.h5/.keras/.SavedModel) and PyTorch (.pth/.pt) model formats. The app auto-detects which framework to use based on the model file extension.

Important assumptions (defaults you can change):
- Only classical CNN models are assumed (no transfer-learning-specific dependency required). Any CNN is fine as long as it accepts 224x224 RGB and outputs class logits.
- Default input size: 224x224
- Normalization:
  - PyTorch: ImageNet mean [0.485, 0.456, 0.406], std [0.229, 0.224, 0.225]
  - Keras/TensorFlow: general ImageNet-style preprocessing: rescale [0,1] then `tf.keras.applications.resnet50.preprocess_input`
- Top-k default: 5
- Runs on CPU locally; if a CUDA GPU is available (PyTorch), it will be used automatically.

Paths you must set
- Place your model at MODEL_PATH and label map at LABELS_PATH:
  - MODEL_PATH default: `models/dog_cnn.h5` or `models/dog_cnn.pth`
  - LABELS_PATH default: `models/labels.json`
- You can also upload a model file and labels JSON in the sidebar.

## 🚀 Quick Start

### 1) Create and activate a virtual environment (optional but recommended)
```bash
python -m venv .venv
# Windows PowerShell:
. .venv\Scripts\Activate.ps1
# or CMD:
.\.venv\Scripts\activate
```

### 2) Install dependencies
```bash
pip install -r requirements.txt
```

### 3) (Option A) Train a model with your dataset
- Ensure your data is arranged as ImageFolder:
  - `data/train_fixed/<breed_name>/*.jpg`
  - `data/val_fixed/<breed_name>/*.jpg`
- Run training (ResNet18 transfer learning, TorchScript export):
```bash
python train.py --train_dir data/train_fixed --val_dir data/val_fixed --output_dir models --epochs 5 --batch_size 32
```
- Outputs:
  - `models/dog_cnn.pth` (TorchScript)
  - `models/labels.json`

### 3) (Option B) Put your model and labels into the `models/` folder
- Replace MODEL_PATH and LABELS_PATH in `app.py` if you keep them elsewhere.
- Example locations:
  - Keras/TensorFlow: `models/dog_cnn.h5` (or `.keras` / a SavedModel directory)
  - PyTorch (recommended): a TorchScript model `models/dog_cnn.pth` (scripted or traced)
- Provide a label map JSON file:
  - `models/labels.json` → e.g. `{"0":"beagle","1":"labrador",...}`

### 4) Run the app
```bash
python app.py
```

### 5) Login to access the classifier
Then open your browser to: `http://localhost:5000`

**Default Login Credentials:**
- **Username:** `admin` | **Password:** `admin123`
- **Username:** `user` | **Password:** `user123`
- **Username:** `demo` | **Password:** `demo123`

## ✨ Features

- 🔐 **Login System**: Secure authentication with session management
- 🎨 **Beautiful, modern UI**: Responsive design with gradient backgrounds and smooth animations
- 📤 **Drag & drop upload**: Simply drag and drop images onto the upload area
- 🎯 **Top-K predictions**: Adjustable number of breed predictions (1-10)
- 🎨 **Grad-CAM visualization**: See which parts of the image the model focused on
- ⚡ **Real-time results**: Get instant predictions with confidence percentages and progress bars
- 🧠 **Smart model loading**: Automatically handles both TorchScript and state_dict models
- 📱 **Mobile responsive**: Works perfectly on all devices

Grad-CAM
- Toggle "Show Grad-CAM" to visualize salient regions for the predicted class.
- Implementations provided for both TensorFlow/Keras (`gradcam_tf.py`) and PyTorch (`gradcam_torch.py`).
- The app tries to pick the last convolutional layer automatically; you can override the layer name/module in the code if necessary.

Exporting your models
- PyTorch (TorchScript)
```python
import torch

# Suppose `model` is your trained CNN (already in eval mode)
example = torch.randn(1, 3, 224, 224)
scripted = torch.jit.trace(model, example)  # or torch.jit.script(model)
torch.jit.save(scripted, 'models/dog_cnn.pth')
```
If you only have a state_dict, reconstruction of the architecture is not supported by this app. Please export a ScriptModule as above.

- Keras/TensorFlow
```python
# If you trained a Keras model `model`:
model.save('models/dog_cnn.h5')  # or .keras

# Or SavedModel directory:
model.save('models/saved_model_dir')
```

Labels and class count
- `labels.json` should map class indices (as strings) to human-readable names, e.g. `{"0": "beagle", "1": "labrador"}`.
- The app will warn if the number of logits from your model does not match the number of labels.

Docker (optional)
```bash
# Build
docker build -t dog-breed-classifier .

# Run (mount local models folder)
docker run --rm -p 5000:5000 -v %cd%/models:/app/models dog-breed-classifier

# Open http://localhost:5000
```

Troubleshooting
- Model fails to load: ensure the file extension matches the framework; for PyTorch use a TorchScript model (`torch.jit.save`).
- Shape issues: the app resizes to 224x224 and normalizes for ImageNet. If your model expects a different size or normalization, update `utils.py`.
- Port already in use: Change the port in `app.py` (default is 5000).

Project structure
```
app.py                # Flask web application
model_loader.py       # Model loading logic
utils.py              # Image preprocessing utilities
gradcam_tf.py         # TensorFlow Grad-CAM implementation
gradcam_torch.py      # PyTorch Grad-CAM implementation
requirements.txt      # Python dependencies
README.md             # This file
labels_example.json   # Example labels file
templates/
  └── index.html      # Frontend HTML/CSS/JavaScript
Dockerfile            # Docker configuration
models/               # Put your model and labels here
```

MongoDB + email setup

1. Copy [.env.example](.env.example) to `.env` in the project root.
2. Set `MONGO_URI` and `MONGO_DB_NAME` for your MongoDB server.
3. Set `EMAIL_USER` to your Gmail address.
4. Set `EMAIL_PASS` to a Gmail App Password.
5. Set `ADMIN_EMAIL=rrushikeshargade@gmail.com`.
6. Start the backend with the project venv Python, not the system Python.
7. Test login, register, cart, chat, profile, and contact.

Gmail App Password

Use Gmail 2-step verification, then generate an App Password for SMTP. Do not use your normal Gmail password in `.env`.

LICENSE
This project is provided as-is for local testing and education.
