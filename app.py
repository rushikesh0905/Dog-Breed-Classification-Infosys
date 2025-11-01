from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from flask_cors import CORS
import os
import json
import numpy as np
from PIL import Image
import io
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime

from utils import (
    load_image,
    draw_gradcam_on_image,
    process_prediction,
)
from model_loader import (
    load_model_generic,
    predict_image,
    get_model_info,
    LoadedModel,
)
from gradcam_tf import gradcam_heatmap_keras
from gradcam_torch import gradcam_heatmap_torch

app = Flask(__name__)

# Security and upload configurations
app.config.update(
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,  # 10MB max file size
    UPLOAD_FOLDER='uploads',
    SECRET_KEY='your-secret-key-change-this-in-production-1234567890',
    SESSION_COOKIE_SECURE=True,  # Only send cookies over HTTPS in production
    SESSION_COOKIE_HTTPONLY=True,  # Protect cookies from JS access
    SESSION_COOKIE_SAMESITE='Lax',  # CSRF protection
    PERMANENT_SESSION_LIFETIME=1800  # 30 minutes
)
# Load breed information database
breed_info_path = os.path.join(os.path.dirname(__file__), 'breed_info.json')
try:
    with open(breed_info_path, 'r', encoding='utf-8') as f:
        BREED_INFO = json.load(f)
    print("Successfully loaded breed information database")
except Exception as e:
    print(f"Error loading breed info: {e}")
    BREED_INFO = {"breed_info": {}, "general_tips": {}}
    print("Using empty breed database")


# Create upload folder
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Simple user database (in production, use a real database)
USERS = {
    'admin': 'admin123',
    'user': 'user123',
    'demo': 'demo123'
}

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Configure CORS properly
CORS(app, supports_credentials=True)

# Add security and CORS headers
@app.after_request
def after_request(response):
    origin = request.headers.get('Origin')
    if origin:
        # Allow specific origins - update this list based on your needs
        allowed_origins = [
            'http://localhost:5000',
            'http://127.0.0.1:5000',
            'http://localhost:3000',  # If using React dev server
            'http://127.0.0.1:3000'
        ]
        if origin in allowed_origins:
            response.headers.add('Access-Control-Allow-Origin', origin)
    
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Allow-Headers', 
                        'Content-Type, Authorization, X-Requested-With, X-CSRF-Token')
    response.headers.add('Access-Control-Allow-Methods', 
                        'GET, POST, PUT, DELETE, OPTIONS')
    response.headers.add('Access-Control-Expose-Headers', 
                        'Content-Length, Content-Range')
    
    # Security headers
    response.headers.add('X-Content-Type-Options', 'nosniff')
    response.headers.add('X-Frame-Options', 'SAMEORIGIN')
    response.headers.add('X-XSS-Protection', '1; mode=block')
    return response

# Handle OPTIONS requests for CORS
@app.route('/', methods=['OPTIONS'])
@app.route('/predict', methods=['OPTIONS'])
@app.route('/model_info', methods=['OPTIONS'])
def handle_options():
    return '', 204

# Default model paths (absolute)
BASE_DIR = os.path.dirname(__file__)
MODELS_DIR = os.path.join(BASE_DIR, 'models')
DEFAULT_MODEL_PATHS = [
    os.path.join(MODELS_DIR, "dog_cnn.pth"),  # prefer TorchScript (most robust)
    os.path.join(MODELS_DIR, "best_state_dict.pth"),  # fallback to state_dict
]
DEFAULT_LABELS_PATH = os.path.join(MODELS_DIR, "labels.json")
DEFAULT_INPUT_SIZE = (224, 224)

# Print model paths for debugging
print("\nDEBUG: Model Configuration")
print(f"BASE_DIR: {BASE_DIR}")
print(f"MODELS_DIR: {MODELS_DIR}")
for path in DEFAULT_MODEL_PATHS:
    print(f"Checking model path: {path} (exists: {os.path.exists(path)})")

# Global model cache
_loaded_model_cache = None


