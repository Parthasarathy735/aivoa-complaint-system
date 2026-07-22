const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export const api = {
  listComplaints: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/complaints${qs ? `?${qs}` : ''}`);
  },
  getComplaint: (id) => request(`/api/complaints/${id}`),
  createComplaint: (payload) =>
    request('/api/complaints', { method: 'POST', body: JSON.stringify(payload) }),
  uploadComplaint: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/api/complaints/upload', { method: 'POST', body: formData });
  },
  updateComplaint: (id, payload) =>
    request(`/api/complaints/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  analyzeComplaint: (id) => request(`/api/complaints/${id}/analyze`, { method: 'POST' }),
  deleteComplaint: (id) => request(`/api/complaints/${id}`, { method: 'DELETE' }),
};
