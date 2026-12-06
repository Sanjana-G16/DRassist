import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend } from "chart.js";
import { Line } from "react-chartjs-2";
import { getPatient, patientHistory } from "../services/api";
import { formatDate, pct, statusClass, statusLabel } from "../utils/format";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

export default function PatientDetails() {
  const { patientId } = useParams();
  const [patient, setPatient] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getPatient(patientId), patientHistory(patientId)])
      .then(([p, h]) => {
        setPatient(p);
        setHistory(h.history || []);
      })
      .catch(() => setError("Could not load patient history."));
  }, [patientId]);

  if (error) return <div className="banner error">{error}</div>;
  if (!patient) return <p>Loading patient…</p>;

  const labels = history.map((h) => new Date(h.created_at).toLocaleDateString());
  const chartData = {
    labels,
    datasets: [
      {
        label: "AI screening grade",
        data: history.map((h) => (h.predicted_grade == null ? null : h.predicted_grade)),
        borderColor: "#1b6b7a",
        backgroundColor: "#1b6b7a",
        spanGaps: true,
      },
      {
        label: "Doctor-reviewed grade",
        data: history.map((h) => (h.doctor_reviewed_grade == null ? null : h.doctor_reviewed_grade)),
        borderColor: "#c47b2b",
        backgroundColor: "#c47b2b",
        spanGaps: true,
      },
    ],
  };

  return (
    <div>
      <h1 className="page-title">{patient.name}</h1>
      <p className="lede">
        {patient.age} years · {patient.gender} · {patient.location || "Location not recorded"} · ID {patient.patient_id}
      </p>
      <div className="card" style={{ marginBottom: 16 }}>
        <h2>Progress (DR grade 0–4)</h2>
        {history.length === 0 ? (
          <div className="empty">No screening history yet.</div>
        ) : (
          <Line
            data={chartData}
            options={{
              scales: {
                y: { min: 0, max: 4, ticks: { stepSize: 1 } },
              },
              plugins: { legend: { position: "bottom" } },
            }}
          />
        )}
      </div>
      <div className="card">
        <h2>Screening history</h2>
        {history.length === 0 ? (
          <div className="empty">No visits recorded.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>AI grade</th>
                <th>Confidence</th>
                <th>Doctor grade</th>
                <th>Review</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.screening_id}>
                  <td>{formatDate(h.created_at)}</td>
                  <td>{h.predicted_grade ?? "—"}</td>
                  <td>{pct(h.confidence)}</td>
                  <td>{h.doctor_reviewed_grade ?? "—"}</td>
                  <td>{h.doctor_review_status}</td>
                  <td><span className={statusClass(h.status)}>{statusLabel(h.status)}</span></td>
                  <td><Link to={`/screenings/${h.screening_id}`}>Details</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
