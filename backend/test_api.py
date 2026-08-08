import requests
import os

url = "http://localhost:8000/predict/disease"
image_path = "test_image.jpg" # Replace with a real image path

if os.path.exists(image_path):
    with open(image_path, 'rb') as f:
        files = {'file': (image_path, f, 'image/jpeg')}
        response = requests.post(url, files=files)
        print(f"Status: {response.status_code}")
        print(response.json())
else:
    print(f"Please place a '{image_path}' in this directory to test.")
