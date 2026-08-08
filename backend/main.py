from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

app = FastAPI(title="CropWise AI Backend")

# CORS Configuration
origins = [
    "http://localhost:5173", # Vite default port
    "http://localhost:3000", # React default port
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
dist_path = os.path.join(BASE_DIR, "..", "dist")

@app.get("/")
def read_root():
    index_file = os.path.join(dist_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Welcome to CropWise AI Backend"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

from ai_engine import detector

@app.post("/predict/disease")
async def predict_disease(file: UploadFile = File(...), crop_type: str = "general"):
    image_bytes = await file.read()
    result = detector.predict(image_bytes, crop_type=crop_type)
    return result

from yield_engine import yield_engine, YieldInput

@app.post("/predict/yield")
def predict_yield(data: YieldInput):
    result = yield_engine.predict(data)
    return result

@app.get("/api/climate/normals")
def get_climate_normals(location: str, season: str = "Kharif"):
    return yield_engine.get_normals(location, season)

# Serve built frontend static assets if they exist
if os.path.exists(dist_path):
    assets_path = os.path.join(dist_path, "assets")
    if os.path.exists(assets_path):
        app.mount("/assets", StaticFiles(directory=assets_path), name="assets")
        
    # Catch-all route to redirect all UI requests to React SPA
    @app.get("/{catchall:path}")
    async def serve_spa(catchall: str):
        if catchall.startswith("api/") or catchall.startswith("predict/") or catchall == "health":
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="API endpoint not found")
            
        index_file = os.path.join(dist_path, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "Welcome to CropWise AI Backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
