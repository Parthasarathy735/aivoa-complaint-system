import React from 'react';

export default function Badge({ value }) {
  const level = value || 'UNCLASSIFIED';
  return <span className={`badge badge-${level}`}>{level}</span>;
}
