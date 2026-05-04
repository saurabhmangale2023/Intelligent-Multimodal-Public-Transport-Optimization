import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Overview from './pages/Overview';
import NetworkMap from './pages/NetworkMap';
import DemandAnalytics from './pages/DemandAnalytics';
import ForecastLab from './pages/ForecastLab';
import OptimizationStudio from './pages/OptimizationStudio';
import Recommendations from './pages/Recommendations';
import './index.css';

const navItems = [
  { path: '/', label: 'Overview', icon: '\u{1F4CA}' },
  { path: '/map', label: 'Network Map', icon: '\u{1F5FA}' },
  { path: '/analytics', label: 'Demand Analytics', icon: '\u{1F4C8}' },
  { path: '/forecast', label: 'Forecast Lab', icon: '\u{1F916}' },
  { path: '/optimization', label: 'Optimization', icon: '\u{2699}' },
  { path: '/recommendations', label: 'Recommendations', icon: '\u{1F3AF}' },
];

export default function App() {
  return (
    <BrowserRouter>
      <aside className="sidebar">
        <div className="sidebar-brand">
          <h1>Dubai Bus RTA</h1>
          <p>Route Optimization Platform</p>
        </div>
        <nav className="sidebar-nav">
          {navItems.map(n => (
            <NavLink key={n.path} to={n.path} end={n.path === '/'}
              className={({isActive}) => isActive ? 'active' : ''}>
              <span className="icon">{n.icon}</span>
              {n.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/map" element={<NetworkMap />} />
          <Route path="/analytics" element={<DemandAnalytics />} />
          <Route path="/forecast" element={<ForecastLab />} />
          <Route path="/optimization" element={<OptimizationStudio />} />
          <Route path="/recommendations" element={<Recommendations />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}
