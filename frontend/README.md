# PawFinder React Frontend

This folder contains the React frontend that mirrors the current Flask UI design and behavior.

## Run in Development

1. Start Flask backend at `http://localhost:5000` from the project root.
2. In this `frontend` folder, install dependencies:

```bash
npm install
```

3. Run React app:

```bash
npm run dev
```

The frontend runs on `http://localhost:5173` and calls backend APIs using `VITE_API_BASE` (defaults to `http://localhost:5000`).

## Environment

Copy `.env.example` to `.env` if needed and set:

```bash
VITE_API_BASE=http://localhost:5000
```

## Notes

- The visual style is kept close to your current Flask templates.
- Flask remains the backend/API server and session auth provider.
- Added backend JSON APIs used by React:
  - `GET /marketplace_items`
  - `GET /api/cart`
  - `GET /api/profile`
  - `POST /api/profile`
