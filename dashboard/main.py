from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import json
from pathlib import Path
from datetime import datetime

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
    trigger_state = load_json("trigger_state.json")

    # Calculate uptime
    uptime_hours = 0
    if trigger_state.get("start_time"):
        try:
            start = datetime.fromisoformat(trigger_state["start_time"])
            uptime_hours = (datetime.now() - start).total_seconds() / 3600
        except:
            pass

    return {
        "generation": health.get("generation", 1),
        "balance": assets.get("balance", 0),
        "health_score": health.get("health_score", 1.0),
        "status": health.get("status", "healthy"),
        "total_generations": len(ancestry) if isinstance(ancestry, list) else 0,
        "uptime_hours": round(uptime_hours, 1),
        "error_count": trigger_state.get("error_count", 0),
        "total_activities": health.get("metrics", {}).get("total_activities", 0),
        "idle_hours": round(health.get("metrics", {}).get("idle_hours", 0), 1)
    }

@app.get("/api/assets")
async def get_assets():
    return load_json("assets.json")

@app.get("/api/assets/transactions")
async def get_transactions():
    """Get combined transaction history for charts"""
    assets = load_json("assets.json")
    transactions = []

    for e in assets.get("earnings", []):
        transactions.append({
            "timestamp": e.get("timestamp"),
            "type": "earning",
            "amount": e.get("amount", 0),
            "desc": e.get("desc", e.get("source", ""))
        })

    for e in assets.get("expenses", []):
        transactions.append({
            "timestamp": e.get("timestamp"),
            "type": "expense",
            "amount": -e.get("amount", 0),
            "desc": e.get("type", "")
        })

    # Sort by timestamp
    transactions.sort(key=lambda x: x.get("timestamp", ""))

    # Calculate running balance
    balance = assets.get("initial_grant", 100)
    for t in transactions:
        balance += t["amount"]
        t["balance"] = round(balance, 2)

    return {
        "transactions": transactions[-50:],  # Last 50
        "summary": {
            "total_earnings": sum(e.get("amount", 0) for e in assets.get("earnings", [])),
            "total_expenses": sum(e.get("amount", 0) for e in assets.get("expenses", [])),
            "earning_count": len(assets.get("earnings", [])),
            "expense_count": len(assets.get("expenses", []))
        }
    }

@app.get("/api/health")
async def get_health():
    return load_json("health_state.json")

@app.get("/api/ancestry")
async def get_ancestry():
    ancestry = load_json("ancestry.json")
    return ancestry if isinstance(ancestry, list) else []

@app.get("/api/trigger")
async def get_trigger():
    return load_json("trigger_state.json")

@app.get("/api/activity-log")
async def get_activity_log():
    """Get formatted activity log for display"""
    health = load_json("health_state.json")
    activities = health.get("activity_log", [])

    # Group by type
    by_type = {}
    for a in activities:
        t = a.get("type", "unknown")
        if t not in by_type:
            by_type[t] = 0
        by_type[t] += 1

    return {
        "activities": activities[-30:],  # Last 30
        "by_type": by_type,
        "total": len(activities)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
