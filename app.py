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
import time
from dotenv import load_dotenv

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
from chatbot import generate_chat_response
from backend.models import (
    add_cart_item,
    append_chat_history,
    clear_cart_items,
    count_cart_items,
    create_contact_submission,
    create_user,
    find_user_by_username,
    find_user_by_username_or_email,
    get_cart_count,
    hash_password,
    list_cart_items,
    public_user_payload,
    remove_cart_item,
    update_user_profile,
    verify_password,
)
from backend.database.init_db import init_database, seed_demo_users
from backend.services.email_service import send_contact_email


load_dotenv()

def add_notification(message, type='info'):
    """Add a notification to the session"""
    if 'notifications' not in session:
        session['notifications'] = []
    session['notifications'].append({
        'message': message,
        'type': type,
        'timestamp': datetime.now().isoformat()
    })
    session.modified = True

app = Flask(__name__)
# During development, enable template auto-reload so HTML changes appear without restarting
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True

# Security and upload configurations
app.config.update(
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,  # 10MB max file size
    UPLOAD_FOLDER='uploads',
    SECRET_KEY=os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production-1234567890'),
    SESSION_COOKIE_SECURE=True,  # Only send cookies over HTTPS in production
    SESSION_COOKIE_HTTPONLY=True,  # Protect cookies from JS access
    SESSION_COOKIE_SAMESITE='Lax',  # CSRF protection
    PERMANENT_SESSION_LIFETIME=1800  # 30 minutes
)
# Allow insecure cookies for local development (HTTP). In production, set FLASK_ENV=production
if os.environ.get('FLASK_ENV', 'development').lower() != 'production':
    app.config['SESSION_COOKIE_SECURE'] = False
    print("[CONFIG] Running in development mode - SESSION_COOKIE_SECURE disabled for localhost HTTP")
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

# Additional user metadata for demo purposes
USERS_INFO = {
    'admin': {'email': 'admin@pawfinder.test', 'cart_count': 0, 'full_name': 'Administrator'},
    'user': {'email': 'user@pawfinder.test', 'cart_count': 1, 'full_name': 'Regular User'},
    'demo': {'email': 'demo@pawfinder.test', 'cart_count': 0, 'full_name': 'Demo User'},
}

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def get_request_data():
    """Read JSON or form payloads for compatibility with API and HTML forms."""
    return request.get_json(silent=True) or request.form or {}


def build_user_payload(username):
    """Return normalized user payload used by API responses."""
    user = find_user_by_username(username)
    if not user:
        user_meta = USERS_INFO.get(username, {})
        cart_count = len(session.get('cart', [])) if session.get('username') == username else user_meta.get('cart_count', 0)
        return {
            'username': username,
            'email': user_meta.get('email') or f'{username}@pawfinder.test',
            'full_name': user_meta.get('full_name') or username,
            'cart_count': cart_count,
        }

    return public_user_payload(user, cart_count=count_cart_items(username))


def wants_json_response():
    return request.is_json or 'application/json' in (request.headers.get('Accept') or '')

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
            'http://127.0.0.1:3000',
            'http://localhost:5173',  # Vite React dev server
            'http://127.0.0.1:5173',
            'http://localhost:4173',  # Vite preview
            'http://127.0.0.1:4173'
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
    os.path.join(MODELS_DIR, "best_state_dict.pth"),  # prefer state_dict (most robust)
    os.path.join(MODELS_DIR, "dog_cnn.pth"),          # TorchScript export (may be version-sensitive)
    os.path.join(MODELS_DIR, "dog_cnn.h5"),           # optional Keras model if present
]
DEFAULT_LABELS_PATH = os.path.join(MODELS_DIR, "labels.json")
DEFAULT_INPUT_SIZE = (224, 224)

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
        data = get_request_data()
        username = (data.get('username') or '').strip()
        password = data.get('password')

        user = find_user_by_username_or_email(username)
        if not user or not verify_password(password or '', user.get('password_hash', '')):
            return jsonify({'success': False, 'message': 'Invalid username or password'}), 401

        session['logged_in'] = True
        session['username'] = user['username']
        session['email'] = user.get('email')
        session['full_name'] = user.get('full_name')
        session['cart'] = []
        payload = build_user_payload(user['username'])

        if wants_json_response():
            return jsonify(
                {
                    'success': True,
                    'message': 'Login successful',
                    'redirect': url_for('index'),
                    'token': user['username'],
                    'user': payload,
                }
            )

        return redirect(url_for('index'))
    
    return render_template('login.html')


