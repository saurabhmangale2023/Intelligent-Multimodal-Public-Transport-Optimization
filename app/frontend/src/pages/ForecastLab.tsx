import { useEffect, useState } from 'react';
import { api } from '../services/api';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  BarChart, Bar, Cell,
} from 'recharts';

const COLORS = ['#14b8a6', '#8b5cf6', '#ec4899', '#3b82f6', '#f59e0b', '#ef4444',
                '#22c55e', '#06b6d4', '#f97316', '#6366f1', '#0ea5e9', '#f43f5e'];
const ROUTES = [101,102,103,104,105,106,107,108,109,110,111,112];

export default function ForecastLab() {
  const [metrics, setMetrics] = useState<any>(null);
  const [importance, setImportance] = useState<Record<string, number>>({});
  const [selectedRoute, setSelectedRoute] = useState(104);
  const [forecast, setForecast] = useState<any[]>([]);

  useEffect(() => {
    api.getForecast().then(setMetrics);
    api.getFeatureImportance().then(setImportance);
  }, []);

  useEffect(() => {
    api.getRouteForecast(selectedRoute).then(setForecast);
  }, [selectedRoute]);

  if (!metrics) return <div className="loading"><span className="spinner" /> Loading forecast data...</div>;

  const modelNames = [
    { key: 'naive', label: 'Naive Lag-7', color: '#64748b' },
    { key: 'ridge', label: 'Ridge', color: '#3b82f6' },
    { key: 'xgb_base', label: 'XGB Base', color: '#f59e0b' },
    { key: 'xgb_enhanced', label: 'XGB Enhanced', color: '#14b8a6' },
  ];
  const periods = ['val', 'shock', 'oot'];

  // Feature importance top 15
  const impData = Object.entries(importance).slice(0, 15).map(([k, v]) => ({
    feature: k.replace(/_/g, ' '), importance: parseFloat((v * 100).toFixed(2)),
  }));

  // Forecast chart: sample every 3rd day for performance
  const chartData = forecast.filter((_, i) => i % 3 === 0).map(d => ({
    date: d.Date,
    actual: Math.round(d.Total_Pax),
    predicted: Math.round(d.predicted),
  }));

  return (
    <div>
      <div className="page-header">
        <h2>Forecast Lab</h2>
        <p>Model comparison, route-level predictions, and feature explainability</p>
      </div>

      {/* Model Metrics Table */}
      <div className="card" style={{marginBottom: 24}}>
        <div className="card-title">Model Performance Comparison (MAPE %)</div>
        <table className="data-table">
          <thead>
            <tr><th>Model</th>{periods.map(p => <th key={p}>{p.toUpperCase()}</th>)}</tr>
          </thead>
          <tbody>
            {modelNames.map(m => (
              <tr key={m.key}>
                <td style={{color: m.color, fontWeight: 600}}>{m.label}</td>
                {periods.map(p => {
                  const k = `${m.key}_${p}`;
                  const val = metrics.model_metrics[k]?.mape;
                  return <td key={p}>{val !== undefined ? `${val}%` : '-'}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Route Forecast */}
      <div className="grid-2">
        <div className="card">
          <div className="card-title">Actual vs Predicted — Route {selectedRoute}</div>
          <div style={{display:'flex', gap:6, marginBottom:14, flexWrap:'wrap'}}>
            {ROUTES.map(r => (
              <button key={r} className={`scenario-tab ${selectedRoute === r ? 'active' : ''}`}
                onClick={() => setSelectedRoute(r)} style={{padding:'5px 12px', fontSize:'0.75rem'}}>{r}</button>
            ))}
          </div>
          <div className="chart-container" style={{height: 300}}>
            <ResponsiveContainer>
              <LineChart data={chartData} margin={{top:5, right:20, bottom:0, left:10}}>
                <XAxis dataKey="date" tick={{fill:'#64748b', fontSize:9}} interval={Math.floor(chartData.length/6)} />
                <YAxis tick={{fill:'#64748b', fontSize:11}} />
                <Tooltip contentStyle={{background:'#1e293b', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, color:'#f1f5f9'}} />
                <Line type="monotone" dataKey="actual" stroke="#94a3b8" strokeWidth={1} dot={false} name="Actual" />
                <Line type="monotone" dataKey="predicted" stroke="#14b8a6" strokeWidth={2} dot={false} name="Predicted" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Feature Importance (Top 15)</div>
          <div className="chart-container" style={{height: 380}}>
            <ResponsiveContainer>
              <BarChart data={impData} layout="vertical" margin={{left: 30, right: 20}}>
                <XAxis type="number" tick={{fill:'#64748b', fontSize:11}} />
                <YAxis type="category" dataKey="feature" tick={{fill:'#94a3b8', fontSize:10}} width={130} />
                <Tooltip contentStyle={{background:'#1e293b', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, color:'#f1f5f9'}}
                  formatter={(v: number) => `${v}%`} />
                <Bar dataKey="importance" radius={[0,4,4,0]}>
                  {impData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Per-route metrics */}
      <div className="card">
        <div className="card-title">Per-Route MAPE (%) — Enhanced Model</div>
        <table className="data-table">
          <thead><tr><th>Route</th><th>VAL</th><th>SHOCK</th><th>OOT</th></tr></thead>
          <tbody>
            {ROUTES.map(r => {
              const rm = metrics.route_metrics[r.toString()] || {};
              return (
                <tr key={r}>
                  <td style={{fontWeight: 600}}>Route {r}</td>
                  <td>{rm.val?.mape ?? '-'}%</td>
                  <td>{rm.shock?.mape ?? '-'}%</td>
                  <td>{rm.oot?.mape ?? '-'}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
