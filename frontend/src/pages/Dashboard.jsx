import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { health, listScreenings, stats } from "../services/api";
import { formatDate, statusClass, statusLabel } from "../utils/format";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [recent, setRecent] = useState([]);
  const [sys, setSys] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([stats(), listScreenings(), health()])
      .then(([s, screenings, h]) => {
        setData(s);
        setRecent(screenings.slice(0, 8));
        setSys(h);
      })
      .catch(() => setError("Could not load dashboard statistics from the backend."));
  }, []);

  if (error) return <div className="banner error">{error}</div>;
  if (!data) return <p>Loading dashboard…</p>;

  return (
    <div>
      <h1 className="page-title">Dashboard</h1>
      <p className="lede">Live counts from MongoDB. Screening results are decision support, not a diagnosis.</p>
      <div className="grid-4">
        <div className="card stat"><h3>Total patients</h3><p>{data.total_patients}</p></div>
        <div className="card stat"><h3>Total screenings</h3><p>{data.total_screenings}</p></div>
        <div className="card stat"><h3>Pending doctor reviews</h3><p>{data.pending_doctor_reviews}</p></div>
        <div className="card stat"><h3>Quality rejected</h3><p>{data.quality_rejected}</p></div>
      </div>
      {sys && (
        <p className="disclaimer">
          API {sys.status} · MongoDB {sys.mongodb ? "connected" : "offline"} · Model {sys.model_loaded ? "loaded" : "not loaded"}
        </p>
      )}
      <div className="card" style={{ marginTop: 20 }}>
        <h2>Recent screenings</h2>
        {recent.length === 0 ? (
          <div className="empty">No screenings yet. Start a new screening from the sidebar.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Screening</th>
                <th>Patient</th>
                <th>Status</th>
                <th>AI grade</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((row) => (
                <tr key={row.screening_id}>
                  <td><Link to={`/screenings/${row.screening_id}`}>{row.screening_id}</Link></td>
                  <td><Link to={`/patients/${row.patient_id}`}>{row.patient_id}</Link></td>
                  <td><span className={statusClass(row.status)}>{statusLabel(row.status)}</span></td>
                  <td>{row.prediction?.predicted_grade ?? "—"}</td>
                  <td>{formatDate(row.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
