import requests
import os
import sys

# High-quality pre-trained model on Hugging Face
MODEL_URL = "https://huggingface.co/vedanshi21/plant-disease-detection/resolve/main/plantdisease.h5"
MODEL_PATH = "models/plant_disease_model.h5"

def download_model():
    print(f"Starting download from: {MODEL_URL}")
    
    if not os.path.exists("models"):
        os.makedirs("models")
        
    try:
        # Using a timeout and stream to be robust
        response = requests.get(MODEL_URL, stream=True, timeout=30)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(MODEL_PATH, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = int(100 * downloaded / total_size)
                        if percent % 10 == 0:
                            sys.stdout.write(f"\rProgress: {percent}%")
                            sys.stdout.flush()
        
        print(f"\nSuccess! Model saved to {MODEL_PATH}")
        print(f"Final Size: {os.path.getsize(MODEL_PATH) / (1024*1024):.2f} MB")
        
    except Exception as e:
        print(f"\nError downloading model: {str(e)}")
        print("Falling back to local placeholder instructions if needed.")

if __name__ == "__main__":
    download_model()
