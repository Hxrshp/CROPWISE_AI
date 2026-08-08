import tensorflow as tf
import numpy as np
from PIL import Image
import io
import os

LEAF_MODEL_PATH = "d:/cropdet/cropdet/backend/new_models/leaf_classifier.keras"
TEST_IMAGE = "d:/cropdet/cropdet/backend/test.jpg" # I deleted this earlier, let me copy it back or use another one

def test_leaf():
    if not os.path.exists(LEAF_MODEL_PATH):
        print("Model not found")
        return
    
    model = tf.keras.models.load_model(LEAF_MODEL_PATH)
    model.summary()
    
    # Check a known healthy leaf
    img_path = "E:/System Data Important/Downloads/crop_training/crop_training/alldatasets/data/Healthy/Corn_Health (1).jpg"
    img = Image.open(img_path).convert("RGB").resize((224, 224))
    img_array = np.array(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    
    preds = model.predict(img_array, verbose=0)
    print(f"Prediction for known leaf: {preds}")


if __name__ == "__main__":
    test_leaf()
