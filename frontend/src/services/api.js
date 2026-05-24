import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 120000, // 2 min for OCR processing
});

export const uploadDSR = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/api/upload/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const uploadBatch = async (files) => {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  const response = await api.post('/api/upload/batch', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const processDSR = async (fileId, useTrocr = true) => {
  const response = await api.post(`/api/process/${fileId}?use_trocr=${useTrocr}`);
  return response.data;
};

export const getRecord = async (recordId) => {
  const response = await api.get(`/api/history/${recordId}`);
  return response.data;
};

export const reviewRecord = async (recordId, corrections, approved = false) => {
  const response = await api.post('/api/process/review', {
    record_id: recordId,
    corrections,
    approved,
  });
  return response.data;
};

export const exportRecords = async (recordIds, format = 'excel') => {
  const response = await api.post('/api/export/', {
    record_ids: recordIds,
    format,
  }, {
    responseType: 'blob',
  });
  return response;
};

export const exportSingle = async (recordId, format = 'excel') => {
  const response = await api.get(`/api/export/${recordId}/${format}`, {
    responseType: 'blob',
  });
  return response;
};

export const getHistory = async (page = 1, perPage = 20, search = '', status = '') => {
  const params = new URLSearchParams({ page, per_page: perPage });
  if (search) params.append('search', search);
  if (status) params.append('status', status);
  const response = await api.get(`/api/history/?${params}`);
  return response.data;
};

export const deleteRecord = async (recordId) => {
  const response = await api.delete(`/api/history/${recordId}`);
  return response.data;
};

export const getAuditLog = async (recordId, limit = 50) => {
  const response = await api.get(`/api/history/${recordId}/audit?limit=${limit}`);
  return response.data;
};

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
