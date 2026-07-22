import React from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import ComplaintList from './components/ComplaintList';
import ComplaintDetail from './components/ComplaintDetail';
import NewComplaintForm from './components/NewComplaintForm';
import UploadDocument from './components/UploadDocument';

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <aside className="sidebar">
          <h1>AIVOA</h1>
          <p className="subtitle">Complaint Management System</p>
          <NavLink className="nav-link" to="/" end>Complaints</NavLink>
          <NavLink className="nav-link" to="/new">New Complaint</NavLink>
          <NavLink className="nav-link" to="/upload">Upload Document</NavLink>
        </aside>
        <main className="main-content">
          <Routes>
            <Route path="/" element={<ComplaintList />} />
            <Route path="/new" element={<NewComplaintForm />} />
            <Route path="/upload" element={<UploadDocument />} />
            <Route path="/complaints/:id" element={<ComplaintDetail />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
