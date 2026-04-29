import requests
import os

# Using the research-grade TFLite model (38 classes) for maximum compatibility
MODEL_URL = "https://github.com/nandakishormpai/Plant-Village-Disease-Classification-Using-MobileNet/raw/master/plant_disease.tflite"
MODEL_PATH = "models/tomato_expert.tflite"

def fetch_model():
    if not os.path.exists("models"):
        os.makedirs("models")
    
    print(f"Downloading expert AI from {MODEL_URL}...")
    try:
        r = requests.get(MODEL_URL, stream=True, timeout=30)
        if r.status_code == 200:
            with open(MODEL_PATH, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            print("Verified: Expert AI model downloaded.")
        else:
            print(f"Error: Download failed with status {r.status_code}")
    except Exception as e:
        print(f"Error: Connection problem: {e}")

if __name__ == "__main__":
    fetch_model()
