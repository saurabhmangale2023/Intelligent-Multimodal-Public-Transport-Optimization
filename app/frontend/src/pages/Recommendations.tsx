import { useEffect, useState } from 'react';
import { api } from '../services/api';

interface Rec {
  Route_ID: number;
  priority: string;
  overload_pct: number;
  buses_recommended: number;
  residual_overload_pct: number;
  baseline_capacity: number;
  forecast_demand: number;
}

const priorityConfig: Record<string, {class: string; icon: string}> = {
  CRITICAL: { class: 'badge-critical', icon: '\u{1F534}' },
  HIGH: { class: 'badge-high', icon: '\u{1F7E0}' },
  MODERATE: { class: 'badge-moderate', icon: '\u{1F535}' },
  OK: { class: 'badge-ok', icon: '\u{1F7E2}' },
};

export default function Recommendations() {
  const [recs, setRecs] = useState<Rec[]>([]);

  useEffect(() => { api.getRecommendations().then(setRecs); }, []);

  if (!recs.length) return <div className="loading"><span className="spinner" /> Loading recommendations...</div>;

  const critical = recs.filter(r => r.priority === 'CRITICAL');
  const high = recs.filter(r => r.priority === 'HIGH');
  const totalBuses = recs.reduce((s, r) => s + r.buses_recommended, 0);

  return (
    <div>
      <div className="page-header">
        <h2>Recommendations</h2>
        <p>Prioritized corridor interventions with fleet deployment guidance</p>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Critical Corridors</div>
          <div className="kpi-value" style={{color:'#ef4444', WebkitTextFillColor:'#ef4444'}}>{critical.length}</div>
          <div className="kpi-sub">Immediate action required</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">High Priority</div>
          <div className="kpi-value" style={{color:'#f59e0b', WebkitTextFillColor:'#f59e0b'}}>{high.length}</div>
          <div className="kpi-sub">Deploy within quarter</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Buses Needed</div>
          <div className="kpi-value">{totalBuses}</div>
          <div className="kpi-sub">60-unit scenario</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Network Status</div>
          <div className="kpi-value" style={{fontSize:'1.3rem', WebkitTextFillColor: critical.length > 0 ? '#f59e0b' : '#22c55e',
            color: critical.length > 0 ? '#f59e0b' : '#22c55e'}}>
            {critical.length > 0 ? 'STRESSED' : 'STABLE'}
          </div>
          <div className="kpi-sub">Post-intervention projection</div>
        </div>
      </div>

      <div className="card" style={{marginBottom: 24}}>
        <div className="card-title">Corridor Priority Ranking</div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Rank</th><th>Route</th><th>Priority</th><th>Overload</th>
              <th>Capacity</th><th>Forecast</th><th>Buses</th><th>Post-Intervention</th>
            </tr>
          </thead>
          <tbody>
            {recs.map((r, i) => {
              const cfg = priorityConfig[r.priority] || priorityConfig.OK;
              return (
                <tr key={r.Route_ID}>
                  <td style={{fontWeight:700, color:'#64748b'}}>#{i + 1}</td>
                  <td style={{fontWeight:700}}>Route {r.Route_ID}</td>
                  <td><span className={`badge ${cfg.class}`}>{cfg.icon} {r.priority}</span></td>
                  <td style={{fontWeight:600, color: r.overload_pct > 0 ? '#ef4444' : '#22c55e'}}>
                    {r.overload_pct.toFixed(1)}%
                  </td>
                  <td>{Math.round(r.baseline_capacity).toLocaleString()}</td>
                  <td>{Math.round(r.forecast_demand).toLocaleString()}</td>
                  <td style={{fontWeight:700, color:'#14b8a6'}}>{r.buses_recommended}</td>
                  <td><span className="badge badge-ok">{r.residual_overload_pct.toFixed(1)}%</span></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Key Findings</div>
          <ul style={{listStyle:'none', padding:0, display:'flex', flexDirection:'column', gap:10}}>
            <li style={{padding:'12px 16px', background:'rgba(239,68,68,0.08)', borderRadius:8, borderLeft:'3px solid #ef4444'}}>
              <strong>Routes 104, 105, 112</strong> are the primary overloaded corridors, accounting for
              all demand-capacity gaps in the network. These Express routes serve high-traffic zones.
            </li>
            <li style={{padding:'12px 16px', background:'rgba(20,184,166,0.08)', borderRadius:8, borderLeft:'3px solid #14b8a6'}}>
              <strong>30-bus allocation</strong> is sufficient to stabilize all routes to 0% residual overload,
              making it the most capital-efficient intervention scenario.
            </li>
            <li style={{padding:'12px 16px', background:'rgba(139,92,246,0.08)', borderRadius:8, borderLeft:'3px solid #8b5cf6'}}>
              The <strong>XGBoost enhanced model</strong> achieves 7.34% MAPE on out-of-time data,
              validating shock-aware forecasting with regime-shift features.
            </li>
            <li style={{padding:'12px 16px', background:'rgba(59,130,246,0.08)', borderRadius:8, borderLeft:'3px solid #3b82f6'}}>
              <strong>Congestion regime shift</strong> in Q3 2025 increased average congestion ~11%,
              but targeted fleet deployment can fully absorb the demand impact.
            </li>
          </ul>
        </div>

        <div className="card">
          <div className="card-title">Recommended Actions</div>
          <div style={{display:'flex', flexDirection:'column', gap: 12}}>
            {[
              { step: 1, action: 'Deploy 4 additional buses on Routes 104, 105, and 112 each', timeline: 'Immediate', color: '#ef4444' },
              { step: 2, action: 'Monitor demand response and congestion levels for 2 weeks', timeline: 'Week 1-2', color: '#f59e0b' },
              { step: 3, action: 'Adjust headway frequencies on stabilized routes', timeline: 'Week 3-4', color: '#14b8a6' },
              { step: 4, action: 'Evaluate remaining fleet for coverage expansion', timeline: 'Month 2', color: '#8b5cf6' },
              { step: 5, action: 'Run +15% demand sensitivity scenario quarterly', timeline: 'Ongoing', color: '#3b82f6' },
            ].map(s => (
              <div key={s.step} style={{display:'flex', gap:14, alignItems:'flex-start'}}>
                <div style={{
                  width:28, height:28, borderRadius:'50%', background:`${s.color}22`,
                  border:`2px solid ${s.color}`, display:'flex', alignItems:'center',
                  justifyContent:'center', fontSize:'0.75rem', fontWeight:700, color: s.color, flexShrink:0
                }}>{s.step}</div>
                <div>
                  <div style={{fontWeight:600, fontSize:'0.87rem', marginBottom:2}}>{s.action}</div>
                  <div style={{fontSize:'0.75rem', color:'#64748b'}}>{s.timeline}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
