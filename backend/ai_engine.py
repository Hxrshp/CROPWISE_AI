import numpy as np
from PIL import Image
import tensorflow as tf
import io
import os
import json

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "plant_disease_model.h5")
CLASS_MAPPING_PATH = os.path.join(os.path.dirname(__file__), "models", "class_mapping.json")

from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

class DiseaseDetector:
    def __init__(self):
        self.model = None
        self.class_names = []
        self.load_class_mapping()
        self.load_model()

    def load_class_mapping(self):
        """Load class names from the JSON file generated during training"""
        if os.path.exists(CLASS_MAPPING_PATH):
            try:
                with open(CLASS_MAPPING_PATH, 'r') as f:
                    class_mapping = json.load(f)
                # Convert string keys to integers and sort by index
                self.class_names = [class_mapping[str(i)] for i in range(len(class_mapping))]
                print(f"✓ Loaded {len(self.class_names)} class names from {CLASS_MAPPING_PATH}")
            except Exception as e:
                print(f"Failed to load class mapping: {e}")
                self.class_names = self._get_default_class_names()
        else:
            print(f"Class mapping file not found at {CLASS_MAPPING_PATH}. Using default class names.")
            self.class_names = self._get_default_class_names()

    def _get_default_class_names(self):
        """Fallback class names (PlantVillage dataset)"""
        return [
            'Apple___Apple_scab', 'Apple___Black_rot', 'Apple___Cedar_apple_rust', 'Apple___healthy',
            'Blueberry___healthy', 'Cherry_(including_sour)___Powdery_mildew', 'Cherry_(including_sour)___healthy',
            'Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot', 'Corn_(maize)___Common_rust_',
            'Corn_(maize)___Northern_Leaf_Blight', 'Corn_(maize)___healthy', 'Grape___Black_rot',
            'Grape___Esca_(Black_Measles)', 'Grape___Leaf_blight_(Isariopsis_Leaf_Spot)', 'Grape___healthy',
            'Orange___Haunglongbing_(Citrus_greening)', 'Peach___Bacterial_spot', 'Peach___healthy',
            'Pepper,_bell___Bacterial_spot', 'Pepper,_bell___healthy', 'Potato___Early_blight',
            'Potato___Late_blight', 'Potato___healthy', 'Raspberry___healthy', 'Soybean___healthy',
            'Squash___Powdery_mildew', 'Strawberry___Leaf_scorch', 'Strawberry___healthy',
            'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight', 'Tomato___Leaf_Mold',
            'Tomato___Septoria_leaf_spot', 'Tomato___Spider_mites Two-spotted_spider_mite',
            'Tomato___Target_Spot', 'Tomato___Tomato_Yellow_Leaf_Curl_Virus', 'Tomato___Tomato_mosaic_virus',
            'Tomato___healthy'
        ]

    def load_model(self):
        if os.path.exists(MODEL_PATH):
            try:
                self.model = tf.keras.models.load_model(MODEL_PATH)
                print(f"✓ Model loaded from {MODEL_PATH}")
                print(f"  Model expects {len(self.class_names)} classes")
            except Exception as e:
                print(f"✗ Failed to load model: {e}")
                self.model = None
        else:
            print(f"⚠ Model file not found at {MODEL_PATH}. Using mock predictions.")
            print(f"  Run 'python train_model.py' to train the model.")
            self.model = None

    def preprocess_image(self, image_bytes, augmentation=None):
        """
        Loads and prepares image. 
        Supports Test-Time Augmentation (TTA) modes.
        """
        img = Image.open(io.BytesIO(image_bytes))
        img = img.resize((224, 224))
        
        if augmentation == 'flip_lr':
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        elif augmentation == 'flip_ud':
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
        elif augmentation == 'rotate_90':
            img = img.rotate(90)
        elif augmentation == 'rotate_270':
            img = img.rotate(270)
        
        img_array = np.array(img)
        # Switch to official MobileNetV2 preprocessing ([-1, 1] scaling)
        img_array = preprocess_input(img_array.astype(np.float32))
        img_array = np.expand_dims(img_array, axis=0)
        return img_array

    def predict(self, image_bytes):
        if not self.model:
            # Mock prediction for testing without model
            import random
            predicted_class = random.choice(self.class_names) if self.class_names else "Unknown"
            return {
                "disease_name": predicted_class,
                "confidence": random.uniform(0.85, 0.99),
                "description": self.get_disease_info(predicted_class, "description"),
                "treatment": self.get_disease_info(predicted_class, "treatment"),
                "prevention": self.get_disease_info(predicted_class, "prevention"),
                "severity": self.get_disease_info(predicted_class, "severity"),
                "low_confidence": False
            }

        # Stage 2: Test-Time Augmentation (TTA)
        # We predict on 5 variations of the image and average the results
        tta_modes = [None, 'flip_lr', 'flip_ud', 'rotate_90', 'rotate_270']
        all_preds = []
        
        for mode in tta_modes:
            processed = self.preprocess_image(image_bytes, augmentation=mode)
            preds = self.model.predict(processed, verbose=0)[0]
            all_preds.append(preds)
        
        # Calculate mean probability across all augmentations
        avg_preds = np.mean(all_preds, axis=0)
        
        top_idx = np.argmax(avg_preds)
        predicted_class = self.class_names[top_idx]
        confidence = float(avg_preds[top_idx])
        
        print(f"DEBUG: TTA Analysis Complete. Consensus Confidence Score: {round(confidence, 4)} ({predicted_class})")

        return {
            "disease_name": predicted_class,
            "confidence": confidence,
            "description": self.get_disease_info(predicted_class, "description"),
            "treatment": self.get_disease_info(predicted_class, "treatment"),
            "prevention": self.get_disease_info(predicted_class, "prevention"),
            "severity": self.get_disease_info(predicted_class, "severity"),
            "low_confidence": False
        }

    def get_disease_info(self, disease_name, info_type):
        # Placeholder for disease database
        # In a real app, this would query a DB or a large JSON mapping
        descriptions = {
            "Apple___Black_rot": "Black rot is a fungus that infects apple trees. It causes leaf spots, fruit rot, and cankers on limbs.",
            "Tomato___Early_blight": "Early blight is a common tomato disease caused by the fungus Alternaria solani. It targets leaves, stems, and fruit.",
            "default": f"Detailed information about {disease_name.replace('___', ' ')}."
        }
        
        treatments = {
            "Apple___Black_rot": "Remove infected plant parts. Apply fungicides like Captan or Sulfur.",
            "Tomato___Early_blight": "Prune bottom leaves to improve airflow. Apply copper-based fungicides.",
            "default": "Consult a local agricultural extension for specific chemical or organic treatments."
        }

        preventions = {
             "Apple___Black_rot": ["Sanitation is key", "Remove dead wood", "Remove mummified fruit"],
             "Tomato___Early_blight": ["Rotate crops", "Mulch soil", "Prevent spores from splashing onto leaves"],
             "default": ["Practice crop rotation", "Keep the field clean of debris"]
        }

        severities = {
            "Apple___Black_rot": "medium",
            "Apple___Cedar_apple_rust": "low",
            "Potato___Late_blight": "high",
            "Tomato___Late_blight": "high",
            "default": "low"
        }

        if info_type == "description":
            return descriptions.get(disease_name, descriptions["default"])
        elif info_type == "treatment":
            return treatments.get(disease_name, treatments["default"])
        elif info_type == "prevention":
            # Ensure it returns a list
            val = preventions.get(disease_name, preventions["default"])
            return val if isinstance(val, list) else [val]
        elif info_type == "severity":
             return severities.get(disease_name, severities["default"])
        return ""

detector = DiseaseDetector()
