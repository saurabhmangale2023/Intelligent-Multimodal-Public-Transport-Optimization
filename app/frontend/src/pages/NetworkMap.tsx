import { useEffect, useState, useRef } from 'react';
import { api } from '../services/api';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

interface RouteFeature {
  type: string;
  geometry: { type: string; coordinates: number[][] };
  properties: {
    Route_ID: number; Route_Code: string; Route_Type: string;
    Route_Length_km: number; color: string; overload_pct: number;
    is_critical: boolean; stop_count: number;
    stops: { Stop_ID: number; sequence: number; lat: number; lng: number; zone: string; dwell_time: number }[];
  };
}

export default function NetworkMap() {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<L.Map | null>(null);
  const [routes, setRoutes] = useState<RouteFeature[]>([]);
  const [selected, setSelected] = useState<number | null>(null);

  useEffect(() => { api.getNetworkMap().then((d: {features: RouteFeature[]}) => setRoutes(d.features)); }, []);

  useEffect(() => {
    if (!mapRef.current || routes.length === 0) return;
    if (mapInstance.current) mapInstance.current.remove();

    const map = L.map(mapRef.current, { zoomControl: true }).setView([25.15, 55.25], 11);
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; <a href="https://carto.com/">CARTO</a>',
      maxZoom: 18,
    }).addTo(map);

    routes.forEach(route => {
      const p = route.properties;
      const isSelected = selected === null || selected === p.Route_ID;
      const coords: L.LatLngExpression[] = route.geometry.coordinates.map(c => [c[1], c[0]]);

      // Overload-aware coloring
      let color = p.color;
      if (p.overload_pct > 20) color = '#ef4444';
      else if (p.overload_pct > 10) color = '#f59e0b';
      else if (p.overload_pct > 0) color = '#f97316';

      const line = L.polyline(coords, {
        color, weight: isSelected ? 4 : 2,
        opacity: isSelected ? 0.9 : 0.3,
      }).addTo(map);

      line.bindPopup(`
        <div style="font-family:Inter,sans-serif;min-width:180px">
          <strong style="font-size:14px">Route ${p.Route_ID} (${p.Route_Code})</strong><br/>
          <span style="color:#94a3b8">Type:</span> ${p.Route_Type}<br/>
          <span style="color:#94a3b8">Length:</span> ${p.Route_Length_km} km<br/>
          <span style="color:#94a3b8">Stops:</span> ${p.stop_count}<br/>
          <span style="color:#94a3b8">Overload:</span> <strong style="color:${p.overload_pct > 0 ? '#ef4444' : '#22c55e'}">${p.overload_pct}%</strong>
          ${p.is_critical ? '<br/><span style="color:#ef4444;font-weight:700">CRITICAL CORRIDOR</span>' : ''}
        </div>
      `);

      // Stop markers
      if (isSelected && selected !== null) {
        p.stops.forEach(s => {
          L.circleMarker([s.lat, s.lng], {
            radius: 5, fillColor: color, color: '#fff',
            weight: 1, opacity: 0.8, fillOpacity: 0.8,
          }).addTo(map).bindPopup(`
            <div style="font-family:Inter,sans-serif">
              <strong>Stop ${s.Stop_ID}</strong> (Seq: ${s.sequence})<br/>
              Zone: ${s.zone}<br/>
              Dwell: ${s.dwell_time} min
            </div>
          `);
        });
      }
    });

    mapInstance.current = map;
    return () => { map.remove(); mapInstance.current = null; };
  }, [routes, selected]);

  const uniqueRoutes = routes.map(r => r.properties);

  return (
    <div>
      <div className="page-header">
        <h2>Network Map</h2>
        <p>Interactive route visualization with overload indicators and stop details</p>
      </div>

      <div style={{display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap'}}>
        <button className={`scenario-tab ${selected === null ? 'active' : ''}`}
          onClick={() => setSelected(null)}>All Routes</button>
        {uniqueRoutes.map(r => (
          <button key={r.Route_ID}
            className={`scenario-tab ${selected === r.Route_ID ? 'active' : ''}`}
            style={selected === r.Route_ID ? {} : {borderColor: r.color, color: r.color}}
            onClick={() => setSelected(selected === r.Route_ID ? null : r.Route_ID)}>
            {r.Route_ID}
          </button>
        ))}
      </div>

      <div className="map-container" ref={mapRef} style={{height: 560}} />

      {selected && (
        <div className="card" style={{marginTop: 20}}>
          <div className="card-title">Route {selected} Details</div>
          {(() => {
            const r = uniqueRoutes.find(r => r.Route_ID === selected);
            if (!r) return null;
            return (
              <table className="data-table">
                <thead><tr><th>Seq</th><th>Stop ID</th><th>Zone</th><th>Dwell (min)</th></tr></thead>
                <tbody>
                  {r.stops.map(s => (
                    <tr key={s.Stop_ID}>
                      <td>{s.sequence}</td>
                      <td>{s.Stop_ID}</td>
                      <td>{s.zone}</td>
                      <td>{s.dwell_time}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            );
          })()}
        </div>
      )}
    </div>
  );
}
