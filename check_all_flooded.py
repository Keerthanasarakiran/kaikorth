import json
import csv
from datetime import datetime
import math
import os

def load_places(filename="data/kerala_places.csv"):
    """Load places from CSV"""
    places = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                places.append({
                    "name": row["name"],
                    "lat": float(row["lat"]),
                    "lng": float(row["lng"]),
                    "type": row.get("type", "unknown")
                })
    except Exception as e:
        print(f"Error loading places: {e}")
    return places

def load_flood_zones(filename="data/satellite_data.json"):
    """Load flood zones from satellite data"""
    try:
        with open(filename, 'r') as f:
            data = json.load(f)
            return data.get("zones", [])
    except Exception as e:
        print(f"Error loading flood zones: {e}")
        return []

def check_flooded_places(places, flood_zones, threshold_km=3.0):
    """Check which places are flooded"""
    flooded = []
    near_flooded = []
    safe = []
    
    for place in places:
        lat = place["lat"]
        lng = place["lng"]
        is_flooded = False
        is_near = False
        
        for zone in flood_zones:
            dist = calculate_distance(lat, lng, zone["lat"], zone["lng"])
            if dist < 0.03:
                is_flooded = True
                break
            elif dist < 0.05:
                is_near = True
        
        if is_flooded:
            flooded.append(place)
        elif is_near:
            near_flooded.append(place)
        else:
            safe.append(place)
    
    return flooded, near_flooded, safe

def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance in km"""
    R = 6371
    dLat = (lat2 - lat1) * math.pi / 180
    dLon = (lon2 - lon1) * math.pi / 180
    a = math.sin(dLat/2) * math.sin(dLat/2) + \
        math.cos(lat1 * math.pi / 180) * math.cos(lat2 * math.pi / 180) * \
        math.sin(dLon/2) * math.sin(dLon/2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

if __name__ == "__main__":
    print("🔍 KAIKORTH - Flood Status Check")
    print("=" * 50)
    
    places = load_places()
    flood_zones = load_flood_zones()
    
    print(f"📊 Total places: {len(places)}")
    print(f"🌊 Flood zones: {len(flood_zones)}")
    
    flooded, near, safe = check_flooded_places(places, flood_zones)
    
    print("\n📈 Results:")
    print(f"   🔴 Flooded: {len(flooded)}")
    print(f"   🟠 Near Flood: {len(near)}")
    print(f"   🟢 Safe: {len(safe)}")
    
    if flooded:
        print("\n⚠️ FLOODED PLACES:")
        for p in flooded[:20]:
            print(f"   - {p['name']} ({p['lat']:.4f}, {p['lng']:.4f})")
        if len(flooded) > 20:
            print(f"   ... and {len(flooded) - 20} more")
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "total_places": len(places),
        "flooded": len(flooded),
        "near_flood": len(near),
        "safe": len(safe),
        "flooded_list": flooded,
        "near_flood_list": near
    }
    
    os.makedirs("data", exist_ok=True)
    with open("data/flood_status.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print("\n✅ Results saved to data/flood_status.json")