from sqlalchemy import Column, Integer, String, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base
from geoalchemy2 import Geometry

class Stop(Base):
    __tablename__ = 'stops'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True, unique=True)
    # Storing Lat/Lng for easy frontend use, as well as PostGIS Point for spatial queries
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    location = Column(Geometry(geometry_type='POINT', srid=4326), nullable=True)
    
    # Relationships
    route_connections = relationship("RouteStop", back_populates="stop")


class Route(Base):
    __tablename__ = 'routes'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    type = Column(String(50), nullable=True)  # e.g., Sitting, Local
    base_fare = Column(Float, default=10.0)
    per_km_rate = Column(Float, default=2.50)

    # Relationships
    stops = relationship("RouteStop", back_populates="route", order_by="RouteStop.sequence_order")


class RouteStop(Base):
    __tablename__ = 'route_stops'

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey('routes.id'), nullable=False)
    stop_id = Column(Integer, ForeignKey('stops.id'), nullable=False)
    sequence_order = Column(Integer, nullable=False)
    distance_from_last = Column(Float, nullable=True) # distance in km from previous stop

    # Ensure a stop isn't duplicated redundantly at the exact same sequence for a route
    __table_args__ = (UniqueConstraint('route_id', 'sequence_order'),)

    route = relationship("Route", back_populates="stops")
    stop = relationship("Stop", back_populates="route_connections")
