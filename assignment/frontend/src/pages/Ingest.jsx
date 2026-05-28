import React, { useState, useEffect } from 'react';
import client from '../api/client';

export default function Ingest() {
  const [sources, setSources] = useState([]);
  const [batches, setBatches] = useState([]);
  const [selectedSource, setSelectedSource] = useState('');
  const [file, setFile] = useState(null);
  
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [loading, setLoading] = useState(true);

  // Source Type Display map
  const sourceTypeLabels = {
    'sap': 'SAP Fuel/Procurement Flat File',
    'utility': 'Electricity Utility Invoice CSV',
    'travel': 'Concur Travel Platform (SAE Extract)'
  };

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [sourcesRes, batchesRes] = await Promise.all([
        client.get('ingest/sources/'),
        client.get('ingest/batches/')
      ]);
      setSources(sourcesRes.data.results || sourcesRes.data);
      setBatches(batchesRes.data.results || batchesRes.data);
      
      // Auto-select first source if available
      const results = sourcesRes.data.results || sourcesRes.data;
      if (results.length > 0) {
        setSelectedSource(results[0].id);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateMockSources = async () => {
    setLoading(true);
    try {
      await Promise.all([
        client.post('ingest/sources/', { name: 'SAP Production System', source_type: 'sap', config: { encoding: 'utf-8', delimiter: '\t' } }),
        client.post('ingest/sources/', { name: 'ConEd Power Invoices', source_type: 'utility', config: { billing_period: 'monthly' } }),
        client.post('ingest/sources/', { name: 'Concur Corporate SAE', source_type: 'travel', config: { platform: 'concur' } })
      ]);
      await fetchData();
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file || !selectedSource) {
      setErrorMessage("Please select a data source and specify a CSV file.");
      return;
    }

    setUploading(true);
    setUploadMessage('Uploading & Parsing file...');
    setErrorMessage('');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('source_id', selectedSource);

    try {
      const response = await client.post('ingest/upload/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setUploadMessage(`Successfully ingested batch. Processed: ${response.data.results.total} rows. Success: ${response.data.results.success}. Failures: ${response.data.results.failed}.`);
      setFile(null);
      
      // Refresh
      const batchesRes = await client.get('ingest/batches/');
      setBatches(batchesRes.data.results || batchesRes.data);
    } catch (err) {
      if (err.response?.status === 409) {
        setErrorMessage(err.response.data.warning || "File has already been ingested.");
      } else {
        setErrorMessage(err.response?.data?.error || "Incompatible columns or malformed row schema.");
      }
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return <div style={{ color: '#9ca3af' }}>Retrieving data configurations...</div>;
  }

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      <div>
        <h1 style={{ fontSize: '1.875rem', fontWeight: 800, color: '#fff' }}>Emissions Activity Ingestor</h1>
        <p style={{ color: '#9ca3af' }}>Upload operational metrics from SAP, Utility invoices, and Travel platforms.</p>
      </div>

      {sources.length === 0 ? (
        <div className="glass-panel" style={{ padding: '2rem', textAlign: 'center' }}>
          <h3 style={{ marginBottom: '1rem', color: '#fff' }}>No Active Data Sources</h3>
          <p style={{ color: '#9ca3af', marginBottom: '1.5rem' }}>Create sandbox connections representing typical SAP systems, utility logins, and corporate platforms to ingest.</p>
          <button className="btn btn-primary" onClick={handleCreateMockSources}>
            🛠 Seed Sandbox Sources (SAP, Utility, Travel)
          </button>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', alignItems: 'start' }}>
          {/* Form */}
          <form className="glass-panel" onSubmit={handleUpload} style={{ padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#fff' }}>New Activity Batch Ingestion</h3>
            
            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600, color: '#9ca3af' }}>
                Select Active Source Target
              </label>
              <select 
                value={selectedSource} 
                onChange={(e) => setSelectedSource(e.target.value)}
                style={{
                  width: '100%',
                  background: '#0f121d',
                  border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: '8px',
                  padding: '0.75rem',
                  color: '#fff',
                  fontSize: '0.9rem',
                  outline: 'none'
                }}
              >
                {sources.map(src => (
                  <option key={src.id} value={src.id}>{src.name} ({sourceTypeLabels[src.source_type]})</option>
                ))}
              </select>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.75rem', textTransform: 'uppercase', fontWeight: 600, color: '#9ca3af' }}>
                Upload Raw File (CSV, TSV, SAE flat-file)
              </label>
              <div style={{
                border: '2px dashed rgba(255,255,255,0.1)',
                borderRadius: '8px',
                padding: '2rem',
                textAlign: 'center',
                background: 'rgba(255,255,255,0.01)',
                cursor: 'pointer',
                transition: 'var(--transition-smooth)'
              }} onClick={() => document.getElementById('file-input').click()}>
                <span style={{ fontSize: '2rem', display: 'block', marginBottom: '0.5rem' }}>📁</span>
                <span style={{ fontSize: '0.85rem', color: '#9ca3af' }}>
                  {file ? `Selected: ${file.name}` : 'Click to select or drop operational data'}
                </span>
                <input 
                  id="file-input"
                  type="file"
                  onChange={(e) => setFile(e.target.files[0])}
                  style={{ display: 'none' }}
                />
              </div>
            </div>

            {uploadMessage && (
              <div style={{ padding: '0.75rem', borderRadius: '6px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', color: '#10b981', fontSize: '0.85rem' }}>
                {uploadMessage}
              </div>
            )}

            {errorMessage && (
              <div style={{ padding: '0.75rem', borderRadius: '6px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: '#ef4444', fontSize: '0.85rem' }}>
                {errorMessage}
              </div>
            )}

            <button type="submit" className="btn btn-primary" disabled={uploading || !file} style={{ justifyContent: 'center' }}>
              {uploading ? 'Processing File...' : '🚀 Ingest & Normalize Batch'}
            </button>
          </form>

          {/* Guidelines info */}
          <div className="glass-panel" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#fff' }}>Source Mappings & Guidance</h3>
            
            <div style={{ borderLeft: '3px solid #ef4444', paddingLeft: '1rem' }}>
              <h4 style={{ fontSize: '0.9rem', color: '#fff' }}>SAP Flat Files (`sap_fuel_procurement.csv`)</h4>
              <p style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Delimiter: Tab-separated. Parses posting dates `BUDAT` in German formats, WERKS plant mappings, and resolves Scope 1 combustion vs Scope 3 purchasing.</p>
            </div>

            <div style={{ borderLeft: '3px solid #f59e0b', paddingLeft: '1rem' }}>
              <h4 style={{ fontSize: '0.9rem', color: '#fff' }}>Electricity Utility Invoices (`utility_electricity.csv`)</h4>
              <p style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Parses energy usages, flags non-aligned billing periods and ESTIMATED readings (triggering a warning validation flag).</p>
            </div>

            <div style={{ borderLeft: '3px solid #10b981', paddingLeft: '1rem' }}>
              <h4 style={{ fontSize: '0.9rem', color: '#fff' }}>Concur SAE extracts (`travel_concur_sae.csv`)</h4>
              <p style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Resolves distances based on airport codes (JFK, LHR, LAX) using a high-precision Haversine solver. Integrates cabin factor logic.</p>
            </div>
          </div>
        </div>
      )}

      {/* Historical Batches List */}
      {sources.length > 0 && (
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem', color: '#fff' }}>Processed Ingestion Runs</h3>
          <div style={{ overflowX: 'auto' }}>
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Original Filename</th>
                  <th>Source</th>
                  <th>Status</th>
                  <th>Total Rows</th>
                  <th>Success</th>
                  <th>Failed Rows</th>
                  <th>Flagged Warnings</th>
                  <th>Uploaded At</th>
                </tr>
              </thead>
              <tbody>
                {batches.length === 0 ? (
                  <tr>
                    <td colSpan="8" style={{ textAlign: 'center', color: '#6b7280', padding: '2rem' }}>
                      No batches processed yet. Upload sample data files above.
                    </td>
                  </tr>
                ) : (
                  batches.map(batch => (
                    <tr key={batch.id}>
                      <td style={{ fontWeight: 600 }}>{batch.original_filename}</td>
                      <td>
                        <span className="badge" style={{ background: 'rgba(255,255,255,0.05)', color: '#fff' }}>
                          {batch.source_name}
                        </span>
                      </td>
                      <td>
                        <span className={`badge badge-${batch.status.includes('errors') ? 'flagged' : batch.status === 'completed' ? 'approved' : 'rejected'}`}>
                          {batch.status.replace('_', ' ')}
                        </span>
                      </td>
                      <td>{batch.total_rows}</td>
                      <td style={{ color: '#10b981', fontWeight: 600 }}>{batch.success_rows}</td>
                      <td style={{ color: batch.failed_rows > 0 ? '#ef4444' : '#9ca3af', fontWeight: 600 }}>{batch.failed_rows}</td>
                      <td style={{ color: batch.flagged_rows > 0 ? '#ec4899' : '#9ca3af', fontWeight: 600 }}>{batch.flagged_rows}</td>
                      <td style={{ color: '#9ca3af', fontSize: '0.8rem' }}>
                        {new Date(batch.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
