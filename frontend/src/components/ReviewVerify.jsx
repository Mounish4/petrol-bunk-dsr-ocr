import React, { useState, useMemo } from 'react';
import { reviewRecord } from '../services/api';

const DISPLAY_FIELDS = [
  { key: 'shift', label: 'Shift', type: 'text' },
  { key: 'pump_no', label: 'Pump No', type: 'text' },
  { key: 'cashier', label: 'Cashier', type: 'text' },
  { key: 'ms', label: 'MS (Motor Spirit)', type: 'text' },
  { key: 'opening_reading', label: 'Opening Reading', type: 'number' },
  { key: 'closing_reading', label: 'Closing Reading', type: 'number' },
  { key: 'total_qty', label: 'Total Qty', type: 'number' },
  { key: 'rate', label: 'Rate', type: 'number' },
  { key: 'amount', label: 'Amount', type: 'number' },
  { key: 'testing_litres', label: 'Testing Litres', type: 'number' },
  { key: 'testing_amount', label: 'Testing Amount', type: 'number' },
  { key: 'expenditure', label: 'Expenditure', type: 'number' },
  { key: 'lubes', label: 'Lubes', type: 'number' },
  { key: 'closing_cash', label: 'Closing Cash', type: 'number' },
  { key: 'shortage', label: 'Shortage', type: 'number' },
  { key: 'balance_cash', label: 'Balance Cash', type: 'number' },
];

const NESTED_FIELDS = [
  { key: 'cash_paid.amount', label: 'Cash Paid - Amount', parent: 'cash_paid', child: 'amount', type: 'number' },
  { key: 'cash_paid.total', label: 'Cash Paid - Total', parent: 'cash_paid', child: 'total', type: 'number' },
  { key: 'cash_paid.collected_by', label: 'Collected By', parent: 'cash_paid', child: 'collected_by', type: 'text' },
  { key: 'card_and_upi.total', label: 'Card & UPI Total', parent: 'card_and_upi', child: 'total', type: 'number' },
  { key: 'indent.total', label: 'Indent Total', parent: 'indent', child: 'total', type: 'number' },
];

