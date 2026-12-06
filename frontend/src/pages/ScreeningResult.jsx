import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getScreening, imageUrl, gradcamUrl, reportUrl, submitReview } from "../services/api";
import { GRADE_NAMES, formatDate, pct, statusClass, statusLabel } from "../utils/format";

export default function ScreeningResult() {
  const { screeningId } = useParams();
  const [row, setRow] = useState(null);
  const [error, setError] = useState("");
  const [review, setReview] = useState({ reviewer: "doctor", reviewed_grade: 0, comments: "", status: "REVIEWED" });
  const [ok, setOk] = useState("");

  const load = () =>
    getScreening(screeningId)
      .then(setRow)
      .catch(() => setError("Could not load screening."));

  useEffect(() => {
    load();
  }, [screeningId]);

  const onReview = async (e) => {
    e.preventDefault();
    setOk("");
    try {
      const updated = await submitReview(screeningId, {
        ...review,
        reviewed_grade: Number(review.reviewed_grade),
      });
      setRow(updated);
      setOk("Review saved. The original AI screening result was not overwritten.");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not save review.");
    }
  };

  if (error) return <div className="banner error">{error}</div>;
  if (!row) return <p>Loading screening…</p>;

  const pred = row.prediction;
  const quality = row.quality;
  const rejected = row.status === "QUALITY_REJECTED";

  return (
    <div>
      <h1 className="page-title">Screening result</h1>
      <p className="lede">
        Patient <Link to={`/patients/${row.patient_id}`}>{row.patient_id}</Link> · {formatDate(row.created_at)} ·{" "}
        <span className={statusClass(row.status)}>{statusLabel(row.status)}</span>
      </p>
      {ok && <div className="banner success">{ok}</div>}
      {rejected && <div className="banner warn">{row.message}</div>}
      {row.status === "REQUIRES_DOCTOR_REVIEW" && (
        <div className="banner warn">
          Confidence is below the prototype review threshold. This case is flagged for specialist review.
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <h2>Original retinal image</h2>
          <img className="preview" src={imageUrl(row.screening_id)} alt="Original retinal image" />
        </div>
        <div className="card">
          <h2>Grad-CAM explanation</h2>
          {row.gradcam_image_url ? (
            <>
              <img className="preview" src={gradcamUrl(row.screening_id)} alt="Grad-CAM overlay" />
              <p className="disclaimer">{row.gradcam_caption}</p>
            </>
          ) : (
            <div className="empty">Grad-CAM is generated only after a successful AI screening.</div>
          )}
        </div>
      </div>

      <div className="grid-2" style={{ marginTop: 16 }}>
        <div className="card">
          <h2>Image quality</h2>
          {quality ? (
            <>
              <p>Score {quality.score} · {quality.passed ? "Passed prototype checks" : "Did not pass"}</p>
              <p>Blur (Laplacian) {quality.blur_laplacian} · Brightness {quality.brightness} · Contrast {quality.contrast}</p>
              <p>Size {quality.width}×{quality.height} · Visibility {quality.retinal_visibility}</p>
              {(quality.reasons || []).map((r) => (
                <div key={r} className="banner warn">{r}</div>
              ))}
              <p className="disclaimer">Quality thresholds are configurable prototype defaults, not clinically validated cut-offs.</p>
            </>
          ) : (
            <p>Quality not assessed.</p>
          )}
        </div>
        <div className="card">
          <h2>AI-assisted screening</h2>
          {pred ? (
            <>
              <p style={{ fontSize: 28, margin: "8px 0" }}>
                Grade {pred.predicted_grade} · {pred.grade_name}
              </p>
              <p>Confidence {pct(pred.confidence)}</p>
              {Object.entries(pred.class_probabilities || {}).map(([k, v]) => (
                <div className="prob-row" key={k}>
                  <span style={{ width: 120 }}>G{k} {GRADE_NAMES[k]}</span>
                  <div className="bar"><span style={{ width: `${Number(v) * 100}%` }} /></div>
                  <span>{pct(v)}</span>
                </div>
              ))}
            </>
          ) : (
            <p>No AI screening result. Recapture or re-upload if quality was insufficient.</p>
          )}
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h2>Doctor review</h2>
        {row.doctor_review && (
          <div className="banner info">
            {row.doctor_review.reviewer} recorded grade {row.doctor_review.reviewed_grade} ({row.doctor_review.reviewed_grade_name}). {row.doctor_review.comments}
          </div>
        )}
        <form onSubmit={onReview} className="grid-2">
          <div>
            <div className="field"><label>Reviewer</label><input value={review.reviewer} onChange={(e) => setReview({ ...review, reviewer: e.target.value })} /></div>
            <div className="field">
              <label>Reviewed grade</label>
              <select value={review.reviewed_grade} onChange={(e) => setReview({ ...review, reviewed_grade: e.target.value })}>
                {[0, 1, 2, 3, 4].map((g) => (
                  <option key={g} value={g}>{g} — {GRADE_NAMES[g]}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <div className="field"><label>Comments</label><textarea rows="4" value={review.comments} onChange={(e) => setReview({ ...review, comments: e.target.value })} /></div>
            <button className="btn">Save review</button>
            <a className="btn secondary" style={{ marginLeft: 8, display: "inline-block" }} href={reportUrl(row.screening_id)}>
              Download PDF report
            </a>
          </div>
        </form>
      </div>
      <p className="disclaimer">{row.disclaimer}</p>
    </div>
  );
}
