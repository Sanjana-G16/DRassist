import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createPatient, listPatients } from "../services/api";

const empty = {
  name: "",
  age: 50,
  gender: "unspecified",
  phone: "",
  location: "",
  diabetes_type: "type 2",
  diabetes_duration_years: 5,
  notes: "",
};

export default function Patients() {
  const [rows, setRows] = useState([]);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");

  const refresh = () => listPatients().then(setRows).catch(() => setError("Could not load patients."));

  useEffect(() => {
    refresh();
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setOk("");
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        diabetes_duration_years: form.diabetes_duration_years === "" ? null : Number(form.diabetes_duration_years),
        phone: form.phone || null,
        location: form.location || null,
        notes: form.notes || null,
      };
      await createPatient(payload);
      setForm(empty);
      setOk("Patient registered.");
      refresh();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not register patient.");
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div>
      <h1 className="page-title">Patients</h1>
      <p className="lede">Register community patients and open their screening history.</p>
      {error && <div className="banner error">{typeof error === "string" ? error : JSON.stringify(error)}</div>}
      {ok && <div className="banner success">{ok}</div>}
      <div className="grid-2">
        <form className="card" onSubmit={submit}>
          <h2>Register patient</h2>
          <div className="field"><label>Name</label><input required value={form.name} onChange={set("name")} /></div>
          <div className="field"><label>Age</label><input type="number" min="0" required value={form.age} onChange={set("age")} /></div>
          <div className="field">
            <label>Gender</label>
            <select value={form.gender} onChange={set("gender")}>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="unspecified">Unspecified</option>
            </select>
          </div>
          <div className="field"><label>Phone (optional)</label><input value={form.phone} onChange={set("phone")} /></div>
          <div className="field"><label>Location (optional)</label><input value={form.location} onChange={set("location")} /></div>
          <div className="field"><label>Diabetes type</label><input value={form.diabetes_type} onChange={set("diabetes_type")} /></div>
          <div className="field"><label>Duration (years)</label><input type="number" min="0" value={form.diabetes_duration_years} onChange={set("diabetes_duration_years")} /></div>
          <div className="field"><label>Notes</label><textarea rows="3" value={form.notes} onChange={set("notes")} /></div>
          <button className="btn">Save patient</button>
        </form>
        <div className="card">
          <h2>All patients</h2>
          {rows.length === 0 ? (
            <div className="empty">No patients yet.</div>
          ) : (
            <table>
              <thead><tr><th>Name</th><th>Age</th><th>Location</th><th></th></tr></thead>
              <tbody>
                {rows.map((p) => (
                  <tr key={p.patient_id}>
                    <td>{p.name}</td>
                    <td>{p.age}</td>
                    <td>{p.location || "—"}</td>
                    <td><Link to={`/patients/${p.patient_id}`}>Open</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
