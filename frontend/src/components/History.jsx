import React, { useState, useEffect, useCallback } from 'react';
import { getHistory, deleteRecord } from '../services/api';

export default function History({ onSelectRecord, onToast }) {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [perPage] = useState(20);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(false);

  const fetchRecords = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getHistory(page, perPage, search, statusFilter);
      setRecords(data.records);
      setTotal(data.total);
    } catch (error) {
      onToast('Failed to load history', 'error');
    } finally {
      setLoading(false);
    }
  }, [page, perPage, search, statusFilter, onToast]);

  useEffect(() => {
    fetchRecords();
  }, [fetchRecords]);

  const handleDelete = async (recordId) => {
    if (!window.confirm('Delete this record?')) return;
    try {
      await deleteRecord(recordId);
      onToast('Record deleted', 'success');
      fetchRecords();
    } catch (error) {
      onToast('Failed to delete record', 'error');
    }
  };

  const totalPages = Math.ceil(total / perPage);

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Processing History</span>
        <span style={{ fontSize: '0.85rem', color: 'var(--text-light)' }}>
          {total} records
        </span>
      </div>

      <div className="history-controls">
        <input
          type="text"
          className="search-input"
          placeholder="Search by filename, cashier, pump..."
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1); }}
        />
        <select
          className="filter-select"
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
        >
          <option value="">All Status</option>
          <option value="completed">Completed</option>
          <option value="reviewed">Reviewed</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <button className="btn btn-outline" onClick={fetchRecords}>
          Refresh
        </button>
      </div>

      {loading ? (
        <div className="processing">
          <div className="spinner" />
          <p>Loading records...</p>
        </div>
      ) : records.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">&#128203;</div>
          <h3>No Records Found</h3>
          <p>Upload and process DSR images to see them here.</p>
        </div>
      ) : (
        <>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Status</th>
                  <th>Cashier</th>
                  <th>Shift</th>
                  <th>Amount</th>
                  <th>Balance</th>
                  <th>Processed</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td style={{ fontWeight: 500 }}>
                      {record.filename || 'Untitled'}
                    </td>
                    <td>
                      <span className={`status-badge status-${record.status}`}>
                        {record.status}
                      </span>
                    </td>
                    <td>{record.cashier || '-'}</td>
                    <td>{record.shift || '-'}</td>
                    <td>
                      {record.amount
                        ? record.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })
                        : '-'}
                    </td>
                    <td>
                      {record.balance_cash
                        ? record.balance_cash.toLocaleString('en-IN', { minimumFractionDigits: 2 })
                        : '-'}
                    </td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-light)' }}>
                      {new Date(record.processed_at).toLocaleDateString()}
                    </td>
                    <td>
                      <div className="btn-group">
                        <button
                          className="btn btn-outline"
                          style={{ padding: '0.3rem 0.6rem', fontSize: '0.75rem' }}
                          onClick={() => onSelectRecord(record)}
                        >
                          View
                        </button>
                        <button
                          className="btn btn-danger"
                          style={{ padding: '0.3rem 0.6rem', fontSize: '0.75rem' }}
                          onClick={() => handleDelete(record.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <div className="pagination">
              <button
                className="page-btn"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </button>
              {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
                const pageNum = i + 1;
                return (
                  <button
                    key={pageNum}
                    className={`page-btn ${page === pageNum ? 'active' : ''}`}
                    onClick={() => setPage(pageNum)}
                  >
                    {pageNum}
                  </button>
                );
              })}
              <button
                className="page-btn"
                disabled={page === totalPages}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