def get_or_load_model():
    """Load model with caching"""
    global _loaded_model_cache
    
    print("\n=== INITIALIZING MODEL ===")
    
    if _loaded_model_cache is not None:
        print("[MODEL] Using cached model")
        return _loaded_model_cache
        
    errors = []
    
    # Verify labels file exists first
    if not os.path.exists(DEFAULT_LABELS_PATH):
        raise FileNotFoundError(f"Labels file not found at {DEFAULT_LABELS_PATH}")
    
    # Find available model files
    model_files = [path for path in DEFAULT_MODEL_PATHS if os.path.exists(path)]
    if not model_files:
        raise FileNotFoundError(
            f"No model files found in models directory. Looked for: {', '.join(DEFAULT_MODEL_PATHS)}"
        )
    
    # Try loading models in preference order (TorchScript first - most reliable)
    for model_path in model_files:
        print(f"\n[MODEL] Attempting to load {model_path}")
        try:
            # Detect framework
            framework = "torch" if model_path.endswith(".pth") else "keras"
            print(f"[MODEL] Detected framework: {framework}")
            
            _loaded_model_cache = load_model_generic(
                model_path=model_path,
                labels_path=DEFAULT_LABELS_PATH,
                input_size=DEFAULT_INPUT_SIZE,
                framework_override=framework
            )
            
            print(f"[MODEL] ✅ Successfully loaded {framework} model from {model_path}")
            model_info = get_model_info(_loaded_model_cache)
            print(f"[MODEL] Model info: {model_info}")
            
            # Success! Return immediately
            return _loaded_model_cache
            
        except Exception as e:
            import traceback
            error_msg = f"Failed to load {model_path}: {str(e)}"
            errors.append(error_msg)
            print(f"[MODEL ERROR] ❌ {error_msg}")
            # Only print full traceback if it's the last model to try
            if model_path == model_files[-1]:
                print(traceback.format_exc())
            continue
                
    # If we got here, no models loaded successfully
    error_summary = "\n".join(f"- {err}" for err in errors)
    raise RuntimeError(
        f"Failed to load any model. Attempted {len(model_files)} files.\n\n"
        f"Models tried:\n" + "\n".join(f"- {path}" for path in model_files) + 
        f"\n\nErrors encountered:\n{error_summary}"
    )


@app.route('/')
def index():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username in USERS and USERS[username] == password:
            session['logged_in'] = True
            session['username'] = username
            return jsonify({'success': True, 'message': 'Login successful', 'redirect': url_for('index')})
        else:
            return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    return redirect(url_for('login'))


@app.route('/test', methods=['GET', 'POST'])
def test():
    """Simple test endpoint to check connectivity"""
    print("\n=== TEST ENDPOINT HIT ===")
    return jsonify({'status': 'success', 'message': 'Backend is working!', 'time': str(datetime.now())})

@app.route('/check_session')
def check_session():
    """Check if session is active"""
    print(f"\n=== CHECK SESSION ===")
    print(f"Logged in: {session.get('logged_in', False)}")
    print(f"Username: {session.get('username', 'None')}")
    return jsonify({
        'logged_in': session.get('logged_in', False),
        'username': session.get('username', None)
    })

