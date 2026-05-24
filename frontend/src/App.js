import React, { useState, useCallback } from 'react';
import { ToastContainer, toast } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';
import './styles/App.css';

import Upload from './components/Upload';
import ReviewVerify from './components/ReviewVerify';
import Export from './components/Export';
import History from './components/History';

const TABS = [
  { id: 'upload', label: 'Upload', icon: '&#128228;' },
  { id: 'review', label: 'Review & Verify', icon: '&#128270;' },
  { id: 'export', label: 'Export', icon: '&#128229;' },
  { id: 'history', label: 'History', icon: '&#128203;' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [currentRecord, setCurrentRecord] = useState(null);

  const showToast = useCallback((message, type = 'info') => {
    toast[type](message, {
      position: 'top-right',
      autoClose: 4000,
      hideProgressBar: false,
    });
  }, []);

  const handleProcessed = useCallback((record) => {
    setCurrentRecord(record);
    setActiveTab('review');
  }, []);

  const handleRecordUpdate = useCallback((record) => {
    setCurrentRecord(record);
  }, []);

  const handleSelectFromHistory = useCallback((record) => {
    setCurrentRecord(record);
    setActiveTab('review');
  }, []);

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div>
            <h1>Petrol Bunk DSR OCR Pipeline</h1>
            <div className="header-subtitle">
              From DSR Image &rarr; Structured Data &rarr; Excel Templates &rarr; Export
            </div>
          </div>
          <nav className="nav">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                className={`nav-btn ${activeTab === tab.id ? 'active' : ''}`}
                onClick={() => setActiveTab(tab.id)}
                dangerouslySetInnerHTML={{
                  __html: `${tab.icon} ${tab.label}`,
                }}
              />
            ))}
          </nav>
        </div>
      </header>

      <main className="main">
        {activeTab === 'upload' && (
          <Upload onProcessed={handleProcessed} onToast={showToast} />
        )}

        {activeTab === 'review' && (
          currentRecord ? (
            <ReviewVerify
              record={currentRecord}
              onUpdate={handleRecordUpdate}
              onToast={showToast}
            />
          ) : (
            <div className="card">
              <div className="empty-state">
                <div className="empty-state-icon">&#128270;</div>
                <h3>No Record Selected</h3>
                <p>Upload a DSR image or select one from history to review.</p>
                <div className="btn-group" style={{ justifyContent: 'center', marginTop: '1rem' }}>
                  <button className="btn btn-primary" onClick={() => setActiveTab('upload')}>
                    Upload DSR
                  </button>
                  <button className="btn btn-outline" onClick={() => setActiveTab('history')}>
                    View History
                  </button>
                </div>
              </div>
            </div>
          )
        )}

        {activeTab === 'export' && (
          <Export record={currentRecord} onToast={showToast} />
        )}

        {activeTab === 'history' && (
          <History
            onSelectRecord={handleSelectFromHistory}
            onToast={showToast}
          />
        )}
      </main>

      <ToastContainer />
    </div>
  );
}
