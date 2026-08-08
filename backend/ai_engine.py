import numpy as np
from PIL import Image
import tensorflow as tf
import io
import os
import json
from typing import Dict, List, Optional

# Paths to models
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
NEW_MODELS_DIR = os.path.join(BASE_DIR, "new_models")

# Load specialized model paths
SPECIALIZED_MODELS = {
    "corn": os.path.join(MODELS_DIR, "specialized", "corn_model.h5"),
    "cotton": os.path.join(MODELS_DIR, "specialized", "cotton_model.keras"),
    "paddy": os.path.join(MODELS_DIR, "specialized", "paddy_model.h5"),
    "general": os.path.join(NEW_MODELS_DIR, "crop_disease_model.keras")
}

LEAF_MODEL_PATH = os.path.join(NEW_MODELS_DIR, "leaf_classifier.keras")

# Class mappings
CLASS_MAPPINGS = {
    "corn": ["Blight", "Common_Rust", "Gray_Leaf_Spot", "Healthy"],
    "cotton": ["bacterial_blight", "curl_virus", "fussarium_wilt", "healthy"],
    "paddy": [
        "bacterial_leaf_blight", "bacterial_leaf_streak", "bacterial_panicle_blight", 
        "blast", "brown_spot", "dead_heart", "downy_mildew", "hispa", "normal", "tungro"
    ],
    "general": [
        "Pepper__bell___Bacterial_spot", "Pepper__bell___healthy",
        "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
        "Tomato_Bacterial_spot", "Tomato_Early_blight", "Tomato_Late_blight",
        "Tomato_Leaf_Mold", "Tomato_Septoria_leaf_spot",
        "Tomato_Spider_mites_Two_spotted_spider_mite", "Tomato__Target_Spot",
        "Tomato__Tomato_YellowLeaf__Curl_Virus", "Tomato__Tomato_mosaic_virus",
        "Tomato_healthy"
    ]
}

class MultiCropDetector:
    def __init__(self):
        self.models = {}
        self.leaf_model = None
        self.current_crop = "general"
        
    def _get_model(self, crop_type: str):
        if crop_type not in SPECIALIZED_MODELS:
            crop_type = "general"
            
        if crop_type not in self.models:
            model_path = SPECIALIZED_MODELS[crop_type]
            if os.path.exists(model_path):
                print(f"Loading {crop_type} model from {model_path}...")
                self.models[crop_type] = tf.keras.models.load_model(model_path)
            else:
                print(f"Warning: Model for {crop_type} not found at {model_path}")
                return None
        return self.models[crop_type]

    def _get_leaf_model(self):
        if self.leaf_model is None:
            if os.path.exists(LEAF_MODEL_PATH):
                print(f"Loading leaf classifier from {LEAF_MODEL_PATH}...")
                self.leaf_model = tf.keras.models.load_model(LEAF_MODEL_PATH)
        return self.leaf_model

    def preprocess_image(self, image_bytes):
        img = Image.open(io.BytesIO(image_bytes))
        img = img.convert("RGB").resize((224, 224))
        img_array = np.array(img, dtype=np.float32) / 255.0
        return np.expand_dims(img_array, axis=0)

    def predict(self, image_bytes, crop_type: str = "general"):
        # 1. Preprocess
        img_array = self.preprocess_image(image_bytes)
        
        # 2. Soft Leaf Quality Check (No hard rejection)
        is_valid_leaf = True
        leaf_model = self._get_leaf_model()
        if leaf_model:
            leaf_prob = float(leaf_model.predict(img_array, verbose=0)[0][0])
            print(f"DEBUG: leaf classifier prediction probability: {leaf_prob}")
            # Flag as invalid leaf if >= 85% sure it's NOT a leaf
            if leaf_prob >= 0.85:
                is_valid_leaf = False

        # 3. --- AUTO-ROUTING ---
        # We run all models and see which one is most 'confident' about the image.
        expert_results = []
        for type_key in SPECIALIZED_MODELS.keys():
            model = self._get_model(type_key)
            if not model: continue
            
            preds = model.predict(img_array, verbose=0)[0]
            
            top_idx = np.argmax(preds)
            conf = float(preds[top_idx])
            class_names = CLASS_MAPPINGS.get(type_key, CLASS_MAPPINGS["general"])
            
            expert_results.append({
                "crop": type_key,
                "confidence": conf,
                "class": class_names[top_idx],
                "all_preds": preds
            })
            
        # Select the 'Winner' based on confidence
        if not expert_results:
            return {
                "disease_name": "System Error",
                "confidence": 0.0,
                "description": "Classification models could not be loaded. Please check backend logs.",
                "treatment": "N/A",
                "prevention": [],
                "severity": "low",
                "low_confidence": True,
                "is_valid_leaf": False
            }
            
        # We favor specialized models (Corn/Cotton/Paddy) if they are > 60% sure
        winner = max(expert_results, key=lambda x: x["confidence"])
        
        # 4. Format Result
        predicted_class = winner["class"]
        confidence = winner["confidence"]
        detected_crop = winner["crop"]
        
        print(f"DEBUG: Auto-Router selected {detected_crop.upper()} (Confidence: {round(confidence, 2)})")

        # Import advisory helper from new_models
        import sys
        sys.path.append(os.path.join(BASE_DIR, "new_models"))
        from advisory import get_leaf_advisory, enrich_farmer_advisory
        from utils import is_healthy

        healthy = is_healthy(predicted_class)
        confidence_pct = confidence * 100.0
        
        # Fetch detailed advisory guidance
        advisory = get_leaf_advisory(predicted_class, confidence_pct)
        advisory = enrich_farmer_advisory(predicted_class, confidence_pct, advisory, healthy)

        # Build treatment details
        chem_steps = advisory.get("chemical_treatment", [])
        org_steps = advisory.get("organic_treatment", [])
        
        treatments = []
        if org_steps:
            treatments.append("Organic Treatment:\n" + "\n".join(f"- {t}" for t in org_steps))
        if chem_steps:
            treatments.append("Chemical Treatment:\n" + "\n".join(f"- {t}" for t in chem_steps))
            
        treatment_text = "\n\n".join(treatments) if treatments else "Consult a local agricultural extension for treatments."
        
        import re
        display_name = re.sub(r'\s+', ' ', predicted_class.replace("___", " - ").replace("_", " "))
        severity_level = "low" if healthy else advisory.get("severity", "medium").lower()

        # Build description with warning if not identified as leaf
        cause_desc = advisory.get("cause") or f"Automatically detected {detected_crop.upper()} leaf with {predicted_class}."
        if not is_valid_leaf:
            cause_desc = "\u26a0\ufe0f NOTE: The AI had difficulty identifying a clear leaf in this image (please verify this is a centered, well-lit photo of a leaf). " + cause_desc

        return {
            "disease_name": display_name,
            "confidence": confidence,
            "description": cause_desc,
            "treatment": treatment_text,
            "prevention": advisory.get("prevention") or ["Maintain proper irrigation", "Regularly scout for pests"],
            "severity": severity_level,
            "low_confidence": confidence < 0.65,
            "is_valid_leaf": is_valid_leaf,
            "detected_crop": detected_crop
        }

detector = MultiCropDetector()
