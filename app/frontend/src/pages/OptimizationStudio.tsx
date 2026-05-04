import { useEffect, useState } from 'react';
import { api } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts';

interface Allocation {
  Route_ID: number; overload_pct: number; buses_allocated: number;
  residual_overload_pct: number; baseline_capacity: number;
  forecast_demand: number; demand_gap: number;
}

const BUDGETS = ['30', '60', '90'];

export default function OptimizationStudio() {
  const [budget, setBudget] = useState('60');
  const [allocations, setAllocations] = useState<Allocation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getOptimizationResults(budget).then(d => {
      setAllocations(d.allocations || []);
      setLoading(false);
    });
  }, [budget]);

  if (loading) return <div className="loading"><span className="spinner" /> Loading scenario...</div>;

  const totalBuses = allocations.reduce((s, a) => s + a.buses_allocated, 0);
  const stabilized = allocations.filter(a => a.residual_overload_pct <= 5).length;
  const maxResidual = Math.max(...allocations.map(a => a.residual_overload_pct));
  const overloaded = allocations.filter(a => a.overload_pct > 0).length;

  const chartData = allocations.map(a => ({
    route: `R${a.Route_ID}`,
    before: parseFloat(a.overload_pct.toFixed(1)),
    after: parseFloat(a.residual_overload_pct.toFixed(1)),
    buses: a.buses_allocated,
  })).sort((a, b) => b.before - a.before);

  return (
    <div>
      <div className="page-header">
        <h2>Optimization Studio</h2>
        <p>Budget-constrained fleet allocation scenarios — minimize maximum overload</p>
      </div>

      <div className="scenario-tabs">
        {BUDGETS.map(b => (
          <button key={b} className={`scenario-tab ${budget === b ? 'active' : ''}`}
            onClick={() => setBudget(b)}>
            {b} Buses
          </button>
        ))}
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Budget</div>
          <div className="kpi-value">{budget}</div>
          <div className="kpi-sub">Additional buses</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Allocated</div>
          <div className="kpi-value">{totalBuses}</div>
          <div className="kpi-sub">Buses deployed</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Routes Stabilized</div>
          <div className="kpi-value">{stabilized}/{allocations.length}</div>
          <div className="kpi-sub">&le;5% residual overload</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Max Residual</div>
          <div className="kpi-value">{maxResidual.toFixed(1)}%</div>
          <div className="kpi-sub">Worst case after allocation</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Overloaded Before</div>
          <div className="kpi-value">{overloaded}</div>
          <div className="kpi-sub">Routes above capacity</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Overload Before vs After Allocation</div>
          <div className="chart-container" style={{height: 380}}>
            <ResponsiveContainer>
              <BarChart data={chartData} margin={{top:10, right:20, bottom:0, left:10}}>
                <XAxis dataKey="route" tick={{fill:'#94a3b8', fontSize:11}} />
                <YAxis tick={{fill:'#64748b', fontSize:11}} label={{value:'Overload %', angle:-90, position:'insideLeft', style:{fill:'#64748b', fontSize:11}}} />
                <Tooltip contentStyle={{background:'#1e293b', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, color:'#f1f5f9'}} />
                <Legend wrapperStyle={{fontSize:12}} />
                <Bar dataKey="before" name="Before" fill="#ef4444" radius={[4,4,0,0]} />
                <Bar dataKey="after" name="After" fill="#22c55e" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Bus Allocation per Route</div>
          <div className="chart-container" style={{height: 380}}>
            <ResponsiveContainer>
              <BarChart data={chartData} margin={{top:10, right:20, bottom:0, left:10}}>
                <XAxis dataKey="route" tick={{fill:'#94a3b8', fontSize:11}} />
                <YAxis tick={{fill:'#64748b', fontSize:11}} label={{value:'Buses', angle:-90, position:'insideLeft', style:{fill:'#64748b', fontSize:11}}} />
                <Tooltip contentStyle={{background:'#1e293b', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, color:'#f1f5f9'}} />
                <Bar dataKey="buses" name="Allocated Buses" radius={[4,4,0,0]}>
                  {chartData.map((d, i) => (
                    <Cell key={i} fill={d.before > 0 ? '#f59e0b' : '#14b8a6'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Detailed Allocation Table</div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Route</th><th>Baseline Cap</th><th>Forecast</th>
              <th>Overload %</th><th>Buses</th><th>Residual %</th>
            </tr>
          </thead>
          <tbody>
            {allocations.sort((a, b) => b.overload_pct - a.overload_pct).map(a => (
              <tr key={a.Route_ID}>
                <td style={{fontWeight:700}}>Route {a.Route_ID}</td>
                <td>{Math.round(a.baseline_capacity).toLocaleString()}</td>
                <td>{Math.round(a.forecast_demand).toLocaleString()}</td>
                <td><span className={`badge ${a.overload_pct>10?'badge-high':a.overload_pct>0?'badge-moderate':'badge-ok'}`}>
                  {a.overload_pct.toFixed(1)}%</span></td>
                <td style={{fontWeight:700, color:'#14b8a6'}}>{a.buses_allocated}</td>
                <td><span className="badge badge-ok">{a.residual_overload_pct.toFixed(1)}%</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
