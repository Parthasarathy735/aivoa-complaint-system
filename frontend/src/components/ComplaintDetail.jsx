import React, { useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { fetchComplaintById, analyzeComplaint, clearCurrent } from '../store/complaintsSlice';
import Badge from './Badge';

export default function ComplaintDetail() {
  const { id } = useParams();
  const dispatch = useDispatch();
  const { current, analyzeStatus } = useSelector((s) => s.complaints);

  useEffect(() => {
    dispatch(fetchComplaintById(id));
    return () => dispatch(clearCurrent());
  }, [dispatch, id]);

  if (!current) return <p className="spinner-text">Loading complaint…</p>;

  const a = current.analysis;

  return (
    <div>
      <div className="page-header">
        <h2>{current.complaint_number}</h2>
        <button
          className="btn btn-primary"
          onClick={() => dispatch(analyzeComplaint(current.id))}
          disabled={analyzeStatus === 'loading'}
        >
          {analyzeStatus === 'loading' ? 'Running AI Analysis…' : 'Run AI Analysis'}
        </button>
      </div>

      <div className="two-col">
        {/* LEFT: complaint details */}
        <div>
          <div className="card">
            <h4 style={{ marginTop: 0 }}>Complaint Details</h4>
            <p><strong>Status:</strong> {current.status} &nbsp; | &nbsp;
               <strong>Risk:</strong> <Badge value={current.risk_level} /></p>
            <p><strong>Customer:</strong> {current.customer_name || '—'} ({current.customer_contact || '—'})</p>
            <p><strong>Product:</strong> {current.product_name || '—'} ({current.product_type || '—'})</p>
            <p><strong>Batch:</strong> {current.batch_number || '—'}</p>
            <p><strong>Description:</strong> {current.description || '—'}</p>
          </div>

          <div className="card">
            <h4 style={{ marginTop: 0 }}>Raw Source Text</h4>
            <p style={{ whiteSpace: 'pre-wrap', fontSize: 14, color: 'var(--color-text-muted)' }}>
              {current.raw_text}
            </p>
          </div>
        </div>

        {/* RIGHT: AI insights panel */}
        <div>
          <div className="card">
            <h4 style={{ marginTop: 0 }}>AI Insights</h4>
            {!a && <p style={{ color: 'var(--color-text-muted)', fontSize: 14 }}>
              Run AI Analysis to see completeness, duplicate detection, risk classification,
              root cause suggestions, CAPA recommendations, and a summary.
            </p>}

            {a && (
              <>
                <div className="ai-section">
                  <h4>Completeness Checker</h4>
                  {a.is_complete ? (
                    <p style={{ color: 'var(--color-minor)', fontSize: 14 }}>✓ All mandatory fields present</p>
                  ) : (
                    <>
                      <p style={{ color: 'var(--color-major)', fontSize: 14 }}>⚠ Missing fields:</p>
                      <div className="tag-row">
                        {a.missing_fields.map((f) => <span key={f} className="tag">{f}</span>)}
                      </div>
                    </>
                  )}
                </div>

                <div className="ai-section">
                  <h4>Duplicate Detection</h4>
                  {a.duplicate_of ? (
                    <p style={{ fontSize: 14 }}>
                      Possible duplicate of complaint <code>{a.duplicate_of}</code> ({a.duplicate_score}% similarity)
                    </p>
                  ) : (
                    <p style={{ fontSize: 14, color: 'var(--color-text-muted)' }}>
                      No likely duplicate found (best match: {a.duplicate_score ?? 0}%)
                    </p>
                  )}
                </div>

                <div className="ai-section">
                  <h4>Risk Classification</h4>
                  <Badge value={a.risk_level} />
                  <p style={{ fontSize: 14, marginTop: 8 }}>{a.risk_rationale}</p>
                </div>

                <div className="ai-section">
                  <h4>Root Cause Suggestions</h4>
                  <ul>{a.root_cause_suggestions.map((r, i) => <li key={i}>{r}</li>)}</ul>
                </div>

                <div className="ai-section">
                  <h4>CAPA Recommendations</h4>
                  <ul>{a.capa_suggestions.map((c, i) => <li key={i}>{c}</li>)}</ul>
                </div>

                <div className="ai-section">
                  <h4>Complaint Summary</h4>
                  <p style={{ fontSize: 14 }}>{a.summary}</p>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
