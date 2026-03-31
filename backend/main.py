from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import os
from dotenv import load_dotenv

from database import get_db, engine
from models import Base, Route, Stop, RouteStop

load_dotenv()

# We ensure the tables are created when the app starts.
# Note: For production, use Alembic migrations instead.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Dhaka Bus Route API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Update for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Dhaka Bus Route API"}

@app.get("/api/v1/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/v1/stops", summary="List all known bus stops")
def get_stops(db: Session = Depends(get_db)):
    stops = db.query(Stop).all()
    # Simple JSON representation for stops
    return [{"id": s.id, "name": s.name, "lat": s.lat, "lng": s.lng} for s in stops]

@app.get("/api/v1/routes", summary="List all bus routes with their sequential stops")
def get_routes(db: Session = Depends(get_db)):
    routes = db.query(Route).all()
    results = []
    
    for route in routes:
        # Get stops explicitly ordered by their sequence_order index
        stops_in_order = db.query(RouteStop).filter(RouteStop.route_id == route.id).order_by(RouteStop.sequence_order).all()
        
        route_info = {
            "id": route.id,
            "name": route.name,
            "type": route.type,
            "base_fare": route.base_fare,
            "per_km_rate": route.per_km_rate,
            "stops": [
                {
                    "stop_id": rs.stop.id,
                    "name": rs.stop.name,
                    "lat": rs.stop.lat,
                    "lng": rs.stop.lng,
                    "sequence": rs.sequence_order
                } for rs in stops_in_order
            ]
        }
        results.append(route_info)
        
    return results

@app.get("/api/v1/search", summary="Search for best routes between Origin and Destination")
def search_route(
    origin: str = Query(..., description="Origin Stop Name"), 
    destination: str = Query(..., description="Destination Stop Name"),
    db: Session = Depends(get_db)
):
    """
    Enhanced search: Finds direct buses AND buses with 1 transfer.
    """
    origin_stop = db.query(Stop).filter(Stop.name.ilike(f"%{origin}%")).first()
    dest_stop = db.query(Stop).filter(Stop.name.ilike(f"%{destination}%")).first()

    if not origin_stop or not dest_stop:
        raise HTTPException(status_code=404, detail="Origin or Destination stop not found in system.")

    # 1. FIND DIRECT ROUTES
    origin_connections = db.query(RouteStop).filter(RouteStop.stop_id == origin_stop.id).all()
    dest_connections = db.query(RouteStop).filter(RouteStop.stop_id == dest_stop.id).all()
    
    origin_route_dict = {rs.route_id: rs.sequence_order for rs in origin_connections}
    dest_route_dict = {rs.route_id: rs.sequence_order for rs in dest_connections}

    direct_matches = []
    for r_id, orig_seq in origin_route_dict.items():
        if r_id in dest_route_dict:
            dest_seq = dest_route_dict[r_id]
            if orig_seq < dest_seq:
                route = db.query(Route).filter(Route.id == r_id).first()
                
                # Fetch all stops in between to calculate total distance
                intermediate_stops = db.query(RouteStop).filter(
                    RouteStop.route_id == r_id,
                    RouteStop.sequence_order > orig_seq,
                    RouteStop.sequence_order <= dest_seq
                ).all()
                
                total_distance = sum([(rs.distance_from_last or 0) for rs in intermediate_stops])
                # Traditional Dhaka Bus Fare: Base + (Distance * per_km)
                # But usually there's a minimum fare or discrete stages. 
                # We'll use a simple formula for now.
                calculated_fare = route.base_fare + (total_distance * route.per_km_rate)

                direct_matches.append({
                    "route_id": route.id,
                    "route_name": route.name,
                    "type": route.type,
                    "total_distance": round(total_distance, 2),
                    "estimated_fare": round(max(route.base_fare, calculated_fare), 2),
                    "transfer": False
                })

    # 2. FIND 1-TRANSFER ROUTES (If needed or as suggestions)
    transfer_matches = []
    # Optimization: Only calculate transfers if few direct routes found
    if len(direct_matches) < 5:
        # Find all stops on routes leaving from Origin after the origin stop
        # rs1: route from origin, stop_id: origin, seq: seq1
        # rs2: SAME route from origin, stop_id: intermediate, seq: seq2 > seq1
        # rs3: DIFFERENT route to destination, stop_id: intermediate, seq: seq3
        # rs4: SAME route to destination, stop_id: destination, seq: seq4 > seq3
        
        for r1_id, seq1 in origin_route_dict.items():
            # All intermediate stops on this route after origin
            intermediate_options = db.query(RouteStop).filter(
                RouteStop.route_id == r1_id, 
                RouteStop.sequence_order > seq1
            ).all()
            
            for inter in intermediate_options:
                # Check if this intermediate stop is on any route that goes to destination
                # Find all routes passing through this intermediate stop
                other_routes_at_inter = db.query(RouteStop).filter(
                    RouteStop.stop_id == inter.stop_id,
                    RouteStop.route_id != r1_id
                ).all()
                
                for r2_conn in other_routes_at_inter:
                    r2_id = r2_conn.route_id
                    seq3 = r2_conn.sequence_order
                    
                    # Does this second route go to our final destination?
                    if r2_id in dest_route_dict:
                        seq4 = dest_route_dict[r2_id]
                        if seq3 < seq4:
                            # Valid Transfer found!
                            route1 = db.query(Route).filter(Route.id == r1_id).first()
                            route2 = db.query(Route).filter(Route.id == r2_id).first()
                            inter_stop = db.query(Stop).filter(Stop.id == inter.stop_id).first()
                            
                            transfer_matches.append({
                                "bus1_name": route1.name,
                                "bus2_name": route2.name,
                                "transfer_stop": inter_stop.name,
                                "total_stops": (inter.sequence_order - seq1) + (seq4 - seq3),
                                "transfer": True
                            })
                            
                            # Limit number of transfer results to prevent bloat
                            if len(transfer_matches) >= 10:
                                break
                if len(transfer_matches) >= 10:
                    break

    # Sort and refine results
    direct_matches.sort(key=lambda x: x["stops_travelled"])
    transfer_matches.sort(key=lambda x: x["total_stops"])

    return {
        "origin": {
            "name": origin_stop.name,
            "lat": origin_stop.lat,
            "lng": origin_stop.lng
        },
        "destination": {
            "name": dest_stop.name,
            "lat": dest_stop.lat,
            "lng": dest_stop.lng
        },
        "direct_routes": direct_matches,
        "transfer_routes": transfer_matches[:5] # Top 5 transfers
    }
