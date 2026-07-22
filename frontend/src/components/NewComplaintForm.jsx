import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { createComplaint, analyzeComplaint } from '../store/complaintsSlice';

export default function NewComplaintForm() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [rawText, setRawText] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!rawText.trim()) return;
    setSubmitting(true);
    try {
      const created = await dispatch(createComplaint({ raw_text: rawText, source_channel: 'MANUAL' })).unwrap();
      // Kick off AI analysis right away so the reviewer lands on a populated detail page.
      await dispatch(analyzeComplaint(created.id));
      navigate(`/complaints/${created.id}`);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header"><h2>New Complaint</h2></div>
      <form className="card" onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Complaint text (paste email, call transcript, or manual entry)</label>
          <textarea
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="e.g. Customer reports discoloration in batch B-2245 of Amoxicillin 500mg capsules..."
            required
          />
        </div>
        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? 'Submitting & running AI analysis…' : 'Submit Complaint'}
        </button>
      </form>
    </div>
  );
}