export default function ReviewVerify({ record, onUpdate, onToast }) {
  const [editing, setEditing] = useState(false);
  const [corrections, setCorrections] = useState({});
  const [showRaw, setShowRaw] = useState(false);

  const confidenceMap = useMemo(() => {
    const map = {};
    if (record.extracted_fields) {
      record.extracted_fields.forEach((f) => {
        map[f.label] = f.confidence;
      });
    }
    return map;
  }, [record]);

  const getFieldValue = (key) => {
    if (corrections[key] !== undefined) return corrections[key];
    return record[key];
  };

  const getNestedValue = (parent, child) => {
    const nestedKey = `${parent}.${child}`;
    if (corrections[nestedKey] !== undefined) return corrections[nestedKey];
    return record[parent]?.[child] ?? '';
  };

  const handleChange = (key, value, type) => {
    const parsed = type === 'number' ? (value === '' ? 0 : parseFloat(value)) : value;
    setCorrections((prev) => ({ ...prev, [key]: parsed }));
  };

  const handleSave = async (approve = false) => {
    try {
      const flatCorrections = {};

      Object.entries(corrections).forEach(([key, value]) => {
        if (key.includes('.')) {
          const [parent, child] = key.split('.');
          if (!flatCorrections[parent]) {
            flatCorrections[parent] = { ...record[parent] };
          }
          flatCorrections[parent][child] = value;
        } else {
          flatCorrections[key] = value;
        }
      });

      const updated = await reviewRecord(record.id, flatCorrections, approve);
      onUpdate(updated);
      setCorrections({});
      setEditing(false);
      onToast(
        approve ? 'DSR approved and saved!' : 'Corrections saved!',
        'success'
      );
    } catch (error) {
      onToast('Failed to save: ' + (error.response?.data?.detail || error.message), 'error');
    }
  };

  const getConfidenceClass = (confidence) => {
    if (confidence >= 0.8) return 'confidence-high';
    if (confidence >= 0.5) return 'confidence-medium';
    return 'confidence-low';
  };

  return (
    <div>
      <div className="card">
        <div className="card-header">
          <span className="card-title">
            Review & Verify - {record.filename}
          </span>
          <div className="btn-group">
            {!editing ? (
              <>
                <button className="btn btn-outline" onClick={() => setEditing(true)}>
                  Edit Values
                </button>
                <button className="btn btn-success" onClick={() => handleSave(true)}>
                  Approve & Export
                </button>
              </>
            ) : (
              <>
                <button
                  className="btn btn-outline"
                  onClick={() => { setEditing(false); setCorrections({}); }}
                >
                  Cancel
                </button>
                <button className="btn btn-primary" onClick={() => handleSave(false)}>
                  Save Corrections
                </button>
                <button className="btn btn-success" onClick={() => handleSave(true)}>
                  Approve
                </button>
              </>
            )}
          </div>
        </div>

        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
          <span className={`status-badge status-${record.status}`}>
            {record.status}
          </span>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-light)' }}>
            {new Date(record.processed_at).toLocaleString()}
          </span>
        </div>

        <div className="results-grid">
          <div>
            <h4 style={{ marginBottom: '0.5rem', color: 'var(--primary)' }}>Core Fields</h4>
            {DISPLAY_FIELDS.map(({ key, label, type }) => (
              <div key={key} className="field-item">
                <div>
                  <div className="field-label">{label}</div>
                  {confidenceMap[key] !== undefined && (
                    <div className="confidence-bar" style={{ width: '80px' }}>
                      <div
                        className={`confidence-fill ${getConfidenceClass(confidenceMap[key])}`}
                        style={{ width: `${confidenceMap[key] * 100}%` }}
                      />
                    </div>
                  )}
                </div>
                {editing ? (
                  <input
                    type={type}
                    className="field-input"
                    value={getFieldValue(key)}
                    onChange={(e) => handleChange(key, e.target.value, type)}
                  />
                ) : (
                  <span className="field-value">
                    {type === 'number' && typeof record[key] === 'number'
                      ? record[key].toLocaleString('en-IN', { minimumFractionDigits: 2 })
                      : record[key] || '-'}
                  </span>
                )}
              </div>
            ))}
          </div>

          <div>
            <h4 style={{ marginBottom: '0.5rem', color: 'var(--primary)' }}>Additional Fields</h4>
            {NESTED_FIELDS.map(({ key, label, parent, child, type }) => (
              <div key={key} className="field-item">
                <div className="field-label">{label}</div>
                {editing ? (
                  <input
                    type={type}
                    className="field-input"
                    value={getNestedValue(parent, child)}
                    onChange={(e) => handleChange(key, e.target.value, type)}
                  />
                ) : (
                  <span className="field-value">
                    {type === 'number' && typeof record[parent]?.[child] === 'number'
                      ? record[parent][child].toLocaleString('en-IN', { minimumFractionDigits: 2 })
                      : record[parent]?.[child] || '-'}
                  </span>
                )}
              </div>
            ))}

            {record.hsd && (
              <>
                <h4 style={{ marginTop: '1rem', marginBottom: '0.5rem', color: 'var(--primary)' }}>
                  HSD (Diesel)
                </h4>
                {Object.entries(record.hsd).map(([key, value]) => (
                  <div key={key} className="field-item">
                    <div className="field-label">{key.replace(/_/g, ' ')}</div>
                    <span className="field-value">
                      {typeof value === 'number'
                        ? value.toLocaleString('en-IN', { minimumFractionDigits: 2 })
                        : value || '-'}
                    </span>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      </div>

      {/* Raw OCR Text */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">Raw OCR Output</span>
          <button className="btn btn-outline" onClick={() => setShowRaw(!showRaw)}>
            {showRaw ? 'Hide' : 'Show'} Raw Text
          </button>
        </div>
        {showRaw && (
          <div className="raw-text-box">
            {record.raw_text || 'No raw text available'}
          </div>
        )}
      </div>
    </div>
  );
}
