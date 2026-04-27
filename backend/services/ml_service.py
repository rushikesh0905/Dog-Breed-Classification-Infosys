import os
import time
import sys
from PIL import Image
from werkzeug.utils import secure_filename


BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from utils import process_prediction
from model_loader import load_model_generic, predict_image


class MLService:
    def __init__(self, models_dir: str, upload_folder: str, breed_info: dict):
        self.models_dir = models_dir
        self.upload_folder = upload_folder
        self.breed_info = breed_info
        self._cache = None

        self.default_model_paths = [
            os.path.join(models_dir, "best_state_dict.pth"),
            os.path.join(models_dir, "dog_cnn.pth"),
            os.path.join(models_dir, "dog_cnn.h5"),
        ]
        self.labels_path = os.path.join(models_dir, "labels.json")
        self.input_size = (224, 224)

    def _load_model(self):
        if self._cache is not None:
            return self._cache

        if not os.path.exists(self.labels_path):
            raise FileNotFoundError(f"Labels file not found: {self.labels_path}")

        candidates = [path for path in self.default_model_paths if os.path.exists(path)]
        if not candidates:
            raise FileNotFoundError("No model files found in models directory")

        errors = []
        for model_path in candidates:
            try:
                framework = "torch" if model_path.endswith(".pth") else "keras"
                self._cache = load_model_generic(
                    model_path=model_path,
                    labels_path=self.labels_path,
                    input_size=self.input_size,
                    framework_override=framework,
                )
                return self._cache
            except Exception as exc:
                errors.append(f"{model_path}: {exc}")

        raise RuntimeError("Failed to load any model. " + " | ".join(errors))

    def save_upload(self, file_storage):
        filename = secure_filename(file_storage.filename)
        basename, ext = os.path.splitext(filename)
        unique_name = f"{basename}_{int(time.time())}{ext}"
        save_path = os.path.join(self.upload_folder, unique_name)
        file_storage.save(save_path)
        return unique_name, save_path

    def predict(self, image_path: str, top_k: int = 5):
        loaded = self._load_model()
        img = Image.open(image_path).convert("RGB")
        predictions = predict_image(loaded, img, top_k=top_k)

        breed_names, confidences = process_prediction(
            predictions,
            loaded.labels,
            threshold=0.0,
        )

        predictions_list = []
        for breed, conf in zip(breed_names, confidences):
            breed_key = breed.lower().replace(" ", "_")
            info = self.breed_info.get("breed_info", {}).get(breed_key, {})
            predictions_list.append(
                {
                    "breed": breed,
                    "confidence": f"{conf:.1f}%",
                    "confidence_raw": float(conf),
                    "overview": info.get("overview") or f"No detailed description available for {breed}.",
                    "temperament": info.get("temperament") or "Information not available",
                    "price_range": info.get("price_range") or "Price not available",
                    "care_tips": info.get("care_requirements") or "Care information not available",
                }
            )

        return {
            "predictions": predictions_list,
            "top_prediction": predictions_list[0] if predictions_list else None,
        }
