import os
import tensorflow as tf
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
NEW_MODELS_DIR = os.path.join(BASE_DIR, "new_models")

SPECIALIZED_MODELS = {
    "corn": os.path.join(MODELS_DIR, "specialized", "corn_model.h5"),
    "cotton": os.path.join(MODELS_DIR, "specialized", "cotton_model.keras"),
    "paddy": os.path.join(MODELS_DIR, "specialized", "paddy_model.h5"),
    "general": os.path.join(NEW_MODELS_DIR, "crop_disease_model.keras")
}

for name, path in SPECIALIZED_MODELS.items():
    try:
        model = tf.keras.models.load_model(path)
        print(f"Model {name} expects input shape: {model.input_shape}")
    except Exception as e:
        print(f"Failed to load {name}: {e}")
