import React, { useState, useEffect } from 'react';
import client from '../api/client';

export default function ReviewQueue({ user }) {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);
  
  // Filters
  const [scopeFilter, setScopeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('pending');
  const [selectedIds, setSelectedIds] = useState([]);
  
  // Action state
  const [actionNotes, setActionNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetchRecords();
  }, [scopeFilter, statusFilter]);

  const fetchRecords = async () => {
    setLoading(true);
    try {
      const response = await client.get('records/', {
        params: {
          scope: scopeFilter || undefined,
          review_status: statusFilter || undefined,
        }
      });
      setRecords(response.data.results || response.data);
      setSelectedIds([]);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectRow = (id) => {
    setSelectedIds(prev => 
      prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]
    );
  };

  const handleSelectAll = (e) => {
    if (e.target.checked) {
      setSelectedIds(records.map(r => r.id));
    } else {
      setSelectedIds([]);
    }
  };

  const handleBulkAction = async (action) => {
    if (selectedIds.length === 0) return;
    if (action === 'reject' && !actionNotes) {
      alert("Rejections require explanatory notes in the notes field.");
      return;
    }
    
    setSubmitting(true);
    try {
      await client.post('records/bulk-action/', {
        record_ids: selectedIds,
        action: action,
        notes: actionNotes
      });
      setActionNotes('');
      await fetchRecords();
      setSelectedRecord(null);
    } catch (err) {
      alert(err.response?.data?.error || "Failed to execute bulk action.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSingleAction = async (id, action) => {
    if (action === 'reject' && !actionNotes) {
      alert("Please provide rejection notes first.");
      return;
    }
    
    setSubmitting(true);
    try {
      if (action === 'approve') {
        await client.post(`records/${id}/approve/`, { notes: actionNotes });
      } else if (action === 'reject') {
        await client.post(`records/${id}/reject/`, { notes: actionNotes });
      } else if (action === 'flag') {
        await client.post(`records/${id}/flag/`, { notes: actionNotes });
      } else if (action === 'lock') {
        await client.post(`records/${id}/lock/`);
      }
      
      setActionNotes('');
      await fetchRecords();
      // Update selected record view
      const updatedRes = await client.get(`records/${id}/`);
      setSelectedRecord(updatedRes.data);
    } catch (err) {
      alert(err.response?.data?.error || "Operation failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleResolveFlag = async (flagId, note) => {
    try {
      await client.post(`records/flags/${flagId}/resolve/`, { resolution_note: note });
      if (selectedRecord) {
        const updatedRes = await client.get(`records/${selectedRecord.id}/`);
        setSelectedRecord(updatedRes.data);
      }
      fetchRecords();
    } catch (err) {
      alert("Resolution failed.");
    }
  };

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div>
        <h1 style={{ fontSize: '1.875rem', fontWeight: 800, color: '#fff' }}>Sustainability Review Ledger</h1>
        <p style={{ color: '#9ca3af' }}>Validate emissions math, resolve warning anomalies, and sign off data layers for audit readiness.</p>
      </div>

      {/* Filters & Actions Bar */}
      <div className="glass-panel" style={{ padding: '1.25rem', display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <label style={{ marginRight: '0.5rem', fontSize: '0.8rem', color: '#9ca3af' }}>GHG Scope:</label>
            <select value={scopeFilter} onChange={(e) => setScopeFilter(e.target.value)} style={{ padding: '0.4rem', background: '#0b0c10', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '4px' }}>
              <option value="">All Scopes</option>
              <option value="scope_1">Scope 1 (Direct)</option>
              <option value="scope_2">Scope 2 (Energy)</option>
              <option value="scope_3">Scope 3 (Indirect)</option>
            </select>
          </div>

          <div>
            <label style={{ marginRight: '0.5rem', fontSize: '0.8rem', color: '#9ca3af' }}>Status:</label>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ padding: '0.4rem', background: '#0b0c10', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '4px' }}>
              <option value="">All Records</option>
              <option value="pending">Pending Review</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="flagged">Flagged for Review</option>
            </select>
          </div>
        </div>

        {/* Action input note for workflow operations */}
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <input 
            type="text" 
            placeholder="Add explanation note here..."
            value={actionNotes}
            onChange={(e) => setActionNotes(e.target.value)}
            style={{
              background: '#0b0c10',
              border: '1px solid var(--border-color)',
              color: '#fff',
              padding: '0.5rem',
              borderRadius: '6px',
              width: '240px',
              fontSize: '0.85rem'
            }}
          />
          <button className="btn btn-approve" onClick={() => handleBulkAction('approve')} disabled={selectedIds.length === 0 || submitting}>
            Approve ({selectedIds.length})
          </button>
          <button className="btn btn-reject" onClick={() => handleBulkAction('reject')} disabled={selectedIds.length === 0 || submitting}>
            Reject ({selectedIds.length})
          </button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '2rem', alignItems: 'start' }}>
        {/* Main List */}
        <div className="glass-panel" style={{ flex: selectedRecord ? '1.5' : '1', overflow: 'hidden', padding: '1rem' }}>
          <table className="custom-table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>
                  <input type="checkbox" onChange={handleSelectAll} checked={selectedIds.length === records.length && records.length > 0} />
                </th>
                <th>Source Category</th>
                <th>Activity Description</th>
                <th>Calculated CO2e</th>
                <th>Status</th>
                <th>Warnings</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', color: '#6b7280', padding: '2rem' }}>Loading records...</td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', color: '#6b7280', padding: '2rem' }}>No matching records found. Ingest files first.</td>
                </tr>
              ) : (
                records.map(record => (
                  <tr 
                    key={record.id} 
                    onClick={() => setSelectedRecord(record)}
                    style={{ 
                      cursor: 'pointer',
                      background: selectedRecord?.id === record.id ? 'rgba(255,255,255,0.03)' : 'transparent'
                    }}
                  >
                    <td onClick={(e) => e.stopPropagation()}>
                      <input 
                        type="checkbox" 
                        checked={selectedIds.includes(record.id)} 
                        onChange={() => handleSelectRow(record.id)} 
                      />
                    </td>
                    <td>
                      <span style={{ fontWeight: 600, color: record.scope === 'scope_1' ? 'var(--scope-1)' : record.scope === 'scope_2' ? 'var(--scope-2)' : 'var(--scope-3)' }}>
                        {record.category.replace('_', ' ').toUpperCase()}
                      </span>
                    </td>
                    <td>
                      <div style={{ maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {record.activity_description}
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#9ca3af' }}>{record.facility_name || 'Generic Location'}</div>
                    </td>
                    <td>
                      <span style={{ fontWeight: 700 }}>{parseFloat(record.co2e_kg).toFixed(1)} kg</span>
                    </td>
                    <td>
                      <span className={`badge badge-${record.review_status}`}>
                        {record.review_status.replace('_', ' ')}
                      </span>
                    </td>
                    <td>
                      {record.validation_flags?.length > 0 ? (
                        <span className="badge" style={{ background: 'rgba(236,72,153,0.1)', color: '#ec4899' }}>
                          ⚠️ {record.validation_flags.length} issue(s)
                        </span>
                      ) : (
                        <span style={{ color: '#10b981' }}>✓ Good</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Audit Inspect Side-Panel */}
        {selectedRecord && (
          <div className="glass-panel animate-fade-in" style={{ flex: '1', padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1.5rem', background: '#0e111a', borderLeft: '2px solid #4f46e5' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '0.75rem' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#fff' }}>Detailed Audit Inspector</h3>
              <button className="btn btn-secondary" onClick={() => setSelectedRecord(null)} style={{ padding: '0.2rem 0.5rem', fontSize: '0.8rem' }}>Close</button>
            </div>

            {/* Calculations metrics */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', background: 'rgba(255,255,255,0.02)', padding: '1rem', borderRadius: '8px' }}>
              <div>
                <span style={{ fontSize: '0.7rem', color: '#9ca3af', textTransform: 'uppercase' }}>Operational Quantity</span>
                <div style={{ fontWeight: 700, color: '#fff' }}>{parseFloat(selectedRecord.raw_quantity).toFixed(2)} {selectedRecord.raw_unit}</div>
              </div>
              <div>
                <span style={{ fontSize: '0.7rem', color: '#9ca3af', textTransform: 'uppercase' }}>Normalized Metric</span>
                <div style={{ fontWeight: 700, color: '#10b981' }}>{parseFloat(selectedRecord.normalized_quantity).toFixed(2)} {selectedRecord.normalized_unit}</div>
              </div>
              <div style={{ gridColumn: 'span 2', borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: '0.5rem', marginTop: '0.5rem' }}>
                <span style={{ fontSize: '0.7rem', color: '#9ca3af', textTransform: 'uppercase' }}>Assigned Emission Factor</span>
                <div style={{ fontSize: '0.85rem', color: '#fff', fontWeight: 500 }}>
                  {selectedRecord.emission_factor} {selectedRecord.emission_factor_unit}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af', fontStyle: 'italic' }}>Source: {selectedRecord.emission_factor_source}</div>
              </div>
            </div>

            {/* Validation Flags list */}
            <div>
              <h4 style={{ fontSize: '0.85rem', fontWeight: 700, color: '#fff', marginBottom: '0.5rem' }}>Anomalies & Quality Logs</h4>
              {selectedRecord.validation_flags?.length === 0 ? (
                <div style={{ color: '#10b981', fontSize: '0.85rem' }}>✓ Row successfully validated. No anomalies detected.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {selectedRecord.validation_flags.map(flag => (
                    <div key={flag.id} style={{ padding: '0.75rem', background: flag.is_resolved ? 'rgba(16,185,129,0.05)' : 'rgba(236,72,153,0.05)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '6px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontWeight: 600, fontSize: '0.8rem', color: flag.is_resolved ? '#10b981' : '#ec4899' }}>
                          [{flag.severity.toUpperCase()}] {flag.flag_type.replace('_', ' ')}
                        </span>
                        {!flag.is_resolved && (
                          <button 
                            className="btn btn-approve"
                            style={{ padding: '0.1rem 0.4rem', fontSize: '0.7rem' }}
                            onClick={() => {
                              const note = prompt("Please enter resolution explanation notes:");
                              if (note !== null) handleResolveFlag(flag.id, note);
                            }}
                          >
                            Resolve
                          </button>
                        )}
                      </div>
                      <p style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.25rem' }}>{flag.message}</p>
                      {flag.is_resolved && (
                        <p style={{ fontSize: '0.7rem', color: '#10b981', marginTop: '0.25rem' }}>
                          Resolved by {flag.resolved_by_username}: {flag.resolution_note}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Single actions bar */}
            {!selectedRecord.is_locked ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginTop: 'auto' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.5rem' }}>
                  <button className="btn btn-approve" onClick={() => handleSingleAction(selectedRecord.id, 'approve')} disabled={submitting}>Approve</button>
                  <button className="btn btn-reject" onClick={() => handleSingleAction(selectedRecord.id, 'reject')} disabled={submitting}>Reject</button>
                  <button className="btn btn-flag" onClick={() => handleSingleAction(selectedRecord.id, 'flag')} disabled={submitting}>Flag</button>
                </div>
                {user.role === 'admin' && selectedRecord.review_status === 'approved' && (
                  <button className="btn btn-primary" onClick={() => handleSingleAction(selectedRecord.id, 'lock')} disabled={submitting} style={{ background: '#3b82f6', justifyContent: 'center' }}>
                    🔒 Lock Immutable for Audit
                  </button>
                )}
              </div>
            ) : (
              <div style={{ textAlign: 'center', background: 'rgba(59,130,246,0.1)', padding: '1rem', border: '1px dashed #3b82f6', borderRadius: '8px', color: '#3b82f6', fontWeight: 600, fontSize: '0.85rem' }}>
                🔒 This record is locked for audit. It is legally immutable and cannot be updated.
              </div>
            )}

            {/* Raw JSON Data structure */}
            <div>
              <h4 style={{ fontSize: '0.85rem', fontWeight: 700, color: '#fff', marginBottom: '0.5rem' }}>Raw SAP / Portal JSON View</h4>
              <pre style={{
                background: '#0b0c10',
                padding: '0.75rem',
                borderRadius: '6px',
                color: '#818cf8',
                fontSize: '0.75rem',
                overflowX: 'auto',
                maxHeight: '180px',
                border: '1px solid var(--border-color)'
              }}>
                {JSON.stringify(selectedRecord.raw_data, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
