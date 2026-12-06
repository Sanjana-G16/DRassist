export const GRADE_NAMES = {
  0: "No DR",
  1: "Mild NPDR",
  2: "Moderate NPDR",
  3: "Severe NPDR",
  4: "Proliferative DR",
};

export function statusLabel(status) {
  const map = {
    UPLOADED: "Uploaded",
    QUALITY_REJECTED: "Quality rejected",
    AI_SCREENING_RESULT: "AI screening result",
    REQUIRES_DOCTOR_REVIEW: "Requires doctor review",
    REVIEWED: "Clinician reviewed",
  };
  return map[status] || status || "—";
}

export function statusClass(status) {
  if (status === "QUALITY_REJECTED") return "badge warn";
  if (status === "REQUIRES_DOCTOR_REVIEW") return "badge alert";
  if (status === "REVIEWED") return "badge ok";
  if (status === "AI_SCREENING_RESULT") return "badge info";
  return "badge";
}

export function formatDate(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleString();
}

export function pct(n) {
  if (n == null || Number.isNaN(Number(n))) return "—";
  return `${(Number(n) * 100).toFixed(1)}%`;
}
