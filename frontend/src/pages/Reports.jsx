import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listScreenings, reportUrl } from "../services/api";
import { formatDate, statusClass, statusLabel } from "../utils/format";

export default function Reports() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    listScreenings()
      .then(setRows)
      .catch(() => setError("Could not load screenings."));
  }, []);

  return (
    <div>
      <h1 className="page-title">Reports</h1>
      <p className="lede">Download PDF screening reports generated with ReportLab.</p>
      {error && <div className="banner error">{error}</div>}
      <div className="card">
        {rows.length === 0 ? <div className="empty">No reports yet.</div> : (
          <table>
            <thead>
              <tr>
                <th>Screening</th>
                <th>Patient</th>
                <th>Status</th>
                <th>Date</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.screening_id}>
                  <td><Link to={`/screenings/${r.screening_id}`}>{r.screening_id}</Link></td>
                  <td>{r.patient_id}</td>
                  <td><span className={statusClass(r.status)}>{statusLabel(r.status)}</span></td>
                  <td>{formatDate(r.created_at)}</td>
                  <td><a href={reportUrl(r.screening_id)}>PDF</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
