import numpy as np
import tensorflow as tf
from PIL import Image
import os
import json

MODEL_PATH = "models/plant_disease_model.h5"
CLASS_MAPPING_PATH = "models/class_mapping.json"

def diagnose():
    if not os.path.exists(MODEL_PATH):
        print("Model not found!")
        return

    print("Loading model...")
    model = tf.keras.models.load_model(MODEL_PATH)
    
    # Standard 38 classes
    with open(CLASS_MAPPING_PATH, 'r') as f:
        mapping = json.load(f)
    classes = [mapping[str(i)] for i in range(len(mapping))]

    # Create synthetic test cases: 
    # 1. All zeros (black)
    # 2. All ones (white)
    # 3. Random noise
    # 4. A single green channel (simulating a leaf)
    
    test_cases = {
        "Black (0.0)": np.zeros((1, 224, 224, 3)),
        "White (1.0)": np.ones((1, 224, 224, 3)),
        "Noise": np.random.rand(1, 224, 224, 3),
        "Green leaf approx": np.zeros((1, 224, 224, 3))
    }
    test_cases["Green leaf approx"][:, :, :, 1] = 0.5 # Green channel 0.5
    
    print("\n--- Diagnostic Results ---")
    for name, data in test_cases.items():
        # Test [0, 1] scaling
        preds_01 = model.predict(data, verbose=0)[0]
        top_01 = np.argmax(preds_01)
        conf_01 = preds_01[top_01]
        
        # Test [-1, 1] scaling
        data_neg = (data * 2.0) - 1.0
        preds_11 = model.predict(data_neg, verbose=0)[0]
        top_11 = np.argmax(preds_11)
        conf_11 = preds_11[top_11]
        
        print(f"\nInput: {name}")
        print(f"  [0, 1] Scaled  -> {classes[top_01]} ({conf_01:.2f})")
        print(f"  [-1, 1] Scaled -> {classes[top_11]} ({conf_11:.2f})")

if __name__ == "__main__":
    diagnose()
