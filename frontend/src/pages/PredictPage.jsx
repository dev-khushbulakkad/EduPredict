import { useState } from "react";
import { useNavigate } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import {
  DEFAULT_STUDENT_FORM,
  FORM_SECTIONS,
  normalizeStudentPayload,
  validateStudentForm,
} from "../constants/studentFeatures";
import { createPrediction, extractApiError } from "../services/api";

export default function PredictPage() {
  const navigate = useNavigate();
  const [formValues, setFormValues] = useState(DEFAULT_STUDENT_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function handleChange(fieldName, value) {
    setFormValues((prev) => ({ ...prev, [fieldName]: value }));
    if (fieldErrors[fieldName]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[fieldName];
        return next;
      });
    }
  }

  function handleReset() {
    setFormValues(DEFAULT_STUDENT_FORM);
    setFieldErrors({});
    setApiError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setApiError("");

    const errors = validateStudentForm(formValues);
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setSubmitting(true);
    try {
      const payload = normalizeStudentPayload(formValues);
      const created = await createPrediction(payload);
      navigate(`/result/${created.id}`, { state: { prediction: created } });
    } catch (err) {
      setApiError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Student Performance Prediction</h1>
        <p className="page-subtitle">
          Enter the 30 student, family, and behavioral attributes used by the
          trained model (G1 and G2 are excluded).
        </p>
      </div>

      <ErrorAlert message={apiError} />

      <form onSubmit={handleSubmit} noValidate>
        {FORM_SECTIONS.map((section) => (
          <section key={section.id} className="card form-section">
            <h2 className="section-title">{section.title}</h2>
            <p className="section-desc">{section.description}</p>

            <div className="form-grid">
              {section.fields.map((field) => {
                const inputId = `field-${field.name}`;
                const errorMsg = fieldErrors[field.name];
                return (
                  <div key={field.name} className="form-field">
                    <label htmlFor={inputId} className="form-label">
                      {field.label}
                    </label>

                    {field.type === "select" ? (
                      <select
                        id={inputId}
                        name={field.name}
                        className={`form-control${errorMsg ? " invalid" : ""}`}
                        value={formValues[field.name]}
                        onChange={(e) => handleChange(field.name, e.target.value)}
                      >
                        {field.options.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input
                        id={inputId}
                        name={field.name}
                        type="number"
                        min={field.min}
                        max={field.max}
                        step={1}
                        className={`form-control${errorMsg ? " invalid" : ""}`}
                        value={formValues[field.name]}
                        onChange={(e) => handleChange(field.name, e.target.value)}
                      />
                    )}

                    {field.helper && !errorMsg && (
                      <span className="form-helper">{field.helper}</span>
                    )}
                    {errorMsg && (
                      <span className="form-error" role="alert">
                        {errorMsg}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        ))}

        {submitting && <LoadingSpinner message="Generating prediction..." />}

        <div className="form-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={handleReset}
            disabled={submitting}
          >
            Reset Defaults
          </button>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={submitting}
          >
            {submitting ? "Predicting..." : "Predict Final Score"}
          </button>
        </div>
      </form>
    </div>
  );
}
