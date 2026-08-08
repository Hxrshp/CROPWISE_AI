import tensorflow as tf
import numpy as np
import os
import json

# Setup paths relative to the current script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "crop_disease_model.keras")
LEAF_MODEL_PATH = os.path.join(BASE_DIR, "leaf_classifier.keras")

def run_diagnostic():
    print("--- New Model Diagnostic ---")
    
    # 1. Check Model Files
    for path in [MODEL_PATH, LEAF_MODEL_PATH]:
        if os.path.exists(path):
            print(f"[FOUND] {os.path.basename(path)}")
        else:
            print(f"[MISSING] {os.path.basename(path)}")
            return

    # 2. Load Models
    print("\nLoading models...")
    try:
        model = tf.keras.models.load_model(MODEL_PATH)
        print(f"[LOADED] Disease Model. Input shape: {model.input_shape}")
        
        leaf_model = tf.keras.models.load_model(LEAF_MODEL_PATH)
        print(f"[LOADED] Leaf Classifier. Input shape: {leaf_model.input_shape}")
    except Exception as e:
        print(f"[FAILED] to load models: {e}")
        return

    # 3. Test with Synthetic Data
    print("\nRunning synthetic tests...")
    
    # Create a random image (224, 224, 3) normalized to [0, 1] as per model.py
    test_img = np.random.rand(1, 224, 224, 3).astype(np.float32)
    
    # Test Leaf Classifier
    leaf_pred = leaf_model.predict(test_img, verbose=0)[0][0]
    print(f"Leaf Classifier Test Result: {leaf_pred:.4f} (Probability of being a leaf)")
    
    # Test Disease Model
    disease_preds = model.predict(test_img, verbose=0)[0]
    top_idx = np.argmax(disease_preds)
    confidence = disease_preds[top_idx]
    print(f"Disease Model Test Result: Class {top_idx} with {confidence*100:.2f}% confidence")

    print("\nDiagnostic Complete!")

if __name__ == "__main__":
    run_diagnostic()
