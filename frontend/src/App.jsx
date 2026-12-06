import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { getAuth } from "./services/api";
import Dashboard from "./pages/Dashboard";
import Help from "./pages/Help";
import Login from "./pages/Login";
import NewScreening from "./pages/NewScreening";
import PatientDetails from "./pages/PatientDetails";
import Patients from "./pages/Patients";
import Reports from "./pages/Reports";
import ReviewQueue from "./pages/ReviewQueue";
import ScreeningResult from "./pages/ScreeningResult";

function Protected({ children }) {
  if (!getAuth()) return <Navigate to="/login" replace />;
  return children;
}

function RoleProtected({ children, roles }) {
  const user = getAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (!roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="patients" element={<Patients />} />
        <Route path="patients/:patientId" element={<PatientDetails />} />
        <Route path="screen" element={<NewScreening />} />
        <Route path="screenings/:screeningId" element={<ScreeningResult />} />
        <Route
          path="reviews"
          element={
            <RoleProtected roles={["doctor", "admin"]}>
              <ReviewQueue />
            </RoleProtected>
          }
        />
        <Route path="reports" element={<Reports />} />
        <Route path="help" element={<Help />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
