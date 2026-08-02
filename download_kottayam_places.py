import csv
import json
import requests
import time
from typing import List, Dict
import os

def download_places_from_osm(district: str = "Kottayam", state: str = "Kerala") -> List[Dict]:
    """Download all places in Kottayam district using OpenStreetMap Overpass API"""
    places = []
    
    query = f"""
    [out:json][timeout:180];
    area["name"="{district}"]["admin_level"="6"]->.district;
    (
        node["place"](area.district);
        node["amenity"](area.district);
        node["tourism"](area.district);
        node["historic"](area.district);
        node["name"](area.district);
    );
    out body;
    """
    
    url = "https://overpass-api.de/api/interpreter"
    
    try:
        response = requests.post(url, data={"data": query}, timeout=180)
        if response.status_code == 200:
            data = response.json()
            for element in data.get("elements", []):
                if "lat" in element and "lon" in element:
                    name = element.get("tags", {}).get("name", "")
                    place_type = element.get("tags", {}).get("place", element.get("tags", {}).get("amenity", "unknown"))
                    if name:
                        places.append({
                            "name": name,
                            "lat": element["lat"],
                            "lng": element["lon"],
                            "type": place_type,
                            "osm_id": element["id"],
                            "district": district
                        })
        print(f"Downloaded {len(places)} places from OSM")
        return places
    except Exception as e:
        print(f"Error downloading places: {e}")
        return []

def save_places_to_csv(places: List[Dict], filename: str = "data/kerala_places.csv"):
    """Save places to CSV file"""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        if places:
            fieldnames = places[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(places)
    print(f"Saved {len(places)} places to {filename}")

def add_sample_places():
    """Add known important places"""
    sample_places = [
        {"name": "Pala", "lat": 9.7055, "lng": 76.6840, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Erattupetta", "lat": 9.6872, "lng": 76.7709, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Poonjar", "lat": 9.6679, "lng": 76.7892, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Koottickal", "lat": 9.5365, "lng": 76.8756, "type": "village", "osm_id": 0, "district": "Kottayam"},
        {"name": "Mundakkayam", "lat": 9.5421, "lng": 76.8767, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Ranni", "lat": 9.3907, "lng": 76.7953, "type": "town", "osm_id": 0, "district": "Pathanamthitta"},
        {"name": "Manimala", "lat": 9.4942, "lng": 76.7501, "type": "village", "osm_id": 0, "district": "Kottayam"},
        {"name": "Kanjirapally", "lat": 9.5480, "lng": 76.7733, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Kumarakom", "lat": 9.5960, "lng": 76.4305, "type": "village", "osm_id": 0, "district": "Kottayam"},
        {"name": "Vaikom", "lat": 9.7489, "lng": 76.3945, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Kottayam", "lat": 9.5916, "lng": 76.5222, "type": "city", "osm_id": 0, "district": "Kottayam"},
        {"name": "Changanassery", "lat": 9.4465, "lng": 76.5403, "type": "town", "osm_id": 0, "district": "Kottayam"},
        {"name": "Ettumanoor", "lat": 9.6705, "lng": 76.5578, "type": "town", "osm_id": 0, "district": "Kottayam"}
    ]
    return sample_places

if __name__ == "__main__":
    print("🌊 KAIKORTH - Download Kottayam Places")
    print("=" * 50)
    places = download_places_from_osm()
    sample_places = add_sample_places()
    existing_names = {p["name"] for p in places}
    for sample in sample_places:
        if sample["name"] not in existing_names:
            places.append(sample)
            existing_names.add(sample["name"])
    save_places_to_csv(places)
    print(f"✅ Total places: {len(places)}")
    print(f"✅ Data saved to data/kerala_places.csv")