@app.route('/register', methods=['POST'])
def register():
    data = get_request_data()
    username = (data.get('username') or '').strip()
    password = data.get('password')
    email = (data.get('email') or '').strip().lower()
    full_name = (data.get('full_name') or '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required'}), 400

    user, error = create_user(username=username, email=email or f'{username}@pawfinder.test', password=password, full_name=full_name or username)
    if error:
        return jsonify({'success': False, 'message': error}), 409

    if wants_json_response():
        return jsonify({'success': True, 'message': 'Account created successfully', 'user': public_user_payload(user)})

    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    session.pop('notifications', None)
    wants_json = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest' or
        'application/json' in (request.headers.get('Accept') or '')
    )
    if wants_json:
        return jsonify({'success': True, 'message': 'Logged out'})
    return redirect(url_for('login'))


@app.route('/me', methods=['GET', 'OPTIONS'])
def me():
    """Compatibility endpoint used by React AuthContext."""
    if request.method == 'OPTIONS':
        return '', 200

    auth_header = request.headers.get('Authorization', '')
    token = auth_header.replace('Bearer ', '', 1).strip() if auth_header.startswith('Bearer ') else ''

    username = None
    if token:
        user = find_user_by_username(token)
        if user:
            username = token
    elif session.get('logged_in') and session.get('username'):
        user = find_user_by_username(session.get('username'))
        if user:
            username = session.get('username')

    if not username:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 200

    return jsonify({'success': True, 'user': build_user_payload(username)})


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
    username = session.get('username', None)
    user_info = USERS_INFO.get(username, {}) if username else {}
    cart_count = count_cart_items(username) if username else len(session.get('cart', []))
    return jsonify({
        'logged_in': session.get('logged_in', False),
        'username': username,
        'email': session.get('email') or user_info.get('email', None),
        'full_name': session.get('full_name') or user_info.get('full_name', None),
        'cart_count': cart_count
    })

@app.route('/predict', methods=['POST'])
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
            # Save file to uploads with a unique name so we can return a URL for the result
            filename = secure_filename(file.filename)
            basename, ext = os.path.splitext(filename)
            unique_name = f"{basename}_{int(time.time())}{ext}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
            file.save(save_path)
            print(f"Saved uploaded file to {save_path}")

            # Open and process image
            img = Image.open(save_path).convert('RGB')
            print(f"Successfully opened image: {img.size}")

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
            threshold=0.0  # Keep threshold low to show all predictions initially
        )
        
        print(f"[PREDICT] Processed {len(breed_names)} breeds")
        
        if not breed_names:
            return jsonify({
                'error': 'No valid predictions generated',
                'details': 'Failed to process model predictions'
            }), 500
        
        # Check if top prediction has sufficient confidence
        min_confidence_threshold = 0.0  # Always show predictions, no minimum threshold
        top_confidence = confidences[0] if confidences else 0

        # Always show predictions - no low confidence blocking
        # Format results for frontend
        predictions_list = []
        for breed, conf in zip(breed_names, confidences):
            breed_key = breed.lower().replace(' ', '_')
            breed_info = BREED_INFO.get('breed_info', {}).get(breed_key, {})
            # Fallbacks for missing metadata
            overview = breed_info.get('overview') or f"No detailed description available for {breed}."
            temperament = breed_info.get('temperament') or 'Information not available'
            price_range = breed_info.get('price_range') or 'Price not available'
            care_tips = breed_info.get('care_requirements') or 'Care information not available'

            pred_entry = {
                'breed': breed,
                'confidence': f"{conf:.1f}%",
                'confidence_raw': float(conf),
                'overview': overview,
                'temperament': temperament,
                'price_range': price_range,
                'care_tips': care_tips
            }
            predictions_list.append(pred_entry)
        
        # Build top_prediction with fallbacks; include URL to uploaded image for frontend preview
        top_key = breed_names[0].lower().replace(' ', '_')
        top_info = BREED_INFO.get('breed_info', {}).get(top_key, {})
        result = {
            'success': True,
            'predictions': predictions_list,
            'top_prediction': {
                'breed': breed_names[0],
                'confidence': f"{confidences[0]:.1f}%",
                'confidence_raw': float(confidences[0]),
                'overview': top_info.get('overview') or f"No detailed description available for {breed_names[0]}",
                'temperament': top_info.get('temperament') or 'Information not available',
                'price_range': top_info.get('price_range') or 'Price not available',
                'care_tips': top_info.get('care_requirements') or 'Care information not available'
            }
        }

        try:
            # If we saved the uploaded image, include a URL for the frontend to show
            if 'unique_name' in locals():
                result['result_image_url'] = url_for('uploaded_file', filename=unique_name)
        except Exception:
            pass
        
        print(f"[PREDICT] Success! Top prediction: {breed_names[0]} ({confidences[0]:.1f}%)")
        return jsonify(result)
        
    except FileNotFoundError as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[PREDICT ERROR] Model not found:\n{tb}")
        return jsonify({'success': False, 'error': f'Model loading failed: {str(e)}'}), 500
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[PREDICT ERROR]: {str(e)}\n{tb}")
        return jsonify({'success': False, 'error': f'Prediction failed: {str(e)}'}), 500


