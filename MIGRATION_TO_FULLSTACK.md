# PawFinder Full-Stack Migration (React + Flask API + SQLite + JWT)

This document describes the upgraded architecture and migration path while preserving the existing ML prediction logic.

## Target Folder Structure

```text
project-root/
  backend/
    app.py
    config.py
    extensions.py
    __init__.py
    models/
      __init__.py
      user.py
      cart_item.py
      chat_history.py
    routes/
      __init__.py
      auth_routes.py
      predict_routes.py
      chat_routes.py
      marketplace_routes.py
      profile_routes.py
      contact_routes.py
      file_routes.py
      health_routes.py
    services/
      ml_service.py
      chat_service.py
      breed_service.py
    database/
      init_db.py
      app.db   (auto-created)
    uploads/
  frontend/
    package.json
    vite.config.js
    src/
      App.jsx
      main.jsx
      components/
      pages/
      context/
      services/
      styles/
      assets/
    public/
      static/
        images/
  models/
  uploads/
  breed_info.json
  model_loader.py
  gradcam_tf.py
  gradcam_torch.py
  utils.py
```

## What Was Migrated

1. Flask template pages were replaced by React routes and components under `frontend/src/pages`.
2. Backend was modularized into route blueprints, services, and SQLAlchemy models.
3. SQLite models were introduced for users, cart items, and chat history.
4. JWT auth replaced session-based auth for API calls.
5. Existing ML logic remains intact and is reused from root files.

## API Endpoints (JSON)

- `POST /register`
- `POST /login`
- `GET /me`
- `POST /predict` (FormData with `image`)
- `POST /chat` (JSON or FormData)
- `GET /marketplace_items`
- `GET /api/profile`
- `POST /api/profile`
- `GET /api/cart`
- `POST /add_to_cart`
- `POST /remove_from_cart`
- `POST /clear_cart`
- `POST /contact`
- `GET /uploads/<filename>`

## Migration Steps

1. Install backend dependencies:
   - `pip install -r requirements.txt`
2. Install frontend dependencies:
   - `cd frontend && npm install`
3. Start backend API:
   - `python backend/app.py`
4. Start frontend:
   - `cd frontend && npm run dev`
5. Open frontend at `http://localhost:5173`.
6. Login with seeded users:
   - `admin / admin123`
   - `user / user123`
   - `demo / demo123`

## One-Click Start Scripts

From project root, you can use:

- `run_backend_api.bat` to start the new API backend (`backend/app.py`)
- `run_frontend.bat` to start React frontend (`frontend`)

After running backend script, verify with:

- `GET http://127.0.0.1:5000/health` should return JSON success

## Notes on ML Preservation

- Prediction flow still uses `model_loader.py`, `utils.py`, and existing model files from `models/`.
- No changes were made to model architecture, label loading, or prediction logic.
- Grad-CAM modules remain available and untouched.

## Next Hardening Steps (Recommended)

1. Add Alembic migrations for database versioning.
2. Move secrets to environment variables (`SECRET_KEY`, `JWT_SECRET_KEY`).
3. Add API tests for auth, predict, cart, and chat flows.
4. Add refresh tokens and token revocation for stricter auth security.
