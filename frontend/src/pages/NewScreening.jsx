import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { analyzeScreening, createPatient, listPatients, uploadScreening } from "../services/api";

export default function NewScreening() {
  const [patients, setPatients] = useState([]);
  const [patientId, setPatientId] = useState("");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [newName, setNewName] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    listPatients()
      .then((rows) => {
        setPatients(rows);
        if (rows[0]) setPatientId(rows[0].patient_id);
      })
      .catch(() => setError("Could not load patients."));
  }, []);

  const onFile = (e) => {
    const f = e.target.files?.[0];
    setFile(f || null);
    setPreview(f ? URL.createObjectURL(f) : "");
  };

  const quickRegister = async () => {
    if (!newName.trim()) return;
    const p = await createPatient({ name: newName.trim(), age: 50, gender: "unspecified" });
    setPatients([p, ...patients]);
    setPatientId(p.patient_id);
    setNewName("");
  };

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!patientId || !file) {
      setError("Select a patient and a retinal image.");
      return;
    }
    setBusy(true);
    try {
      const uploaded = await uploadScreening(patientId, file);
      const analyzed = await analyzeScreening(uploaded.screening_id);
      navigate(`/screenings/${analyzed.screening_id}`);
    } catch (err) {
      setError(err.response?.data?.detail || "Screening failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1 className="page-title">New screening</h1>
      <p className="lede">Upload a fundus image. Poor-quality images are rejected before AI screening.</p>
      {error && <div className="banner error">{typeof error === "string" ? error : JSON.stringify(error)}</div>}
      <form className="grid-2" onSubmit={submit}>
        <div className="card">
          <div className="field">
            <label>Patient</label>
            <select value={patientId} onChange={(e) => setPatientId(e.target.value)}>
              {patients.length === 0 && <option value="">No patients — register one</option>}
              {patients.map((p) => (
                <option key={p.patient_id} value={p.patient_id}>
                  {p.name} ({p.patient_id})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Quick register</label>
            <div style={{ display: "flex", gap: 8 }}>
              <input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Patient name" />
              <button type="button" className="btn secondary" onClick={quickRegister}>
                Add
              </button>
            </div>
          </div>
          <div className="field">
            <label>Retinal / fundus image (JPG or PNG)</label>
            <input type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" onChange={onFile} />
          </div>
          <button className="btn" disabled={busy}>{busy ? "Running quality check and screening…" : "Submit screening"}</button>
        </div>
        <div className="card">
          <h2>Preview</h2>
          {preview ? <img className="preview" src={preview} alt="Selected retinal image preview" /> : <div className="empty">No image selected.</div>}
        </div>
      </form>
    </div>
  );
}
