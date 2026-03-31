"use client"
import React, { useEffect, useState } from 'react';
import { APIProvider, Map, Marker, useMap, useMapsLibrary } from '@vis.gl/react-google-maps';

interface MapComponentProps {
  apiKey: string;
  results: any;
}

const MapContent = ({ results }: { results: any }) => {
  const map = useMap();
  const mapsLib = useMapsLibrary('maps');

  useEffect(() => {
    if (!map || !mapsLib || !results || !results.origin) return;

    // Center map on origin
    map.setCenter({ lat: results.origin.lat, lng: results.origin.lng });
    map.setZoom(13);

  }, [map, mapsLib, results]);

  if (!results || !results.origin) return null;

  return (
    <>
      <Marker 
        position={{ lat: results.origin.lat, lng: results.origin.lng }} 
        label="A"
        title={results.origin.name}
      />
      <Marker 
        position={{ lat: results.destination.lat, lng: results.destination.lng }} 
        label="B"
        title={results.destination.name}
      />
    </>
  );
};

export default function MapComponent({ apiKey, results }: MapComponentProps) {
  if (!apiKey || apiKey === 'your_google_maps_api_key_here') {
    return (
      <div style={{ padding: '20px', textAlign: 'center', color: 'var(--text-secondary)' }}>
        <p>Google Maps API Key Missing.</p>
        <p style={{ fontSize: '0.8rem' }}>Please add <code>NEXT_PUBLIC_GOOGLE_MAPS_API_KEY</code> to your .env.local file.</p>
      </div>
    );
  }

  return (
    <div style={{ width: '100%', height: '100%', borderRadius: '12px', overflow: 'hidden' }}>
      <APIProvider apiKey={apiKey}>
        <Map
          defaultCenter={{ lat: 23.8103, lng: 90.4125 }}
          defaultZoom={12}
          mapId="dhaka_bus_map"
          gestureHandling={'greedy'}
          disableDefaultUI={true}
        >
          <MapContent results={results} />
        </Map>
      </APIProvider>
    </div>
  );
}
