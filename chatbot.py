import os
import json
from typing import Optional, Dict, Any, List

# Load environment variables from .env file if it exists
def load_env_file(path='.env'):
    """Load .env file variables into os.environ"""
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, val = line.split('=', 1)
                    os.environ[key.strip()] = val.strip().strip('"\'')

# Load .env on import
load_env_file()

# In-memory conversation history per session
_conversation_history: Dict[str, List[Dict[str, str]]] = {}

def get_or_create_conversation(session_id: str) -> List[Dict[str, str]]:
    """Get or create conversation history for a session."""
    if session_id not in _conversation_history:
        _conversation_history[session_id] = []
    return _conversation_history[session_id]

def generate_chat_response(
    message: str,
    breed_info: Dict[str, Any],
    session_id: str = "default",
    top_prediction: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate a chatbot response with conversation context.
    - Uses OpenAI (gpt-3.5-turbo) if valid OPENAI_API_KEY is set.
    - Falls back to enhanced local responder otherwise.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    
    # Skip OpenAI if API key is placeholder or invalid
    if api_key and (api_key.startswith("sk-your") or len(api_key) < 20):
        api_key = None
    
    system_prompt = (
        "You are an expert dog breed assistant. "
        "Provide comprehensive, accurate information about dog breeds, including characteristics, temperament, "
        "care requirements, health, training, and more. Be conversational and friendly."
    )
    
    # Try OpenAI only if valid API key exists
    if api_key:
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=api_key)
            conversation = get_or_create_conversation(session_id)
            
            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(conversation)
            messages.append({"role": "user", "content": message})
            
            try:
                resp = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    max_tokens=1024,
                    temperature=0.3,
                )
                response_text = resp.choices[0].message.content.strip()
                
                # Store in history
                conversation.append({"role": "user", "content": message})
                conversation.append({"role": "assistant", "content": response_text})
                
                # Keep last 20 messages
                if len(conversation) > 20:
                    _conversation_history[session_id] = conversation[-20:]
                
                return response_text
            except Exception as e:
                print(f"[CHATBOT] OpenAI API error: {str(e)[:100]}")
                return _local_responder(message, breed_info, top_prediction)
                
        except Exception as e:
            print(f"[CHATBOT] Error: {str(e)[:100]}")
            return _local_responder(message, breed_info, top_prediction)
    
    # Use local responder
    return _local_responder(message, breed_info, top_prediction)


def _local_responder(message: str, breed_info: Dict[str, Any], top_prediction: Optional[Dict[str, Any]]) -> str:
    """
    Enhanced local AI-like responder using breed database.
    """
    m = (message or "").lower()
    db = breed_info.get("breed_info", {}) if isinstance(breed_info, dict) else {}
    
    # Find matching breeds
    matched_breeds = []
    for key, info in db.items():
        name = key.replace("_", " ")
        name_lower = name.lower()
        
        if name_lower in m or any(word in m for word in name_lower.split()):
            matched_breeds.append((name.title(), info))
    
    # If we found matching breeds, provide comprehensive information
    if matched_breeds:
        breed_name, breed_data = matched_breeds[0]
        
        response = f"# {breed_name}\n\n"
        
        if isinstance(breed_data, dict):
            # Add all available information
            fields = [
                ("overview", "Overview"),
                ("temperament", "Temperament"),
                ("size", "Size"),
                ("energy_level", "Energy Level"),
                ("lifespan", "Lifespan"),
                ("care_requirements", "Care Requirements"),
                ("health_considerations", "Health Considerations"),
                ("price_range", "Price Range"),
                ("training_difficulty", "Training Difficulty"),
                ("good_for", "Good For"),
                ("not_good_for", "Not Ideal For"),
            ]
            
            for field_key, field_name in fields:
                value = breed_data.get(field_key)
                if value:
                    response += f"**{field_name}:** {value}\n\n"
        
        return response.strip()
    
    # If image uploaded, show prediction info
    if top_prediction and any(k in m for k in ("what", "which", "breed", "identify", "is this")):
        breed_name = top_prediction.get('breed', 'Unknown')
        confidence = float(top_prediction.get('confidence', 0))
        
        response = f"# Prediction Result\n\n**Breed:** {breed_name}\n**Confidence:** {confidence:.1f}%\n\n"
        
        # Find details about predicted breed
        for key, info in db.items():
            if key.replace("_", " ").lower() == breed_name.lower():
                if isinstance(info, dict):
                    if info.get("overview"):
                        response += f"**About {breed_name}:**\n{info.get('overview')}\n\n"
                    if info.get("temperament"):
                        response += f"**Temperament:** {info.get('temperament')}\n\n"
                break
        
        return response.strip()
    
    # General help message
    return (
        "# 🐕 Dog Breed Assistant\n\n"
        "I'm here to help you learn about dog breeds!\n\n"
        "**I can help with:**\n"
        "• Dog breed information and characteristics\n"
        "• Temperament, energy levels, and training\n"
        "• Care requirements and health considerations\n"
        "• Pricing information\n"
        "• Image identification - upload a dog photo\n\n"
        "**Try asking:**\n"
        "• Tell me about Golden Retrievers\n"
        "• What's a good family dog?\n"
        "• How much exercise does a Labrador need?\n"
        "• Upload an image to identify the breed"
    )
