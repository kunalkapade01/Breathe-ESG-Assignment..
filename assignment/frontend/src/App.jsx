import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import client from './api/client';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Ingest from './pages/Ingest';
import ReviewQueue from './pages/ReviewQueue';
import AuditLog from './pages/AuditLog';

function Layout({ children, onLogout, user }) {
  const location = useLocation();
  
  return (
    <div style={{ display: 'flex', minHeight: '100vh', backgroundColor: '#0b0c10' }}>
      <aside className="sidebar">
        <div style={{ marginBottom: '2rem' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, tracking: '0.05em', color: '#fff', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ color: '#4f46e5' }}>✦</span> BREATHE ESG
          </h2>
          <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.25rem' }}>
            Active: {user?.tenant?.name || 'Default Tenant'}
          </div>
        </div>
        
        <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', flex: 1 }}>
          <Link to="/" className={`btn ${location.pathname === '/' ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start' }}>
            📊 Dashboard
          </Link>
          <Link to="/ingest" className={`btn ${location.pathname === '/ingest' ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start' }}>
            📥 Data Ingestion
          </Link>
          <Link to="/review" className={`btn ${location.pathname === '/review' ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start' }}>
            ⚖️ Review Queue
          </Link>
          <Link to="/audit" className={`btn ${location.pathname === '/audit' ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start' }}>
            📜 Audit Ledger
          </Link>
        </nav>
        
        <div style={{ borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '1rem', marginTop: 'auto' }}>
          <div style={{ marginBottom: '0.75rem', fontSize: '0.85rem' }}>
            <div style={{ color: '#fff', fontWeight: 600 }}>{user?.username}</div>
            <div style={{ color: '#9ca3af', fontSize: '0.75rem', textTransform: 'capitalize' }}>Role: {user?.role}</div>
          </div>
          <button className="btn btn-secondary" onClick={onLogout} style={{ width: '100%', justifyContent: 'center', background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444', borderColor: 'rgba(239,68,68,0.2)' }}>
            Logout
          </button>
        </div>
      </aside>
      
      <main style={{ marginLeft: 240, padding: '2.5rem', flex: 1, overflowY: 'auto' }}>
        {children}
      </main>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  
  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      client.get('auth/me/')
        .then(res => {
          setUser(res.data);
          setLoading(false);
        })
        .catch(() => {
          localStorage.removeItem('token');
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, []);

  const handleLogin = (token, loggedInUser) => {
    localStorage.setItem('token', token);
    setUser(loggedInUser);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
  };

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#0b0c10', color: '#fff' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{ border: '4px solid rgba(255,255,255,0.1)', borderLeftColor: '#4f46e5', borderRadius: '50%', width: 40, height: 40, animation: 'spin 1s linear infinite', margin: '0 auto 1rem' }} />
          <p style={{ color: '#9ca3af' }}>Loading Breathe ESG Accounting Dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <Router>
      <Routes>
        <Route 
          path="/login" 
          element={user ? <Navigate to="/" /> : <Login onLogin={handleLogin} />} 
        />
        <Route 
          path="/*" 
          element={
            user ? (
              <Layout user={user} onLogout={handleLogout}>
                <Routes>
                  <Route path="/" element={<Dashboard />} />
                  <Route path="/ingest" element={<Ingest />} />
                  <Route path="/review" element={<ReviewQueue user={user} />} />
                  <Route path="/audit" element={<AuditLog />} />
                  <Route path="*" element={<Navigate to="/" />} />
                </Routes>
              </Layout>
            ) : (
              <Navigate to="/login" />
            )
          } 
        />
      </Routes>
    </Router>
  );
}
