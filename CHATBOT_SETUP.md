# Chatbot Setup & Configuration

## Quick Start

The chatbot is integrated into the web app at `/chat_ui` (click "Chat" in the navbar after logging in).

### Without OpenAI (Basic Mode)
By default, the chatbot uses a simple rule-based responder that answers questions from `breed_info.json`. It provides:
- Breed information when you mention a breed name.
- Image classification results if you upload an image.

**No setup needed** — just click "Chat" and start asking.

### With OpenAI (Full ChatGPT-like Mode) ⭐
To enable the full ChatGPT-like experience with comprehensive answers about any dog breed:

#### 1. Get an OpenAI API Key
1. Go to https://platform.openai.com/api/keys
2. Log in or create an account.
3. Create a new API key.
4. Copy the key (starts with `sk-...`).

#### 2. Configure the API Key

**Option A: Using `.env` file (Recommended)**
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and replace `sk-your-api-key-here` with your actual API key:
   ```
   OPENAI_API_KEY=sk-your-actual-key-here
   ```
3. Restart the Flask app — the `.env` file will be loaded automatically.

**Option B: Using Environment Variable (Windows PowerShell)**
```powershell
$env:OPENAI_API_KEY = 'sk-your-actual-key-here'
python app.py
```

**Option C: Using Environment Variable (Windows Command Prompt)**
```cmd
set OPENAI_API_KEY=sk-your-actual-key-here
python app.py
```

#### 3. Start the App
```bash
python app.py
```

#### 4. Test the Chatbot
1. Open http://localhost:5000 and log in.
2. Click "Chat" in the navbar.
3. Ask detailed questions like:
   - "Tell me everything about Golden Retrievers"
   - "What are the best dog breeds for families with kids?"
   - "How do I care for a Labrador Retriever?"
4. Upload an image and ask "What breed is this?"

---

## Features

### Conversation Context
- The chatbot remembers your conversation within a session.
- When you ask follow-up questions, it uses previous context.
- Conversation history is stored per user (per session).

### Image-based Queries
- Upload an image → the model identifies the breed → the chatbot provides info about that breed.

### Fallback Behavior
- If OpenAI API is unavailable or the key is invalid, the app automatically falls back to the basic responder.
- You'll still be able to chat, but with limited information.

---

## Pricing & Limits

### OpenAI Pricing
- **gpt-4**: ~$0.03 per 1K prompt tokens, $0.06 per 1K completion tokens
- **gpt-3.5-turbo** (fallback): ~$0.005 per 1K prompt tokens, $0.015 per 1K completion tokens
- Typical dog breed questions: 50–150 tokens (very cheap, ~$0.01 per conversation)

### Rate Limits
- Free tier: 3 requests/min
- Paid tier: Much higher limits

---

## Troubleshooting

### Chatbot not using OpenAI
1. Check that `.env` file has the correct API key (no quotes around the key value).
2. Verify you can access https://api.openai.com from your machine (check firewall).
3. Check browser console (F12 → Network tab) for error messages.
4. Check Flask server logs for `[CHATBOT]` or `openai` errors.

### API Key errors
- **Invalid API Key**: Double-check the key in `.env` — no extra spaces or quotes.
- **Account not set up for API**: Visit https://platform.openai.com and create a billing account.
- **Rate limited**: Wait a few seconds and retry.

### Model not available (gpt-4)
- The app tries gpt-4 first, then falls back to gpt-3.5-turbo if unavailable.
- Ensure your OpenAI account has API access enabled.

---

## Notes

- The `.env` file is loaded automatically when the Flask app starts.
- Keep your API key secret — never commit `.env` to version control (it's in `.gitignore`).
- Conversation history is stored in-memory per session. It resets when the app restarts (production apps should use a database).

---

## Next Steps

- Customize the chatbot's personality by editing the `system_prompt` in `chatbot.py`.
- Add database persistence for conversation history.
- Deploy to the cloud (Heroku, AWS, Azure) with environment variables.
