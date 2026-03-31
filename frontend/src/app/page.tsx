"use client"
import React, { useState } from 'react';
import styles from './page.module.css';
import MapComponent from '../components/MapComponent';

export default function Home() {
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const GOOGLE_MAPS_API_KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || '';

  const handleSwap = () => {
    const temp = origin;
    setOrigin(destination);
    setDestination(temp);
  };

  const handleFindRoute = async () => {
    if (!origin || !destination) {
      setError('Please enter both origin and destination.');
      return;
    }

    setLoading(true);
    setError('');
    setResults(null);

    try {
      const response = await fetch(`http://localhost:8000/api/v1/search?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to fetch routes.');
      }
      const data = await response.json();
      setResults(data);
    } catch (err: any) {
      setError(err.message || 'Connecting to server failed. Ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="layout-container">
      <header className="app-header">
        <div className="brand-title">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"></path>
            <line x1="4" y1="22" x2="4" y2="15"></line>
          </svg>
          DhakaBus Route
        </div>
      </header>

      <main className={styles.main}>
        {/* Left Panel: Search & Results */}
        <div className={styles.searchPanelWrapper}>
          <div className={`glass-panel ${styles.panelContent} ${styles.animateSlideUp} ${styles.delay1}`}>
            <h2 className={styles.title}>
              Plan Your Journey
            </h2>
            
            <div className="input-group">
              <label className="input-label">Origin</label>
              <input 
                type="text" 
                className="styled-input" 
                placeholder="e.g. Mirpur 10" 
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
              />
            </div>

            <button className={styles.swapBtn} onClick={handleSwap} aria-label="Swap origin and destination">
               <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <line x1="12" y1="5" x2="12" y2="19"></line>
                <polyline points="19 12 12 19 5 12"></polyline>
              </svg>
            </button>

            <div className="input-group">
              <label className="input-label">Destination</label>
              <input 
                type="text" 
                className="styled-input" 
                placeholder="e.g. Banani" 
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
              />
            </div>

            {error && <p style={{ color: '#ff4d4d', fontSize: '0.875rem', marginTop: '8px' }}>{error}</p>}

            <div className={styles.submitWrapper}>
              <button 
                className="btn-primary" 
                onClick={handleFindRoute}
                disabled={loading}
              >
                {loading ? 'Searching...' : 'Find Best Route'}
              </button>
            </div>
          </div>

          {/* Results Panel */}
          <div className={`glass-panel ${styles.resultsPanel} ${styles.animateSlideUp} ${styles.delay2}`}>
            <h3 style={{ marginBottom: '16px', color: 'var(--text-secondary)', fontSize: '1rem', fontWeight: 500 }}>
              Route Suggestions
            </h3>
            
            {!results && !loading && (
              <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-secondary)', border: '1px dashed var(--panel-border)', borderRadius: '8px' }}>
                Enter your origin and destination to see available buses, estimated fare, and stops.
              </div>
            )}

            {loading && (
              <div style={{ textAlign: 'center', padding: '20px' }}>Searching for the best path...</div>
            )}

            {results && (
              <div className={styles.resultsList}>
                {results.direct_routes.length === 0 && results.transfer_routes.length === 0 && (
                  <p>No routes found between these locations.</p>
                )}

                {/* Direct Routes */}
                {results.direct_routes.map((route: any, idx: number) => (
                  <div key={`direct-${idx}`} className={styles.resultCard}>
                    <div className={styles.routeHeader}>
                      <span className={styles.busBadge} style={{ background: '#22c55e' }}>Direct</span>
                      <strong className={styles.busName}>{route.route_name}</strong>
                      <span className={styles.fareTag}>৳{route.estimated_fare}</span>
                    </div>
                    <div className={styles.routeDetails}>
                      <span>Estimated {route.total_distance} km</span>
                      <span className={styles.dot}>•</span>
                      <span>{route.type}</span>
                    </div>
                  </div>
                ))}

                {/* Transfer Routes */}
                {results.transfer_routes.map((route: any, idx: number) => (
                  <div key={`transfer-${idx}`} className={styles.resultCard}>
                    <div className={styles.routeHeader}>
                      <span className={styles.busBadge} style={{ background: 'var(--accent-color)', color: 'white' }}>1 Transfer</span>
                      <strong>{route.bus1_name} → {route.bus2_name}</strong>
                    </div>
                    <p>Change at <strong>{route.transfer_stop}</strong></p>
                    <p style={{ fontSize: '0.75rem', opacity: 0.8 }}>Total: {route.total_stops} stops</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Panel: Map Integration */}
        <div className={`${styles.mapContainer} glass-panel ${styles.animateSlideUp} ${styles.delay3}`}>
          {!results ? (
            <div className={styles.placeholderMap}>
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round" style={{ color: 'var(--accent-color)', opacity: 0.5 }}>
                <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"></polygon>
                <line x1="9" y1="3" x2="9" y2="21"></line>
                <line x1="15" y1="3" x2="15" y2="21"></line>
              </svg>
              <p>Interactive Map View</p>
              <span style={{ fontSize: '0.875rem' }}>Map will load after route search</span>
            </div>
          ) : (
             <MapComponent 
              apiKey={GOOGLE_MAPS_API_KEY} 
              results={results} 
            />
          )}
        </div>
      </main>
    </div>
  );
}
