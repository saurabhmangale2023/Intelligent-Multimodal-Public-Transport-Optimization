const API = 'http://localhost:8000/api';

async function fetchJSON(url: string) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export const api = {
  getRoutes: () => fetchJSON(`${API}/routes`),
  getRoute: (id: number) => fetchJSON(`${API}/routes/${id}`),
  getRouteForecast: (id: number) => fetchJSON(`${API}/routes/${id}/forecast`),
  getNetworkOverview: () => fetchJSON(`${API}/network/overview`),
  getNetworkMap: () => fetchJSON(`${API}/network/map`),
  getNetworkStops: () => fetchJSON(`${API}/network/stops`),
  getDemandAnalytics: () => fetchJSON(`${API}/analytics/demand`),
  getForecast: () => fetchJSON(`${API}/forecast`),
  getFeatureImportance: () => fetchJSON(`${API}/features/importance`),
  getScenarios: () => fetchJSON(`${API}/optimization/scenarios`),
  getOptimizationResults: (budget: string) => fetchJSON(`${API}/optimization/results?budget=${budget}`),
  getRecommendations: () => fetchJSON(`${API}/recommendations`),
};