@app.route('/predict', methods=['GET'])
@login_required
def predict_page():
    # Simple page for uploading an image and showing results (uses same POST /predict endpoint)
    return render_template('predict.html')


@app.route('/chat', methods=['POST'])
@login_required
def chat():
    """Simple chat endpoint. Accepts JSON `{'message': '...'} ` or multipart form with `message` and optional `image` file.
    If an image is provided, we run the prediction and include the top prediction as context for the chatbot.
    """
    try:
        # Accept JSON or form data
        data = {}
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form or {}

        message = (data.get('message') or '').strip()
        top_prediction = None

        # If an image was uploaded, save it and run quick prediction to provide context to the chatbot
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                filename = secure_filename(file.filename)
                basename, ext = os.path.splitext(filename)
                unique_name = f"{basename}_{int(time.time())}{ext}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                file.save(save_path)
                try:
                    img = Image.open(save_path).convert('RGB')
                    loaded = get_or_load_model()
                    preds = predict_image(loaded, img, top_k=3)
                    if preds:
                        top_prediction = {'breed': preds[0][0], 'confidence': float(preds[0][1])}
                except Exception:
                    top_prediction = None

        # Get session ID for conversation history
        session_id = session.get('username', 'default')
        
        # Generate chatbot response (uses OpenAI if OPENAI_API_KEY set, otherwise local fallback)
        response_text = generate_chat_response(
            message=message,
            breed_info=BREED_INFO,
            session_id=session_id,
            top_prediction=top_prediction
        )
        if session_id and session_id != 'default':
            append_chat_history(session_id, message, response_text)
        add_notification("Message sent to dog assistant!", 'info')
        return jsonify({'success': True, 'response': response_text, 'top_prediction': top_prediction})

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[CHAT ERROR] {e}\n{tb}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/chat_ui', methods=['GET'])
@login_required
def chat_ui():
    """Render the chat UI page."""
    return render_template('chat.html')


@app.route('/profile')
@login_required
def profile():
    username = session.get('username')
    user = find_user_by_username(username) if username else None
    return render_template('profile.html', username=username, full_name=(user or {}).get('full_name') or session.get('full_name'), email=(user or {}).get('email') or session.get('email'))


@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    username = session.get('username')
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        if username:
            updated = update_user_profile(username, full_name=full_name, email=email)
            if updated:
                session['full_name'] = updated.get('full_name')
                session['email'] = updated.get('email')
        return redirect(url_for('profile'))
    user = find_user_by_username(username) if username else None
    return render_template('edit_profile.html', full_name=(user or {}).get('full_name') or session.get('full_name'), email=(user or {}).get('email') or session.get('email'))


@app.route('/orders')
@login_required
def orders():
    return render_template('orders.html')


@app.route('/history')
@login_required
def history():
    return render_template('history.html')


@app.route('/cart')
@login_required
def cart():
    username = session.get('username')
    cart_items = []
    if username:
        cart_items = [{k: v for k, v in item.items() if k != '_id'} for item in list_cart_items(username)]
    return render_template('cart.html', cart_items=cart_items)


@app.route('/add_to_cart', methods=['POST'])
@login_required
def add_to_cart():
    data = request.form or request.get_json() or {}
    breed = data.get('breed')
    price = data.get('price')
    if not breed:
        return jsonify({'success': False, 'message': 'Missing breed'}), 400
    username = session.get('username')
    if username:
        add_cart_item(username, breed, price)
        cart_count = count_cart_items(username)
    else:
        cart = session.get('cart', [])
        cart.append({'breed': breed, 'price': price})
        session['cart'] = cart
        cart_count = len(cart)
    add_notification(f"Added {breed} to cart!", 'success')
    return jsonify({'success': True, 'cart_count': cart_count})


