from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
import json
import os
from pathlib import Path

app = FastAPI(title="Digital Life Dashboard")

SHARED_DIR = Path(__file__).parent.parent / "shared"

def load_json(filename: str):
    filepath = SHARED_DIR / filename
    if filepath.exists():
        with open(filepath) as f:
            return json.load(f)
    return {}

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    template_path = Path(__file__).parent / "templates" / "index.html"
    with open(template_path) as f:
        return f.read()

@app.get("/api/status")
async def get_status():
    assets = load_json("assets.json")
    health = load_json("health_state.json")
    ancestry = load_json("ancestry.json")

    return {
        "generation": health.get("generation", 1),
        "balance": assets.get("balance", 0),
        "health_score": health.get("health_score", 1.0),
        "status": health.get("status", "healthy"),
        "total_generations": len(ancestry) if isinstance(ancestry, list) else 0
    }

@app.get("/api/assets")
async def get_assets():
    return load_json("assets.json")

@app.get("/api/health")
async def get_health():
    return load_json("health_state.json")

@app.get("/api/ancestry")
async def get_ancestry():
    return load_json("ancestry.json")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
