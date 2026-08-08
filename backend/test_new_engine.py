from ai_engine import detector
import os

print("--- Multi-Crop Engine Load Test ---")
for crop in ["general", "corn", "cotton", "paddy"]:
    model = detector._get_model(crop)
    status = "OK" if model else "FAILED"
    print(f"{crop.capitalize()} Model: {status}")

leaf_model = detector._get_leaf_model()
print(f"Leaf Classifier: {'OK' if leaf_model else 'FAILED'}")
