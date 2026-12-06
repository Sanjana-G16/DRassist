import React from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { getAuth, setAuth } from "../services/api";

export default function Layout() {
  const user = getAuth();
  const navigate = useNavigate();
  const logout = () => {
    setAuth(null);
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          DRassist
          <span>AI-assisted DR screening</span>
        </div>
        <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/">
          Dashboard
        </NavLink>
        <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/patients">
          Patients
        </NavLink>
        <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/screen">
          New screening
        </NavLink>
        {(user?.role === "doctor" || user?.role === "admin") && (
          <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/reviews">
            Doctor review
          </NavLink>
        )}
        <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/reports">
          Reports
        </NavLink>
        <NavLink className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} to="/help">
          Help / About
        </NavLink>
        <div className="spacer" />
        <div className="user-box">
          {user ? `${user.display_name} (${user.role})` : "Not signed in"}
        </div>
        <button className="btn secondary" onClick={logout}>
          Sign out
        </button>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
