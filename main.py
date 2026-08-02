# backend/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import requests
import json
import os
from datetime import datetime, timedelta
import math
import csv

app = FastAPI(title="KAIKORTH - Flood Monitoring API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# DATA MODELS
# ============================================================
class Place(BaseModel):
    name: str
    lat: float
    lng: float
    status: Optional[str] = "unknown"

class FloodZone(BaseModel):
    lat: float
    lng: float
    radius: float
    severity: str

class RouteRequest(BaseModel):
    start: str
    destination: str

# ============================================================
# SAMPLE DATA
# ============================================================
# Confirmed flooded places
FLOODED_PLACES = [
    {"name": "Pala", "lat": 9.7055, "lng": 76.6840},
    {"name": "Erattupetta", "lat": 9.6872, "lng": 76.7709},
    {"name": "Poonjar", "lat": 9.6679, "lng": 76.7892},
    {"name": "Koottickal", "lat": 9.5365, "lng": 76.8756},
    {"name": "Mundakkayam", "lat": 9.5421, "lng": 76.8767},
    {"name": "Ranni", "lat": 9.3907, "lng": 76.7953},
    {"name": "Manimala", "lat": 9.4942, "lng": 76.7501},
    {"name": "Kanjirapally", "lat": 9.5480, "lng": 76.7733},
    {"name": "Kumarakom", "lat": 9.5960, "lng": 76.4305},
    {"name": "Vaikom", "lat": 9.7489, "lng": 76.3945},
    {"name": "Kottayam", "lat": 9.5916, "lng": 76.5222},
    {"name": "Changanassery", "lat": 9.4465, "lng": 76.5403},
    {"name": "Ettumanoor", "lat": 9.6705, "lng": 76.5578}
]

NEAR_FLOOD_PLACES = [
    {"name": "Vakathanam", "lat": 9.5224, "lng": 76.6012},
    {"name": "Ayarkunnam", "lat": 9.6218, "lng": 76.6400},
    {"name": "Kuravilangad", "lat": 9.7570, "lng": 76.5600},
    {"name": "Pampady", "lat": 9.5823, "lng": 76.6365}
]

# River level data
RIVER_DATA = {
    "Pamba": {"level": 2.8, "warning": 3.0, "danger": 3.5, "status": "normal"},
    "Meenachil": {"level": 3.2, "warning": 3.0, "danger": 3.8, "status": "warning"},
    "Periyar": {"level": 4.5, "warning": 4.0, "danger": 5.0, "status": "warning"},
    "Manimala": {"level": 2.3, "warning": 2.5, "danger": 3.0, "status": "normal"},
    "Lalam": {"level": 1.8, "warning": 2.0, "danger": 2.5, "status": "normal"}
}

# IMD weather alerts
IMD_ALERTS = [
    {"district": "Kottayam", "severity": "Orange", "message": "Heavy rainfall expected", "issued": datetime.now().isoformat()},
    {"district": "Idukki", "severity": "Orange", "message": "Heavy rainfall expected", "issued": datetime.now().isoformat()}
]

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def get_distance(lat1, lon1, lat2, lon2):
    R = 6371
    dLat = (lat2 - lat1) * math.pi / 180
    dLon = (lon2 - lon1) * math.pi / 180
    a = math.sin(dLat/2) * math.sin(dLat/2) + \
        math.cos(lat1 * math.pi / 180) * math.cos(lat2 * math.pi / 180) * \
        math.sin(dLon/2) * math.sin(dLon/2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def get_status_for_location(lat, lng):
    for place in FLOODED_PLACES:
        if get_distance(lat, lng, place["lat"], place["lng"]) < 0.03:
            return "flooded"
    for place in NEAR_FLOOD_PLACES:
        if get_distance(lat, lng, place["lat"], place["lng"]) < 0.025:
            return "near"
    return "safe"

def calculate_risk_score(lat, lng, place_name=""):
    score = 0
    factors = []

    for place in FLOODED_PLACES:
        dist = get_distance(lat, lng, place["lat"], place["lng"])
        if dist < 0.02:
            score += 40
            factors.append("In flood zone")
            break
        elif dist < 0.05:
            score += 20
            factors.append("Near flood zone")

    for river, data in RIVER_DATA.items():
        if data["status"] == "warning":
            score += 15
            factors.append(f"{river} river at warning level")
        elif data["status"] == "danger":
            score += 25
            factors.append(f"{river} river at danger level")

    for alert in IMD_ALERTS:
        if alert["severity"] == "Red":
            score += 30
            factors.append("Red alert issued")
        elif alert["severity"] == "Orange":
            score += 20
            factors.append("Orange alert issued")
        elif alert["severity"] == "Yellow":
            score += 10
            factors.append("Yellow alert issued")

    return min(score, 100), factors

# ============================================================
# API ENDPOINTS
# ============================================================

@app.get("/")
async def root():
    return {
        "name": "KAIKORTH Flood Monitoring API",
        "version": "1.0.0",
        "district": "Kottayam, Kerala",
        "status": "active"
    }

@app.get("/api/places")
async def get_places():
    places = []
    
    all_known = FLOODED_PLACES + NEAR_FLOOD_PLACES
    for p in all_known:
        places.append({
            "name": p["name"],
            "lat": p["lat"],
            "lng": p["lng"],
            "status": get_status_for_location(p["lat"], p["lng"])
        })
    
    villages = [
        {"name": "Aymanam", "lat": 9.6345, "lng": 76.5500},
        {"name": "Kaduthuruthy", "lat": 9.7630, "lng": 76.4650},
        {"name": "Karukachal", "lat": 9.4550, "lng": 76.6120},
        {"name": "Kangazha", "lat": 9.4950, "lng": 76.6450},
        {"name": "Puthuppally", "lat": 9.5850, "lng": 76.5650},
        {"name": "Vijayapuram", "lat": 9.6070, "lng": 76.5200},
        {"name": "Thalayazham", "lat": 9.7580, "lng": 76.4250},
        {"name": "Vechoor", "lat": 9.6800, "lng": 76.3950},
        {"name": "Muttambalam", "lat": 9.5950, "lng": 76.5350},
        {"name": "Nattakom", "lat": 9.5720, "lng": 76.5100}
    ]
    
    for v in villages:
        places.append({
            "name": v["name"],
            "lat": v["lat"],
            "lng": v["lng"],
            "status": get_status_for_location(v["lat"], v["lng"])
        })
    
    return {
        "places": places,
        "total": len(places),
        "flooded": sum(1 for p in places if p["status"] == "flooded"),
        "near": sum(1 for p in places if p["status"] == "near"),
        "safe": sum(1 for p in places if p["status"] == "safe")
    }

@app.get("/api/flood-zones")
async def get_flood_zones():
    zones = []
    for place in FLOODED_PLACES:
        zones.append({
            "lat": place["lat"],
            "lng": place["lng"],
            "radius": 0.02 + (0.01 * (hash(place["name"]) % 3)),
            "severity": "high",
            "location": place["name"],
            "detected": datetime.now().isoformat()
        })
    return {"zones": zones, "count": len(zones)}

@app.get("/api/rivers")
async def get_river_data():
    return {
        "rivers": RIVER_DATA,
        "last_updated": datetime.now().isoformat()
    }

@app.get("/api/alerts")
async def get_alerts():
    return {
        "alerts": IMD_ALERTS,
        "last_updated": datetime.now().isoformat()
    }

@app.get("/api/risk-score")
async def get_risk_score(lat: float, lng: float, place: Optional[str] = ""):
    score, factors = calculate_risk_score(lat, lng, place)
    return {
        "location": place or f"{lat:.4f}, {lng:.4f}",
        "score": score,
        "factors": factors,
        "status": "high" if score > 60 else "medium" if score > 30 else "low",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/geocode")
async def geocode(q: str):
    try:
        all_known = FLOODED_PLACES + NEAR_FLOOD_PLACES
        for place in all_known:
            if q.lower() in place["name"].lower():
                return {
                    "name": place["name"],
                    "lat": place["lat"],
                    "lng": place["lng"],
                    "source": "local"
                }
        
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": f"{q}, Kottayam, Kerala, India",
            "format": "json",
            "limit": 1
        }
        headers = {"User-Agent": "KAIKORTH-Flood-Monitoring/1.0"}
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data:
                return {
                    "name": data[0].get("display_name", q),
                    "lat": float(data[0]["lat"]),
                    "lng": float(data[0]["lon"]),
                    "source": "nominatim"
                }
        
        return {"error": "Location not found"}
    except Exception as e:
        return {"error": str(e)}

@app.post("/api/route")
async def get_route(request: RouteRequest):
    start_coords = await geocode(request.start)
    dest_coords = await geocode(request.destination)
    
    if "error" in start_coords or "error" in dest_coords:
        return {"error": "Could not geocode one or both locations"}
    
    lat1, lng1 = start_coords["lat"], start_coords["lng"]
    lat2, lng2 = dest_coords["lat"], dest_coords["lng"]
    
    distance = get_distance(lat1, lng1, lat2, lng2)
    
    route_points = [
        (lat1, lng1),
        ((lat1 + lat2) / 2, (lng1 + lng2) / 2),
        (lat2, lng2)
    ]
    
    flood_warnings = []
    for lat, lng in route_points:
        status = get_status_for_location(lat, lng)
        if status in ["flooded", "near"]:
            flood_warnings.append({
                "lat": lat,
                "lng": lng,
                "status": status
            })
    
    return {
        "start": start_coords,
        "destination": dest_coords,
        "distance_km": round(distance, 2),
        "estimated_time": f"{round(distance / 30 * 60)} min",
        "flood_warnings": flood_warnings,
        "route_safe": len(flood_warnings) == 0
    }

@app.get("/api/stats")
async def get_stats():
    places = await get_places()
    zones = await get_flood_zones()
    
    risk_levels = {"low": 0, "medium": 0, "high": 0}
    for p in places["places"]:
        score, _ = calculate_risk_score(p["lat"], p["lng"])
        if score > 60:
            risk_levels["high"] += 1
        elif score > 30:
            risk_levels["medium"] += 1
        else:
            risk_levels["low"] += 1
    
    return {
        "total_places": places["total"],
        "flooded_zones": zones["count"],
        "safe_places": places["safe"],
        "at_risk": places["flooded"] + places["near"],
        "risk_levels": risk_levels,
        "last_updated": datetime.now().isoformat(),
        "rivers": RIVER_DATA,
        "alerts": IMD_ALERTS
    }

# ============================================================
# SERVE FRONTEND FILES
# ============================================================
@app.get("/dashboard")
async def get_dashboard():
    return FileResponse("../frontend/dashboard.html")

@app.get("/route")
async def get_route_planner():
    return FileResponse("../frontend/route_planner_kottayam.html")

# ============================================================
# RUN SERVER
# ============================================================
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)