@app.route('/predict', methods=['POST'])
@login_required
def predict():
    try:
        print("\n=== PREDICT ENDPOINT ===")
        
        # Debug request information
        print(f"Request Method: {request.method}")
        print(f"Content-Type: {request.content_type}")
        print(f"Files: {list(request.files.keys())}")
        print(f"Form data: {list(request.form.keys())}")
        print(f"Headers: {dict(request.headers)}")
        
        # Check if we have a file
        if 'image' not in request.files:
            print("No 'image' in request.files")
            return jsonify({
                'error': 'No image file provided',
                'details': 'The request must include a file with key "image"'
            }), 400
        
        file = request.files['image']
        if not file or file.filename == '':
            return jsonify({
                'error': 'No file selected',
                'details': 'A file was not properly uploaded'
            }), 400
            
        # Log file details
        print(f"Received file: {file.filename}")
        print(f"Content type: {file.content_type}")
        
        try:
            # Save file temporarily for debugging if needed
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(file.filename))
            file.save(temp_path)
            print(f"Saved temporary file to {temp_path}")
            
            # Open and process image
            img = Image.open(temp_path).convert('RGB')
            print(f"Successfully opened image: {img.size}")
            os.remove(temp_path)  # Clean up
            
        except Exception as img_err:
            print(f"Error processing image: {str(img_err)}")
            return jsonify({
                'error': 'Invalid image file',
                'details': str(img_err)
            }), 400
        
        # Optional top_k from client
        try:
            top_k = int(request.form.get('top_k', 5))
            top_k = max(1, min(top_k, 10))  # Clamp between 1 and 10
            print(f"Using top_k={top_k}")
        except Exception:
            top_k = 5
            print("Using default top_k=5")

        print(f"[PREDICT] Loading model and predicting with top_k={top_k}")
        loaded = get_or_load_model()
        
        print(f"[PREDICT] Making prediction...")
        predictions = predict_image(loaded, img, top_k=top_k)
        print(f"[PREDICT] Raw predictions: {predictions[:3]}...")  # Show first 3
        
        if not predictions:
            return jsonify({
                'error': 'Model returned no predictions',
                'details': 'The model did not generate any valid predictions'
            }), 500
        
        # Convert predictions to the format expected by process_prediction
        breed_names, confidences = process_prediction(
            predictions,
            loaded.labels,
            threshold=0.0  # Set threshold to 0 to show all predictions
        )
        
        print(f"[PREDICT] Processed {len(breed_names)} breeds")
        
        if not breed_names:
            return jsonify({
                'error': 'No valid predictions generated',
                'details': 'Failed to process model predictions'
            }), 500
        
        # Format results for frontend
        predictions_list = []
        for breed, conf in zip(breed_names, confidences):
            breed_key = breed.lower().replace(' ', '_')
            breed_info = BREED_INFO.get('breed_info', {}).get(breed_key, {})
            
            pred_entry = {
                'breed': breed,
                'confidence': f"{conf:.1f}%",
                'confidence_raw': float(conf),
                'overview': breed_info.get('overview', None)
            }
            predictions_list.append(pred_entry)
        
        result = {
            'success': True,
            'predictions': predictions_list,
            'top_prediction': {
                'breed': breed_names[0],
                'confidence': f"{confidences[0]:.1f}%",
                'confidence_raw': float(confidences[0])
            }
        }
        
        print(f"[PREDICT] Success! Top prediction: {breed_names[0]} ({confidences[0]:.1f}%)")
        return jsonify(result)
        
    except FileNotFoundError as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[PREDICT ERROR] Model not found:\n{tb}")
        return jsonify({'error': f'Model loading failed: {str(e)}'}), 500
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[PREDICT ERROR]: {str(e)}\n{tb}")
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500


@app.route('/model_info')
@login_required
def model_info():
    try:
        print("\n=== MODEL INFO REQUEST ===")
        loaded = get_or_load_model()
        info = get_model_info(loaded)
        
        # Find model name from the actual loaded model path
        info['model_name'] = 'Unknown'
        for path in DEFAULT_MODEL_PATHS:
            if os.path.exists(path):
                info['model_name'] = os.path.basename(path)
                info['model_path'] = path
                break
        
        print(f"[MODEL_INFO] Success: {info}")
        return jsonify(info)
    except FileNotFoundError as e:
        import traceback
        tb = traceback.format_exc()
        error_msg = f"Model not found. Please check that model files exist in the 'models' directory. Details: {str(e)}"
        print(f"[MODEL_INFO ERROR]: {error_msg}\n{tb}")
        return jsonify({'error': error_msg}), 500
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        error_msg = f"Failed to load model info: {str(e)}"
        print(f"[MODEL_INFO ERROR]: {error_msg}\n{tb}")
        return jsonify({'error': error_msg}), 500


if __name__ == '__main__':
    print("Starting Flask server...")
    
    # Preload model on startup to catch any errors early
    print("\n" + "="*50)
    print("PRELOADING MODEL...")
    print("="*50)
    try:
        _ = get_or_load_model()
        print("✅ Model preloaded successfully!")
    except Exception as e:
        print(f"⚠️  WARNING: Model preload failed: {e}")
        print("The model will be loaded on first prediction request.")
        print("="*50 + "\n")
    
    print("\nOpen your browser to http://localhost:5000")
    print("\nLogin credentials:")
    print("  Username: admin, Password: admin123")
    print("  Username: user, Password: user123")
    print("  Username: demo, Password: demo123")
    print("\n" + "="*50)
    print("NOTICE: Running with debug=True causes frequent reloads")
    print("If you see constant reloading, server is working fine.")
    print("The session might expire after each reload.")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)