@app.route('/remove_from_cart', methods=['POST'])
@login_required
def remove_from_cart():
    data = request.form or request.get_json() or {}
    breed = data.get('breed')
    username = session.get('username')
    if username:
        remove_cart_item(username, breed)
        cart_count = count_cart_items(username)
    else:
        cart = session.get('cart', [])
        new_cart = [item for item in cart if item.get('breed') != breed]
        session['cart'] = new_cart
        cart_count = len(new_cart)
    return jsonify({'success': True, 'cart_count': cart_count})


@app.route('/clear_cart', methods=['POST'])
@login_required
def clear_cart():
    username = session.get('username')
    if username:
        clear_cart_items(username)
    session['cart'] = []
    return jsonify({'success': True})


@app.route('/get_notifications')
@login_required
def get_notifications():
    notifications = session.get('notifications', [])
    return jsonify({'notifications': notifications})


@app.route('/clear_notifications', methods=['POST'])
@login_required
def clear_notifications():
    session['notifications'] = []
    return jsonify({'success': True})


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


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """Serve uploaded files from the uploads directory."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.context_processor
def inject_marketplace_items():
    # Provide a small helper to access sample marketplace items in templates if needed
    def get_marketplace_items(limit=12):
        items = []
        try:
            info = BREED_INFO.get('breed_info', {})
            for i, (k, v) in enumerate(info.items()):
                if i >= limit: break
                items.append({
                    'breed': k.replace('_',' ').title(),
                    'overview': v.get('overview',''),
                    'price_range': v.get('price_range'),
                    'price_display': v.get('price_range'),
                    'image_url': v.get('image_url')
                })
        except Exception:
            pass
        return items
    return dict(get_marketplace_items=get_marketplace_items)


@app.route('/marketplace')
def marketplace():
    items = inject_marketplace_items()['get_marketplace_items'](limit=12)
    return render_template('marketplace.html', items=items)


@app.route('/marketplace_items')
def marketplace_items():
    """Return marketplace cards as JSON for React frontend."""
    items = inject_marketplace_items()['get_marketplace_items'](limit=12)
    return jsonify({'success': True, 'items': items})


@app.route('/api/cart', methods=['GET'])
@login_required
def api_cart():
    """Return cart items and count for React frontend."""
    username = session.get('username')
    if username:
        cart_items = [{k: v for k, v in item.items() if k != '_id'} for item in list_cart_items(username)]
        return jsonify({'success': True, 'items': cart_items, 'cart_count': len(cart_items)})
    cart_items = session.get('cart', [])
    return jsonify({'success': True, 'items': cart_items, 'cart_count': len(cart_items)})


@app.route('/api/profile', methods=['GET'])
@login_required
def api_profile_get():
    """Return current profile information for React frontend."""
    username = session.get('username')
    user = find_user_by_username(username) if username else None
    return jsonify({
        'success': True,
        'username': username,
        'full_name': (user or {}).get('full_name') or session.get('full_name'),
        'email': (user or {}).get('email') or session.get('email')
    })


@app.route('/api/profile', methods=['POST'])
@login_required
def api_profile_update():
    """Update profile information from JSON or form payload."""
    username = session.get('username')
    data = request.form or request.get_json() or {}
    full_name = data.get('full_name')
    email = data.get('email')

    if username:
        updated = update_user_profile(username, full_name=full_name, email=email)
        if updated:
            session['full_name'] = updated.get('full_name')
            session['email'] = updated.get('email')

    return jsonify({'success': True, 'message': 'Profile updated successfully'})


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/contact', methods=['POST'])
def contact_submit():
    try:
        data = request.form or request.get_json(silent=True) or {}
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip()
        subject = (data.get('subject') or '').strip()
        message = (data.get('message') or '').strip()

        if not name or not email or not subject or not message:
            return jsonify({'success': False, 'message': 'All fields are required.'}), 400

        saved = create_contact_submission(name, email, subject, message)
        email_sent, email_error = send_contact_email(name, email, subject, message, saved.get('timestamp'))

        response = {
            'success': True,
            'saved': True,
            'email_sent': email_sent,
            'message': 'Thank you for your message! We\'ll get back to you soon.'
        }
        if not email_sent:
            response['warning'] = email_error or 'Contact saved, but email could not be sent.'

        return jsonify(response), 201 if email_sent else 200

    except Exception as e:
        print(f"[CONTACT ERROR]: {str(e)}")
        return jsonify({'success': False, 'message': 'Failed to send message. Please try again.'}), 500


if __name__ == '__main__':
    print("Starting Flask server...")

    try:
        init_database()
        seed_demo_users()
        print("✅ MongoDB collections initialized and demo users seeded")
    except Exception as exc:
        print(f"⚠️  MongoDB initialization skipped or failed: {exc}")
    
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

