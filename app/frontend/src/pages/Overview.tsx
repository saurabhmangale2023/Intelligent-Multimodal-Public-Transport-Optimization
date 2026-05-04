import { useEffect, useState } from 'react';
import { api } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

interface OverviewData {
  total_routes: number;
  total_stops: number;
  avg_daily_demand: number;
  overloaded_routes: number;
  max_overload_pct: number;
  yoy_growth_pct: number;
  model_mape: number;
  top_overloaded: { Route_ID: number; overload_pct: number; baseline_capacity: number; forecast_demand: number }[];
  route_types: Record<string, number>;
}

const COLORS = ['#ef4444', '#f59e0b', '#3b82f6', '#14b8a6', '#8b5cf6', '#ec4899'];

export default function Overview() {
  const [data, setData] = useState<OverviewData | null>(null);

  useEffect(() => { api.getNetworkOverview().then(setData); }, []);

  if (!data) return <div className="loading"><span className="spinner" /> Loading overview...</div>;

  const typeData = Object.entries(data.route_types).map(([k, v]) => ({ name: k, count: v }));

  return (
    <div>
      <div className="page-header">
        <h2>Network Overview</h2>
        <p>Dubai RTA bus network performance dashboard — real-time KPIs and system health</p>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total Routes</div>
          <div className="kpi-value">{data.total_routes}</div>
          <div className="kpi-sub">Active corridors</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Stops</div>
          <div className="kpi-value">{data.total_stops}</div>
          <div className="kpi-sub">Across all zones</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Avg Daily Demand</div>
          <div className="kpi-value">{data.avg_daily_demand.toLocaleString()}</div>
          <div className="kpi-sub">Passengers/day</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">YoY Growth</div>
          <div className="kpi-value">{data.yoy_growth_pct}%</div>
          <div className="kpi-sub">2024 vs 2023</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Overloaded Routes</div>
          <div className="kpi-value">{data.overloaded_routes}</div>
          <div className="kpi-sub">Above capacity threshold</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Model MAPE</div>
          <div className="kpi-value">{data.model_mape}%</div>
          <div className="kpi-sub">XGBoost Enhanced (OOT)</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Top Overloaded Corridors</div>
          <table className="data-table">
            <thead><tr><th>Route</th><th>Overload %</th><th>Capacity</th><th>Forecast</th></tr></thead>
            <tbody>
              {data.top_overloaded.map((r, i) => (
                <tr key={r.Route_ID}>
                  <td style={{color: COLORS[i] || '#94a3b8', fontWeight: 700}}>Route {r.Route_ID}</td>
                  <td><span className={`badge ${r.overload_pct > 20 ? 'badge-critical' : r.overload_pct > 10 ? 'badge-high' : r.overload_pct > 0 ? 'badge-moderate' : 'badge-ok'}`}>
                    {r.overload_pct.toFixed(1)}%
                  </span></td>
                  <td>{Math.round(r.baseline_capacity).toLocaleString()}</td>
                  <td>{Math.round(r.forecast_demand).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <div className="card-title">Route Type Distribution</div>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={typeData} layout="vertical" margin={{left: 20, right: 20}}>
                <XAxis type="number" tick={{fill: '#64748b', fontSize: 12}} />
                <YAxis type="category" dataKey="name" tick={{fill: '#94a3b8', fontSize: 13}} width={80} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                  {typeData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
