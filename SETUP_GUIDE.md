# 🐕 Dog Breed Classification - Setup Guide

## ✅ What's New in This Version

### 🔐 **Login System**
- Secure authentication with session management
- Default credentials provided for quick access
- Protected routes ensure only logged-in users can access the classifier

### 🎨 **Beautiful Modern UI**
- Gradient backgrounds with smooth animations
- Drag & drop image upload functionality
- Real-time breed predictions with confidence scores
- Grad-CAM visualization for model interpretability
- Fully responsive design for all devices

### 🧠 **Smart Model Loading**
- Automatically handles both TorchScript and state_dict models
- Improved error messages for debugging
- Better model loading fallback mechanisms

### 🐛 **Bug Fixes**
- Fixed fetch errors in image upload
- Fixed model loading issues
- Improved error handling throughout the application

---

## 📋 Prerequisites

Before you begin, ensure you have:
- Python 3.8 or higher
- pip package manager
- (Optional) CUDA-capable GPU for faster inference

---

## 🚀 Installation Steps

### Step 1: Setup Virtual Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
. .venv\Scripts\Activate.ps1

# Windows CMD:
.\.venv\Scripts\activate

# Linux/Mac:
source .venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Prepare Your Model

You have two options:

#### Option A: Use Existing Model
If you already have a trained model:
1. Place your model file in `models/` directory
   - PyTorch: `models/dog_cnn.pth` or `models/best_state_dict.pth`
   - Keras/TensorFlow: `models/dog_cnn.h5`
2. Ensure `models/labels.json` exists with breed labels

#### Option B: Train a New Model
```bash
python train.py --train_dir data/train_fixed --val_dir data/val_fixed --output_dir models --epochs 5 --batch_size 32
```

---

## 🎮 Running the Application

### Start the Server
```bash
python app.py
```

### Access the Application
1. Open your browser and navigate to: `http://localhost:5000`
2. You'll be redirected to the login page

### Login Credentials
Use one of these default accounts:
- **Username:** `admin` | **Password:** `admin123`
- **Username:** `user` | **Password:** `user123`
- **Username:** `demo` | **Password:** `demo123`

---

## 📸 How to Use

### 1. Login
- Enter your username and password on the login page
- Click "Login" button

### 2. Upload Image
- **Method 1:** Click on the upload area to browse files
- **Method 2:** Drag and drop an image onto the upload area

### 3. Configure Settings
- **Top Predictions:** Choose how many breeds to show (1-10)
- **Show Grad-CAM:** Toggle to visualize which parts of the image the model focuses on

### 4. Analyze
- Click "🔍 Analyze Image" button
- Wait for results (usually 1-3 seconds)

### 5. View Results
- Top breed predictions with confidence percentages
- Progress bars showing prediction confidence
- (Optional) Grad-CAM heatmap visualization

---

## 🔧 Troubleshooting

### Problem: "Model file not found"
**Solution:** Ensure your model file exists in the `models/` directory and is named correctly:
- `models/dog_cnn.pth`
- `models/dog_cnn.h5`
- `models/best_state_dict.pth`

### Problem: "Failed to load model"
**Solution:** The app now supports both TorchScript and state_dict formats. If you have a state_dict:
1. Make sure `models/labels.json` exists
2. The app will automatically reconstruct the ResNet18 model architecture

### Problem: "Fetch error" when uploading images
**Solution:** 
1. Make sure the Flask server is running
2. Check browser console for specific error messages
3. Ensure image file is less than 10MB
4. Verify file format is supported (JPG, PNG, etc.)

### Problem: Port 5000 is already in use
**Solution:** Change the port in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Change 5000 to 5001
```

### Problem: Login not working
**Solution:**
1. Check if session cookies are enabled in your browser
2. Clear browser cache and cookies
3. Try a different browser

---

## 📁 Project Structure

```
Infosys_Dog_breed_classification_project/
├── app.py                 # Main Flask application with login
├── model_loader.py       # Model loading (TorchScript & state_dict)
├── utils.py              # Image preprocessing utilities
├── gradcam_tf.py         # TensorFlow Grad-CAM
├── gradcam_torch.py      # PyTorch Grad-CAM
├── train.py              # Model training script
├── requirements.txt      # Python dependencies
├── README.md             # Project documentation
├── SETUP_GUIDE.md        # This file
├── templates/
│   ├── login.html        # Beautiful login page
│   └── index.html        # Main classifier UI
├── models/
│   ├── labels.json       # Breed labels mapping
│   ├── dog_cnn.pth       # Trained model (any format)
│   └── best_state_dict.pth
└── data/
    ├── train_fixed/      # Training images
    └── val_fixed/        # Validation images
```

---

## 🎨 Features Breakdown

### Login System
- Session-based authentication
- Password-protected access
- User-friendly error messages
- Auto-redirect after login

### Modern UI
- Gradient backgrounds with animations
- Smooth transitions and hover effects
- Mobile-responsive design
- Professional color scheme

### Upload Functionality
- Drag & drop support
- Click to browse
- Image preview
- File validation

### Prediction System
- Real-time analysis
- Top-K predictions
- Confidence scores
- Visual progress bars

### Grad-CAM Visualization
- Heatmap overlay on images
- Shows model attention
- Toggle on/off
- Color-coded intensity

---

## 🔐 Security Notes

⚠️ **Important:** For production use:
1. Change the SECRET_KEY in `app.py`
2. Use a proper database instead of hardcoded users
3. Implement password hashing (bcrypt)
4. Add CSRF protection
5. Use HTTPS for encrypted connections

---

## 📞 Support

If you encounter any issues:
1. Check the troubleshooting section above
2. Review error messages in the browser console
3. Check Flask server logs in the terminal
4. Ensure all dependencies are installed correctly

---

## 🎉 You're All Set!

The Dog Breed Classifier is now ready to use. Login with your credentials and start identifying dog breeds!

**Enjoy your AI-powered breed classifier! 🐕✨**

