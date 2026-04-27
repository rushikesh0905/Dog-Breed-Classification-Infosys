import json


def normalize_breed_key(breed_name: str) -> str:
    return (breed_name or "").strip().lower().replace(" ", "_").replace("-", "_")


def get_breed_details(breed_name: str, breed_info: dict):
    info = (breed_info or {}).get("breed_info", {})
    breed_key = normalize_breed_key(breed_name)
    data = info.get(breed_key, {})

    if not data:
        return {
            "name": breed_name,
            "overview": f"No detailed breed information available for {breed_name}.",
        }

    return {
        "name": data.get("name") or breed_name,
        "overview": data.get("overview"),
        "characteristics": data.get("characteristics"),
        "temperament": data.get("temperament"),
        "care_requirements": data.get("care_requirements"),
        "health": data.get("health"),
        "living_conditions": data.get("living_conditions"),
        "history": data.get("history"),
        "price_range": data.get("price_range"),
        "image_url": data.get("image_url"),
    }


def load_breed_info(path: str):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"breed_info": {}, "general_tips": {}}


def get_marketplace_items(breed_info: dict, limit: int = 12):
    items = []
    info = (breed_info or {}).get("breed_info", {})
    for i, (k, v) in enumerate(info.items()):
        if i >= limit:
            break
        items.append(
            {
                "breed": k.replace("_", " ").title(),
                "overview": v.get("overview", ""),
                "price_range": v.get("price_range"),
                "price_display": v.get("price_range"),
                "image_url": v.get("image_url"),
                "age": v.get("age"),
                "breed_type": v.get("breed_type"),
            }
        )
    return items
