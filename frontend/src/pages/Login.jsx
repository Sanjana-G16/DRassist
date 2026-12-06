import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  listDistricts,
  listStates,
  listTaluks,
  login,
  register,
  setAuth,
} from "../services/api";

function EyeIcon({ visible }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
      {!visible && <path d="m3 3 18 18" />}
    </svg>
  );
}

export default function Login() {
  const [mode, setMode] = useState("landing");
  const [workerId, setWorkerId] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [states, setStates] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [taluks, setTaluks] = useState([]);
  const [taluksLoaded, setTaluksLoaded] = useState(false);
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");
  const [talukId, setTalukId] = useState("");
  const [showLoginPassword, setShowLoginPassword] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (mode === "signup") listStates().then(setStates).catch(() => setError("Unable to load states."));
  }, [mode]);

  useEffect(() => {
    let active = true;
    setDistricts([]);
    if (stateId) {
      listDistricts(stateId)
        .then((items) => { if (active) setDistricts(items); })
        .catch(() => { if (active) setError("Unable to load districts."); });
    }
    return () => { active = false; };
  }, [stateId]);

  useEffect(() => {
    let active = true;
    setTaluks([]);
    setTaluksLoaded(false);
    if (districtId) {
      listTaluks(districtId)
        .then((items) => {
          if (active) {
            setTaluks(items);
            setTaluksLoaded(true);
          }
        })
        .catch(() => { if (active) setError("Unable to load taluks."); });
    }
    return () => { active = false; };
  }, [districtId]);

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const user = await login(workerId, password);
      setAuth(user);
      navigate(user.role === "doctor" ? "/reviews" : "/");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to sign in. Is the API running?");
    } finally {
      setLoading(false);
    }
  };

  const onRegister = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    if (!/^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$/.test(workerId) || workerId.length < 6 || workerId.length > 20) {
      setError("Healthcare Worker ID must be 6-20 letters or numbers, with hyphens allowed and no spaces.");
      return;
    }
    if (password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      await register({
        state_id: stateId,
        district_id: districtId,
        taluk_id: talukId || null,
        healthcare_worker_id: workerId,
        password,
        confirm_password: confirmPassword,
      });
      setSuccess("Account created successfully. Please log in.");
      setPassword("");
      setConfirmPassword("");
      setMode("login");
    } catch (err) {
      const detail = err.response?.data?.detail;
      const validationMessage = Array.isArray(detail)
        ? detail.find((item) => typeof item?.msg === "string")?.msg
        : null;
      setError(
        (typeof detail === "string" && detail) ||
          validationMessage ||
          "Unable to create account.",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-wrap">
      <div className="card login-card">
        <h1 className="page-title">DRassist</h1>
        <p className="lede">AI-assisted Diabetic Retinopathy Screening for Authorized Healthcare Centres</p>
        {mode === "landing" && (
          <div className="grid-2">
            <button className="btn" onClick={() => setMode("login")}>Login</button>
            <button className="btn secondary" onClick={() => setMode("signup")}>Sign Up</button>
          </div>
        )}
        {mode === "login" && (
          <form onSubmit={onSubmit}>
            <div className="field">
              <label>Healthcare Worker ID</label>
              <input value={workerId} onChange={(e) => setWorkerId(e.target.value)} required />
            </div>
            <div className="field">
              <label>Password</label>
              <div className="password-input">
                <input type={showLoginPassword ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} required />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={showLoginPassword ? "Hide password" : "Show password"}
                  aria-pressed={showLoginPassword}
                  onClick={() => setShowLoginPassword((visible) => !visible)}
                >
                  <EyeIcon visible={showLoginPassword} />
                </button>
              </div>
            </div>
            {success && <div className="banner success">{success}</div>}
            {error && <div className="banner error">{error}</div>}
            <button className="btn" disabled={loading}>{loading ? "Signing in…" : "Login"}</button>
            <button type="button" className="btn secondary auth-switch" onClick={() => setMode("signup")}>Create an account</button>
          </form>
        )}
        {mode === "signup" && (
          <form onSubmit={onRegister}>
            <div className="field"><label>State</label>
              <select
                value={stateId}
                onChange={(e) => {
                  setStateId(e.target.value);
                  setDistrictId("");
                  setTalukId("");
                  setDistricts([]);
                  setTaluks([]);
                  setError("");
                }}
                required
              >
                <option value="">Select State</option>
                {states.map((state) => <option key={state.state_id} value={state.state_id}>{state.name}</option>)}
              </select>
            </div>
            <div className="field"><label>District</label>
              <select
                value={districtId}
                onChange={(e) => {
                  setDistrictId(e.target.value);
                  setTalukId("");
                  setTaluks([]);
                  setTaluksLoaded(false);
                  setError("");
                }}
                required
                disabled={!stateId}
              >
                <option value="">{stateId ? "Select District" : "Select State First"}</option>
                {districts.map((district) => <option key={district.district_id} value={district.district_id}>{district.name}</option>)}
              </select>
            </div>
            <div className="field"><label>Taluk</label>
              <select
                value={talukId}
                onChange={(e) => setTalukId(e.target.value)}
                required={!taluksLoaded || taluks.length > 0}
                disabled={!districtId || !taluksLoaded}
              >
                <option value="">
                  {!districtId ? "Select District First" : taluks.length ? "Select Taluk" : "No sub-district/taluk listed"}
                </option>
                {taluks.map((taluk) => <option key={taluk.taluk_id} value={taluk.taluk_id}>{taluk.name}</option>)}
              </select>
            </div>
            <div className="field"><label>Healthcare Worker ID</label>
              <input
                value={workerId}
                onChange={(e) => setWorkerId(e.target.value)}
                minLength={6}
                maxLength={20}
                pattern="[A-Za-z0-9]+(-[A-Za-z0-9]+)*"
                title="Use 6-20 letters or numbers; hyphens are allowed, spaces are not."
                autoCapitalize="characters"
                autoComplete="username"
                required
              />
              <small className="field-help">Enter your authorized Healthcare Worker ID<br />Example: KA-BLR-00123</small>
            </div>
            <div className="field"><label>Password</label>
              <div className="password-input">
                <input
                  type={showPassword ? "text" : "password"}
                  minLength={8}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((visible) => !visible)}
                >
                  <EyeIcon visible={showPassword} />
                </button>
              </div>
              <small className="field-help">Password must contain at least 8 characters.</small>
            </div>
            <div className="field"><label>Confirm Password</label>
              <div className="password-input">
                <input
                  type={showConfirmPassword ? "text" : "password"}
                  minLength={8}
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={showConfirmPassword ? "Hide password" : "Show password"}
                  aria-pressed={showConfirmPassword}
                  onClick={() => setShowConfirmPassword((visible) => !visible)}
                >
                  <EyeIcon visible={showConfirmPassword} />
                </button>
              </div>
            </div>
            {error && <div className="banner error">{error}</div>}
            <button className="btn" disabled={loading}>{loading ? "Creating…" : "Create Account"}</button>
            <button type="button" className="btn secondary auth-switch" onClick={() => setMode("login")}>Already have an account? Login</button>
          </form>
        )}
        <p className="disclaimer">
          Demo accounts are for the SIH prototype only. This system provides screening support and does not replace an ophthalmologist.
        </p>
      </div>
    </div>
  );
}
