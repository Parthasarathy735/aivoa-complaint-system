import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { fetchComplaints } from '../store/complaintsSlice';
import Badge from './Badge';

export default function ComplaintList() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { items, status } = useSelector((s) => s.complaints);

  useEffect(() => {
    dispatch(fetchComplaints());
  }, [dispatch]);

  return (
    <div>
      <div className="page-header">
        <h2>Complaints</h2>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-secondary" onClick={() => navigate('/upload')}>
            Upload Document
          </button>
          <button className="btn btn-primary" onClick={() => navigate('/new')}>
            + New Complaint
          </button>
        </div>
      </div>

      {status === 'loading' && <p className="spinner-text">Loading complaints…</p>}

      {status === 'succeeded' && items.length === 0 && (
        <div className="empty-state">No complaints yet. Create one to get started.</div>
      )}

      {items.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Complaint #</th>
              <th>Product</th>
              <th>Batch</th>
              <th>Status</th>
              <th>Risk</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {items.map((c) => (
              <tr key={c.id} className="clickable" onClick={() => navigate(`/complaints/${c.id}`)}>
                <td>{c.complaint_number}</td>
                <td>{c.product_name || '—'}</td>
                <td>{c.batch_number || '—'}</td>
                <td>{c.status}</td>
                <td><Badge value={c.risk_level} /></td>
                <td>{new Date(c.date_of_complaint).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
