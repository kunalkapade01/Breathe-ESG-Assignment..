import React, { useState, useEffect } from 'react';
import client from '../api/client';

export default function AuditLog() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get('audit/')
      .then(res => {
        setLogs(res.data.results || res.data);
        setLoading(false);
      })
      .catch(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return <div style={{ color: '#9ca3af' }}>Retrieving complete audit ledger logs...</div>;
  }

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      <div>
        <h1 style={{ fontSize: '1.875rem', fontWeight: 800, color: '#fff' }}>Immutable Audit Trail</h1>
        <p style={{ color: '#9ca3af' }}>Chronological history ledger of all operational data uploads, analyst edits, approvals, and system-level resolutions.</p>
      </div>

      <div className="glass-panel" style={{ padding: '2rem' }}>
        {logs.length === 0 ? (
          <div style={{ textAlign: 'center', color: '#6b7280', padding: '2rem' }}>
            No operations have been recorded in the ledger yet. Try uploading a batch or approving a record.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {logs.map(log => (
              <div 
                key={log.id} 
                className="glass-panel"
                style={{ 
                  padding: '1.25rem', 
                  display: 'flex', 
                  justifyContent: 'space-between', 
                  alignItems: 'center',
                  background: 'rgba(255,255,255,0.01)',
                  borderLeft: `3px solid ${
                    log.action.includes('approve') ? 'var(--status-approved)' : 
                    log.action.includes('reject') ? 'var(--status-rejected)' : 
                    log.action.includes('lock') ? 'var(--status-locked)' : 
                    'var(--status-pending)'
                  }`
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                    <span className={`badge badge-${
                      log.action.includes('approve') ? 'approved' : 
                      log.action.includes('reject') ? 'rejected' : 
                      log.action.includes('lock') ? 'locked' : 
                      'pending'
                    }`}>
                      {log.action.replace('_', ' ').toUpperCase()}
                    </span>
                    <span style={{ fontWeight: 600, fontSize: '0.9rem', color: '#fff' }}>
                      Operational Action by <span style={{ color: '#818cf8' }}>{log.username}</span>
                    </span>
                  </div>
                  
                  {log.notes && (
                    <p style={{ fontSize: '0.85rem', color: '#d1d5db', background: 'rgba(255,255,255,0.02)', padding: '0.5rem', borderRadius: '4px', border: '1px solid rgba(255,255,255,0.03)' }}>
                      📝 Note: {log.notes}
                    </p>
                  )}
                  
                  {log.field_changed && (
                    <div style={{ fontSize: '0.8rem' }}>
                      <code style={{ background: 'rgba(255,255,255,0.05)', padding: '0.2rem 0.4rem', borderRadius: '4px', color: '#ec4899' }}>
                        Field Diff: {log.field_changed}
                      </code>
                      <span style={{ color: '#9ca3af', marginLeft: '0.5rem' }}>
                        Old: <s style={{ color: '#ef4444' }}>{log.old_value}</s> ➔ New: <span style={{ color: '#10b981' }}>{log.new_value}</span>
                      </span>
                    </div>
                  )}

                  <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>
                    Record Ref: {log.record || 'System Scope Context'}
                  </div>
                </div>

                <div style={{ textAlign: 'right', fontSize: '0.8rem', color: '#9ca3af' }}>
                  <div>{new Date(log.timestamp).toLocaleString()}</div>
                  <div style={{ fontSize: '0.7rem', color: '#6b7280', marginTop: '0.25rem' }}>IP: {log.ip_address || '127.0.0.1'}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
