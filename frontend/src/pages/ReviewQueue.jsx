import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { reviewQueue } from "../services/api";
import { formatDate, pct, statusClass, statusLabel } from "../utils/format";

export default function ReviewQueue() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    reviewQueue()
      .then(setRows)
      .catch(() => setError("Could not load the review queue."));
  }, []);

  return (
    <div>
      <h1 className="page-title">Doctor review queue</h1>
      <p className="lede">Cases flagged for specialist review, plus other pending reviews.</p>
      {error && <div className="banner error">{error}</div>}
      <div className="card">
        {rows.length === 0 ? (
          <div className="empty">No pending reviews.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Patient</th>
                <th>AI grade</th>
                <th>Confidence</th>
                <th>Quality</th>
                <th>Status</th>
                <th>Date</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.screening_id}>
                  <td>{r.patient_id}</td>
                  <td>{r.prediction?.predicted_grade ?? "—"} ({r.prediction?.grade_name || "—"})</td>
                  <td>{pct(r.prediction?.confidence)}</td>
                  <td>{r.quality?.score ?? "—"}</td>
                  <td><span className={statusClass(r.status)}>{statusLabel(r.status)}</span></td>
                  <td>{formatDate(r.created_at)}</td>
                  <td><Link to={`/screenings/${r.screening_id}`}>Review</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
