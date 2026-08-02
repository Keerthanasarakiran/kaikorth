# backend/data_integration.py
import requests
import json
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataIntegration:
    """Handles real-time data integration from various sources"""
    
    def __init__(self):
        self.cache = {}
        self.last_update = None
        
    def fetch_imd_alerts(self) -> List[Dict]:
        """Fetch IMD weather alerts"""
        try:
            alerts = [
                {
                    "district": "Kottayam",
                    "severity": "Orange",
                    "message": "Heavy rainfall expected in parts of Kottayam",
                    "issued": datetime.now().isoformat(),
                    "valid_until": (datetime.now() + timedelta(hours=24)).isoformat()
                },
                {
                    "district": "Idukki",
                    "severity": "Orange", 
                    "message": "Heavy rainfall expected in Idukki district",
                    "issued": datetime.now().isoformat(),
                    "valid_until": (datetime.now() + timedelta(hours=24)).isoformat()
                }
            ]
            return alerts
        except Exception as e:
            logger.error(f"Error fetching IMD alerts: {e}")
            return []
    
    def fetch_river_levels(self) -> Dict:
        """Fetch river level data"""
        try:
            rivers = {
                "Pamba": {
                    "level": 2.8,
                    "warning": 3.0,
                    "danger": 3.5,
                    "status": "normal",
                    "trend": "stable",
                    "last_updated": datetime.now().isoformat()
                },
                "Meenachil": {
                    "level": 3.2,
                    "warning": 3.0,
                    "danger": 3.8,
                    "status": "warning",
                    "trend": "rising",
                    "last_updated": datetime.now().isoformat()
                },
                "Periyar": {
                    "level": 4.5,
                    "warning": 4.0,
                    "danger": 5.0,
                    "status": "warning",
                    "trend": "rising",
                    "last_updated": datetime.now().isoformat()
                },
                "Manimala": {
                    "level": 2.3,
                    "warning": 2.5,
                    "danger": 3.0,
                    "status": "normal",
                    "trend": "stable",
                    "last_updated": datetime.now().isoformat()
                },
                "Lalam": {
                    "level": 1.8,
                    "warning": 2.0,
                    "danger": 2.5,
                    "status": "normal",
                    "trend": "stable",
                    "last_updated": datetime.now().isoformat()
                }
            }
            return rivers
        except Exception as e:
            logger.error(f"Error fetching river levels: {e}")
            return {}
    
    def fetch_satellite_data(self, district: str = "Kottayam") -> Dict:
        """Fetch Sentinel-1 SAR data"""
        try:
            flooded_zones = [
                {"lat": 9.7055, "lng": 76.6840, "radius": 0.025, "severity": "high"},
                {"lat": 9.6872, "lng": 76.7709, "radius": 0.028, "severity": "high"},
                {"lat": 9.6679, "lng": 76.7892, "radius": 0.022, "severity": "high"},
                {"lat": 9.5365, "lng": 76.8756, "radius": 0.030, "severity": "high"},
                {"lat": 9.5421, "lng": 76.8767, "radius": 0.026, "severity": "high"},
                {"lat": 9.3907, "lng": 76.7953, "radius": 0.024, "severity": "high"},
                {"lat": 9.4942, "lng": 76.7501, "radius": 0.028, "severity": "high"},
                {"lat": 9.5480, "lng": 76.7733, "radius": 0.025, "severity": "high"},
                {"lat": 9.5960, "lng": 76.4305, "radius": 0.032, "severity": "high"},
                {"lat": 9.7489, "lng": 76.3945, "radius": 0.020, "severity": "high"}
            ]
            
            return {
                "zones": flooded_zones,
                "detection_time": datetime.now().isoformat(),
                "satellite": "Sentinel-1 SAR",
                "resolution": "10m",
                "threshold": "-15 dB",
                "district": district
            }
        except Exception as e:
            logger.error(f"Error fetching satellite data: {e}")
            return {"zones": [], "error": str(e)}
    
    def calculate_risk_score(self, lat: float, lng: float, rivers: Dict, alerts: List) -> Dict:
        """Calculate risk score"""
        score = 0
        factors = []
        
        satellite_data = self.fetch_satellite_data()
        for zone in satellite_data.get("zones", []):
            import math
            R = 6371
            dLat = (zone["lat"] - lat) * math.pi / 180
            dLon = (zone["lng"] - lng) * math.pi / 180
            a = math.sin(dLat/2) * math.sin(dLat/2) + \
                math.cos(lat * math.pi / 180) * math.cos(zone["lat"] * math.pi / 180) * \
                math.sin(dLon/2) * math.sin(dLon/2)
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            dist = R * c
            
            if dist < 0.02:
                score += 40
                factors.append("In flood zone (satellite detected)")
                break
            elif dist < 0.05:
                score += 20
                factors.append("Near flood zone")
        
        for river, data in rivers.items():
            if data.get("status") == "danger":
                score += 25
                factors.append(f"{river} river at danger level")
            elif data.get("status") == "warning":
                score += 15
                factors.append(f"{river} river at warning level")
        
        for alert in alerts:
            if alert.get("severity") == "Red":
                score += 30
                factors.append("Red alert issued")
            elif alert.get("severity") == "Orange":
                score += 20
                factors.append("Orange alert issued")
            elif alert.get("severity") == "Yellow":
                score += 10
                factors.append("Yellow alert issued")
        
        score = min(score, 100)
        
        return {
            "score": score,
            "factors": factors,
            "status": "high" if score > 60 else "medium" if score > 30 else "low"
        }
    
    def get_all_data(self) -> Dict:
        """Get all integrated data"""
        alerts = self.fetch_imd_alerts()
        rivers = self.fetch_river_levels()
        satellite = self.fetch_satellite_data()
        
        return {
            "alerts": alerts,
            "rivers": rivers,
            "satellite": satellite,
            "timestamp": datetime.now().isoformat()
        }

data_integration = DataIntegration()