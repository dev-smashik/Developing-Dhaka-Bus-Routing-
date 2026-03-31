import os
import json
import time
from sqlalchemy.orm import Session
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
import googlemaps

from database import engine, Base, SessionLocal
from models import Stop, Route, RouteStop

# Auto-create tables (Assuming PostGIS extension is installed on the DB)
Base.metadata.create_all(bind=engine)

def get_coordinates(stop_name: str):
    """
    Attempts to fetch Coordinates from Google Maps API.
    If Google Key is missing, uses free OpenStreetMap (Nominatim) fallback.
    """
    query = f"{stop_name}, Dhaka, Bangladesh"
    
    # Try Google Maps first
    gmaps_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if gmaps_key and gmaps_key != "your_google_maps_api_key_here":
        try:
            gmaps = googlemaps.Client(key=gmaps_key)
            result = gmaps.geocode(query)
            if result:
                location = result[0]['geometry']['location']
                return location['lat'], location['lng']
        except Exception as e:
            print(f"Google Maps Error for {stop_name}: {e}")
            
    # Fallback to OpenStreetMap (Nominatim)
    geolocator = Nominatim(user_agent="dhaka_bus_routing_app_v1")
    try:
        # Rate limit protection for OSM Server
        time.sleep(1.2)
        location = geolocator.geocode(query, timeout=10)
        if location:
            return location.latitude, location.longitude
    except GeocoderTimedOut:
        print(f"OSM Timeout for {stop_name}")
    
    return None, None

def import_scraper_data(filepath='../scraper/output.json'):
    db: Session = SessionLocal()
    
    if not os.path.exists(filepath):
        print(f"Scraper data not found at {filepath}. Please run the Scrapy spider first.")
        return

    with open(filepath, 'r', encoding='utf-8') as f:
        try:
            buses = json.load(f)
        except json.JSONDecodeError:
            print("output.json is empty or invalid.")
            return

    # Process each scraped Bus Route
    for idx, bus_data in enumerate(buses):
        route_name = bus_data.get('name')
        route_type = bus_data.get('route_type')
        stops = bus_data.get('stops', [])
        
        # Insert Route
        route = db.query(Route).filter(Route.name == route_name).first()
        if not route:
            route = Route(name=route_name, type=route_type)
            db.add(route)
            db.commit()
            db.refresh(route)
            
        # Process Stops for this Route
        for sequence, stop_name in enumerate(stops, start=1):
            # 1. Insert/Find Stop
            stop = db.query(Stop).filter(Stop.name == stop_name).first()
            if not stop:
                print(f"New stop detected: {stop_name}. Attempting to geocode...")
                lat, lng = get_coordinates(stop_name)
                
                # Format specific to PostGIS 'POINT(lon lat)'
                geom = f"SRID=4326;POINT({lng} {lat})" if (lat and lng) else None
                
                stop = Stop(name=stop_name, lat=lat, lng=lng, location=geom)
                db.add(stop)
                db.commit()
                db.refresh(stop)
            
            # 2. Map Route <-> Stop Relationship
            # Skip if mapping already exists to prevent duplicate sequencing
            existing_mapping = db.query(RouteStop).filter(
                RouteStop.route_id == route.id, 
                RouteStop.sequence_order == sequence
            ).first()
            
            if not existing_mapping:
                mapping = RouteStop(
                    route_id=route.id,
                    stop_id=stop.id,
                    sequence_order=sequence
                )
                db.add(mapping)
                
        db.commit()
        print(f"[{idx+1}/{len(buses)}] Successfully integrated route: {route_name}")

    db.close()
    print("Database population complete!")

if __name__ == "__main__":
    print("Initiating data import to PostgreSQL/PostGIS...")
    # NOTE: Ensure PostgreSQL is running, the database 'dhaka_bus' exists, 
    # and the 'postgis' extension is enabled inside it: CREATE EXTENSION postgis;
    import_scraper_data()
