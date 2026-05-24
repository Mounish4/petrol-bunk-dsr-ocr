import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { uploadDSR, processDSR } from '../services/api';

const PIPELINE_STEPS = [
  'Image Input',
  'Pre-processing',
  'Layout Analysis',
  'Text Detection',
  'Text Recognition',
  'Intelligent Parsing',
  'Field Mapping',
  'Structured Output',
];

export default function Upload({ onProcessed, onToast }) {
  const [processing, setProcessing] = useState(false);
  const [currentStep, setCurrentStep] = useState(-1);
  const [selectedFile, setSelectedFile] = useState(null);
  const [useTrocr, setUseTrocr] = useState(true);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;

    const file = acceptedFiles[0];
    setSelectedFile(file);
    setProcessing(true);

    try {
      // Step 1: Upload
      setCurrentStep(0);
      onToast('Uploading DSR image...', 'info');
      const uploadResult = await uploadDSR(file);

      // Steps 2-7: Process
      for (let i = 1; i <= 6; i++) {
        setCurrentStep(i);
        await new Promise((r) => setTimeout(r, 300));
      }

      onToast('Running OCR pipeline...', 'info');
      const processResult = await processDSR(uploadResult.id, useTrocr);

      // Step 8: Done
      setCurrentStep(7);

      if (processResult.record.status === 'completed') {
        onToast('DSR processed successfully!', 'success');
        onProcessed(processResult.record);
      } else {
        onToast(`Processing status: ${processResult.record.status}`, 'warning');
        onProcessed(processResult.record);
      }
    } catch (error) {
      const message = error.response?.data?.detail || error.message || 'Processing failed';
      onToast(message, 'error');
    } finally {
      setProcessing(false);
      setCurrentStep(-1);
      setSelectedFile(null);
    }
  }, [useTrocr, onProcessed, onToast]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
      'application/pdf': ['.pdf'],
      'image/bmp': ['.bmp'],
      'image/tiff': ['.tiff', '.tif'],
    },
    multiple: false,
    disabled: processing,
  });

  if (processing) {
    return (
      <div className="card">
        <div className="processing">
          <div className="spinner" />
          <h3>Processing DSR Image</h3>
          <p style={{ color: 'var(--text-light)', marginTop: '0.5rem' }}>
            {selectedFile?.name}
          </p>
          <div className="processing-steps">
            {PIPELINE_STEPS.map((step, i) => (
              <span
                key={step}
                className={`step-badge ${
                  i < currentStep ? 'done' : i === currentStep ? 'active' : ''
                }`}
              >
                {i < currentStep ? '\u2713 ' : ''}{step}
              </span>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Upload DSR Sheet</span>
        <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.85rem' }}>
          <input
            type="checkbox"
            checked={useTrocr}
            onChange={(e) => setUseTrocr(e.target.checked)}
          />
          Enable TrOCR (handwritten text)
        </label>
      </div>

      <div
        {...getRootProps()}
        className={`upload-zone ${isDragActive ? 'drag-active' : ''}`}
      >
        <input {...getInputProps()} />
        <div className="upload-icon">&#128196;</div>
        <div className="upload-text">
          {isDragActive
            ? 'Drop the DSR image here...'
            : 'Drag & drop a DSR image, or click to browse'}
        </div>
        <div className="upload-subtext">
          Supports printed and handwritten DSR sheets
        </div>
        <div className="upload-formats">
          <span className="format-badge">JPG</span>
          <span className="format-badge">PNG</span>
          <span className="format-badge">PDF</span>
          <span className="format-badge">BMP</span>
          <span className="format-badge">TIFF</span>
        </div>
      </div>
    </div>
  );
}
