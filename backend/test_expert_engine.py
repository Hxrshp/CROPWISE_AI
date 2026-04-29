from ai_engine import detector
import os

# Check if model is loaded
if detector.model:
    print("✓ Model loaded successfully.")
else:
    print("✗ Model load failed.")

# Check class names
if len(detector.class_names) == 38:
    print(f"✓ Correct number of classes (38): {detector.class_names[:5]}...")
else:
    print(f"✗ Unexpected number of classes: {len(detector.class_names)}")

# Test a prediction (empty or black image)
import numpy as np
from PIL import Image
import io

# Create a 224x224 green leaf-like image for testing
dummy_img = Image.new('RGB', (224, 224), color=(34, 139, 34))
img_byte_arr = io.BytesIO()
dummy_img.save(img_byte_arr, format='JPEG')
image_bytes = img_byte_arr.getvalue()

try:
    result = detector.predict(image_bytes)
    print("✓ Prediction test successful.")
    print(f"  Result: {result['disease_name']} ({round(result['confidence']*100)}%)")
    print(f"  Cause: {result['cause']}")
except Exception as e:
    print(f"✗ Prediction test failed: {e}")
