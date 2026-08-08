import requests
response = requests.post("http://localhost:8000/predict/disease", files={'file': ('dummy.jpg', b'dummy content', 'image/jpeg')})
print(response.text)
