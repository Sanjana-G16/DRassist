import React from "react";

export default function Help() {
  return (
    <div>
      <h1 className="page-title">Help / About</h1>
      <div className="card">
        <h2>What DRassist is</h2>
        <p>
          DRassist is an AI-assisted diabetic retinopathy screening and decision-support prototype
          for rural and community healthcare (SIH problem SIH26038).
        </p>
        <h2>Recommended workflow</h2>
        <ol>
          <li>Register or select a patient.</li>
          <li>Upload a retinal / fundus photograph.</li>
          <li>If image quality is insufficient, recapture and re-upload. AI screening is not run.</li>
          <li>If quality passes, the Keras model returns Grade 0–4, confidence, and class probabilities.</li>
          <li>Grad-CAM highlights image regions that contributed to the model prediction.</li>
          <li>Low-confidence cases are flagged for doctor review.</li>
          <li>Download a PDF report for the screening record.</li>
        </ol>
        <h2>Grade scale</h2>
        <p>Folder labels in the dataset map directly to grades 0–4:</p>
        <ul>
          <li>0 — No DR</li>
          <li>1 — Mild NPDR</li>
          <li>2 — Moderate NPDR</li>
          <li>3 — Severe NPDR</li>
          <li>4 — Proliferative DR</li>
        </ul>
        <p className="disclaimer">
          This platform must not be described as a replacement for an ophthalmologist. Screening
          results require specialist review. Highlighted Grad-CAM regions are model attributions,
          not a confirmed lesion map.
        </p>
      </div>
    </div>
  );
}
