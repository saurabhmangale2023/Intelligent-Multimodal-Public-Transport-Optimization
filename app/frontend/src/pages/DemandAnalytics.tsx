import { useEffect, useState } from 'react';
import { api } from '../services/api';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  BarChart, Bar, Cell, Legend,
} from 'recharts';

const COLORS = ['#14b8a6', '#8b5cf6', '#ec4899', '#3b82f6', '#f59e0b', '#ef4444',
                '#22c55e', '#06b6d4', '#f97316', '#6366f1', '#0ea5e9', '#f43f5e'];
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

export default function DemandAnalytics() {
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.getDemandAnalytics().then(setData); }, []);

  if (!data) return <div className="loading"><span className="spinner" /> Loading analytics...</div>;

  const seasonalData = Object.entries(data.seasonal_pattern).map(([m, v]) => ({
    month: MONTHS[parseInt(m) - 1], demand: v as number,
  }));

  const congData = Object.entries(data.congestion_demand).map(([k, v]) => ({
    level: `Level ${k}`, demand: v as number,
  }));

  const typeData = Object.entries(data.by_route_type).map(([k, v]) => ({
    type: k, demand: v as number,
  }));

  const wdData = [
    { name: 'Weekday', demand: data.weekday_weekend.weekday },
    { name: 'Weekend', demand: data.weekday_weekend.weekend },
  ];

  return (
    <div>
      <div className="page-header">
        <h2>Demand Analytics</h2>
        <p>Growth decomposition, seasonality, congestion-demand interaction analysis</p>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Monthly Network Demand Trend</div>
          <div className="chart-container">
            <ResponsiveContainer>
              <LineChart data={data.monthly_demand} margin={{top: 10, right: 20, bottom: 0, left: 10}}>
                <XAxis dataKey="Date" tick={{fill: '#64748b', fontSize: 10}}
                  interval={Math.floor(data.monthly_demand.length / 8)} />
                <YAxis tick={{fill: '#64748b', fontSize: 11}} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Line type="monotone" dataKey="Total_Pax" stroke="#14b8a6" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Seasonal Pattern (Monthly Avg)</div>
          <div className="chart-container">
            <ResponsiveContainer>
              <BarChart data={seasonalData} margin={{top: 10, right: 20, bottom: 0, left: 10}}>
                <XAxis dataKey="month" tick={{fill: '#94a3b8', fontSize: 12}} />
                <YAxis tick={{fill: '#64748b', fontSize: 11}} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Bar dataKey="demand" radius={[4, 4, 0, 0]}>
                  {seasonalData.map((_, i) => (
                    <Cell key={i} fill={[11,12,1,2,3].includes(i+1 > 10 ? i-9 : i+1) ? '#14b8a6' : '#334155'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid-3">
        <div className="card">
          <div className="card-title">Congestion vs Demand</div>
          <div className="chart-container">
            <ResponsiveContainer>
              <BarChart data={congData}>
                <XAxis dataKey="level" tick={{fill: '#94a3b8', fontSize: 11}} />
                <YAxis tick={{fill: '#64748b', fontSize: 11}} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Bar dataKey="demand" radius={[4, 4, 0, 0]}>
                  {congData.map((_, i) => <Cell key={i} fill={['#22c55e','#14b8a6','#f59e0b','#f97316','#ef4444'][i] || '#8b5cf6'} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">By Route Type</div>
          <div className="chart-container">
            <ResponsiveContainer>
              <BarChart data={typeData} layout="vertical" margin={{left: 10}}>
                <XAxis type="number" tick={{fill: '#64748b', fontSize: 11}} />
                <YAxis type="category" dataKey="type" tick={{fill: '#94a3b8', fontSize: 12}} width={70} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Bar dataKey="demand" radius={[0, 4, 4, 0]}>
                  {typeData.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">Weekday vs Weekend</div>
          <div className="chart-container">
            <ResponsiveContainer>
              <BarChart data={wdData} margin={{top: 30}}>
                <XAxis dataKey="name" tick={{fill: '#94a3b8', fontSize: 13}} />
                <YAxis tick={{fill: '#64748b', fontSize: 11}} />
                <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
                <Bar dataKey="demand" radius={[6, 6, 0, 0]} barSize={60}>
                  <Cell fill="#14b8a6" /><Cell fill="#8b5cf6" />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Route-Level Yearly Growth</div>
        <div style={{height: 360}}>
          <ResponsiveContainer>
            <BarChart data={(() => {
              const years = [...new Set(data.route_yearly.map((r: any) => r.year))].sort();
              const routes = [...new Set(data.route_yearly.map((r: any) => r.Route_ID))].sort();
              return routes.map((rid: any) => {
                const row: any = { route: `R${rid}` };
                years.forEach((y: any) => {
                  const match = data.route_yearly.find((r: any) => r.Route_ID === rid && r.year === y);
                  row[`Y${y}`] = match ? match.Total_Pax : 0;
                });
                return row;
              });
            })()} margin={{left: 10}}>
              <XAxis dataKey="route" tick={{fill: '#94a3b8', fontSize: 11}} />
              <YAxis tick={{fill: '#64748b', fontSize: 11}} />
              <Tooltip contentStyle={{background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#f1f5f9'}} />
              <Legend wrapperStyle={{fontSize: 12}} />
              {['Y2022','Y2023','Y2024','Y2025'].map((y, i) => (
                <Bar key={y} dataKey={y} fill={COLORS[i]} radius={[2,2,0,0]} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
