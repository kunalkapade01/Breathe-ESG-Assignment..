import React, { useState, useEffect } from 'react';
import { ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from 'recharts';
import client from '../api/client';

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get('records/dashboard-summary/')
      .then(res => {
        setSummary(res.data);
        setLoading(false);
      })
      .catch(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return <div style={{ color: '#9ca3af' }}>Loading analytical summaries...</div>;
  }

  if (!summary) {
    return <div style={{ color: '#ef4444' }}>Failed to retrieve data summary. Please ingest files first.</div>;
  }

  // Format charts data
  const scopeColors = {
    'scope_1': '#ef4444',
    'scope_2': '#f59e0b',
    'scope_3': '#10b981'
  };

  const scopeLabels = {
    'scope_1': 'Scope 1 (Direct)',
    'scope_2': 'Scope 2 (Energy)',
    'scope_3': 'Scope 3 (Value Chain)'
  };

  const pieData = summary.scopes.map(item => ({
    name: scopeLabels[item.scope] || item.scope,
    value: parseFloat(item.total_co2e_kg || 0),
    scope: item.scope
  })).filter(item => item.value > 0);

  const barData = summary.categories.map(item => ({
    name: item.category.replace('_', ' ').replace(/\w\S*/g, (w) => w.replace(/^\w/, (c) => c.toUpperCase())),
    emissions: parseFloat(item.total_co2e_kg || 0)
  }));

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      <div>
        <h1 style={{ fontSize: '1.875rem', fontWeight: 800, color: '#fff' }}>Emissions Summary Dashboard</h1>
        <p style={{ color: '#9ca3af' }}>Real-time organizational GHG emissions metrics & data quality checks.</p>
      </div>

      {/* KPI Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1.5rem' }}>
        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <div style={{ color: '#9ca3af', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600 }}>Total CO2e Ingested</div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, margin: '0.5rem 0', color: '#fff' }}>
            {(summary.total_co2e_kg / 1000).toFixed(2)} <span style={{ fontSize: '1rem', fontWeight: 500, color: '#9ca3af' }}>tCO2e</span>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#10b981' }}>➔ All active raw streams</div>
        </div>

        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <div style={{ color: '#9ca3af', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600 }}>Approved for Audit</div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, margin: '0.5rem 0', color: '#10b981' }}>
            {(summary.approved_co2e_kg / 1000).toFixed(2)} <span style={{ fontSize: '1rem', fontWeight: 500, color: '#9ca3af' }}>tCO2e</span>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#9ca3af' }}>{summary.approved_records} of {summary.total_records} records</div>
        </div>

        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <div style={{ color: '#9ca3af', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600 }}>Pending Review</div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, margin: '0.5rem 0', color: '#f59e0b' }}>
            {summary.pending_records} <span style={{ fontSize: '1rem', fontWeight: 500, color: '#9ca3af' }}>records</span>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#f59e0b' }}>➔ Awaiting analyst action</div>
        </div>

        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <div style={{ color: '#9ca3af', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600 }}>Flagged Warnings</div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, margin: '0.5rem 0', color: '#ec4899' }}>
            {summary.flagged_records} <span style={{ fontSize: '1rem', fontWeight: 500, color: '#9ca3af' }}>issues</span>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#ec4899' }}>➔ Outliers, unmapped, anomalies</div>
        </div>
      </div>

      {/* Visual Charts Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '2rem' }}>
        {/* Scope Pie */}
        <div className="glass-panel" style={{ padding: '2rem', minHeight: '380px' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1.5rem', color: '#fff' }}>Emissions by GHG Protocol Scope</h3>
          <div style={{ width: '100%', height: 260 }}>
            {pieData.length === 0 ? (
              <div style={{ display: 'flex', height: '100%', alignItems: 'center', justifyContent: 'center', color: '#6b7280' }}>
                No emissions computed yet. Ingest sample data.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="45%"
                    innerRadius={60}
                    outerRadius={85}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={scopeColors[entry.scope] || '#ccc'} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => `${(value / 1000).toFixed(2)} tCO2e`} />
                  <Legend verticalAlign="bottom" align="center" />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Categories Bar */}
        <div className="glass-panel" style={{ padding: '2rem', minHeight: '380px' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1.5rem', color: '#fff' }}>Emissions by Activity Category</h3>
          <div style={{ width: '100%', height: 260 }}>
            {barData.length === 0 ? (
              <div style={{ display: 'flex', height: '100%', alignItems: 'center', justifyContent: 'center', color: '#6b7280' }}>
                No category data. Ingest sample data.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData} margin={{ bottom: 20 }}>
                  <XAxis dataKey="name" stroke="#9ca3af" tick={{ fill: '#9ca3af', fontSize: 10 }} angle={-25} textAnchor="end" interval={0} />
                  <YAxis stroke="#9ca3af" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                  <Tooltip formatter={(value) => `${(value / 1000).toFixed(2)} tCO2e`} />
                  <Bar dataKey="emissions" fill="#4f46e5" radius={[4, 4, 0, 0]}>
                    {barData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={index % 2 === 0 ? '#4f46e5' : '#818cf8'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Recent Ledger Logs */}
      <div className="glass-panel" style={{ padding: '2rem' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem', color: '#fff' }}>Recent Analyst Action Logs</h3>
        <div style={{ overflowX: 'auto' }}>
          <table className="custom-table">
            <thead>
              <tr>
                <th>Action</th>
                <th>User</th>
                <th>Notes</th>
                <th>Field Update Info</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {summary.recent_activity.length === 0 ? (
                <tr>
                  <td colSpan="5" style={{ textAlign: 'center', color: '#6b7280', padding: '2rem' }}>
                    No actions logged on this tenant yet.
                  </td>
                </tr>
              ) : (
                summary.recent_activity.map(log => (
                  <tr key={log.id}>
                    <td>
                      <span className={`badge badge-${log.action.includes('approve') ? 'approved' : log.action.includes('reject') ? 'rejected' : log.action.includes('flag') ? 'flagged' : 'locked'}`}>
                        {log.action.replace('record_', '').replace('_', ' ')}
                      </span>
                    </td>
                    <td style={{ fontWeight: 600 }}>{log.username}</td>
                    <td style={{ color: '#d1d5db' }}>{log.notes || '—'}</td>
                    <td>
                      {log.field_changed ? (
                        <code style={{ fontSize: '0.8rem', background: 'rgba(255,255,255,0.05)', padding: '0.2rem 0.4rem', borderRadius: '4px' }}>
                          {log.field_changed}: {log.old_value} ➔ {log.new_value}
                        </code>
                      ) : '—'}
                    </td>
                    <td style={{ color: '#9ca3af', fontSize: '0.8rem' }}>
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
