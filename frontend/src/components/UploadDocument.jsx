import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { uploadComplaint, analyzeComplaint } from '../store/complaintsSlice';

export default function UploadDocument() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    try {
      const created = await dispatch(uploadComplaint(file)).unwrap();
      await dispatch(analyzeComplaint(created.id));
      navigate(`/complaints/${created.id}`);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header"><h2>Upload Complaint Document</h2></div>
      <form className="card" onSubmit={handleSubmit}>
        <div className="form-group">
          <label>PDF, image, or text file (email printout, scanned form, etc.)</label>
          <input type="file" accept=".pdf,.txt,image/*" onChange={(e) => setFile(e.target.files[0])} required />
        </div>
        <p style={{ fontSize: 13, color: 'var(--color-text-muted)' }}>
          Text is extracted automatically (PDF via text extraction, plain text as-is).
          Production-grade OCR for images is out of scope for this demo.
        </p>
        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? 'Uploading & analyzing…' : 'Upload & Analyze'}
        </button>
      </form>
    </div>
  );
}
