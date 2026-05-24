import React, { useState } from 'react';
import { exportSingle } from '../services/api';

export default function Export({ record, onToast }) {
  const [exporting, setExporting] = useState('');

  const handleExport = async (format) => {
    if (!record?.id) {
      onToast('No record to export', 'warning');
      return;
    }

    setExporting(format);
    try {
      const response = await exportSingle(record.id, format);

      // Create download link
      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');

      const extensions = { excel: 'xlsx', json: 'json', csv: 'csv' };
      link.href = url;
      link.download = `dsr_${record.id.slice(0, 8)}.${extensions[format]}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      onToast(`Exported as ${format.toUpperCase()} successfully!`, 'success');
    } catch (error) {
      onToast(
        'Export failed: ' + (error.response?.data?.detail || error.message),
        'error'
      );
    } finally {
      setExporting('');
    }
  };

  if (!record) {
    return (
      <div className="card">
        <div className="empty-state">
          <div className="empty-state-icon">&#128229;</div>
          <h3>No Record to Export</h3>
          <p>Upload and process a DSR image first, then export the results.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Export DSR Data</span>
        <span style={{ fontSize: '0.85rem', color: 'var(--text-light)' }}>
          {record.filename}
        </span>
      </div>

      <div className="export-options">
        <div
          className="export-card"
          onClick={() => !exporting && handleExport('excel')}
          style={{ opacity: exporting === 'excel' ? 0.6 : 1 }}
        >
          <div className="export-icon" style={{ color: '#217346' }}>&#128202;</div>
          <div className="export-name">Excel (.xlsx)</div>
          <div className="export-desc">
            Auto-filled DSR template with all extracted data
          </div>
          {exporting === 'excel' && <div className="spinner" style={{ marginTop: '0.5rem', width: '24px', height: '24px' }} />}
        </div>

        <div
          className="export-card"
          onClick={() => !exporting && handleExport('json')}
          style={{ opacity: exporting === 'json' ? 0.6 : 1 }}
        >
          <div className="export-icon" style={{ color: '#F7DF1E' }}>&#123;&#125;</div>
          <div className="export-name">JSON (.json)</div>
          <div className="export-desc">
            Structured JSON with all fields and metadata
          </div>
          {exporting === 'json' && <div className="spinner" style={{ marginTop: '0.5rem', width: '24px', height: '24px' }} />}
        </div>

        <div
          className="export-card"
          onClick={() => !exporting && handleExport('csv')}
          style={{ opacity: exporting === 'csv' ? 0.6 : 1 }}
        >
          <div className="export-icon" style={{ color: '#4285F4' }}>&#128196;</div>
          <div className="export-name">CSV (.csv)</div>
          <div className="export-desc">
            Flat CSV format for spreadsheet import
          </div>
          {exporting === 'csv' && <div className="spinner" style={{ marginTop: '0.5rem', width: '24px', height: '24px' }} />}
        </div>
      </div>

      {/* Summary */}
      <div style={{ marginTop: '1.5rem', padding: '1rem', background: 'var(--bg)', borderRadius: 'var(--radius)' }}>
        <h4 style={{ fontSize: '0.9rem', marginBottom: '0.5rem' }}>Export Summary</h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', fontSize: '0.85rem' }}>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Opening: </span>
            <strong>{record.opening_reading?.toLocaleString('en-IN')}</strong>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Closing: </span>
            <strong>{record.closing_reading?.toLocaleString('en-IN')}</strong>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Total Qty: </span>
            <strong>{record.total_qty?.toLocaleString('en-IN')}</strong>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Rate: </span>
            <strong>{record.rate?.toLocaleString('en-IN')}</strong>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Amount: </span>
            <strong>{record.amount?.toLocaleString('en-IN')}</strong>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>Balance: </span>
            <strong>{record.balance_cash?.toLocaleString('en-IN')}</strong>
          </div>
        </div>
      </div>
    </div>
  );
}
