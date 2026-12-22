import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";

function PageShell({ title, description }) {
  return (
    <section className="card">
      <div className="page-header">
        <h1 className="page-title">{title}</h1>
        <p className="page-subtitle">{description}</p>
      </div>
    </section>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route
            path="/"
            element={
              <PageShell
                title="Home / Dashboard"
                description="Overview of student performance predictions and recent activity."
              />
            }
          />
          <Route
            path="/predict"
            element={
              <PageShell
                title="Student Prediction Form"
                description="Enter student attributes to estimate final Mathematics grade (G3)."
              />
            }
          />
          <Route
            path="/result/:id"
            element={
              <PageShell
                title="Prediction Result"
                description="Detailed predicted grade and input summary."
              />
            }
          />
          <Route
            path="/analytics"
            element={
              <PageShell
                title="Analytics Dashboard"
                description="Interactive charts of predicted student performance."
              />
            }
          />
          <Route
            path="/history"
            element={
              <PageShell
                title="Prediction History"
                description="Browse and manage stored student grade predictions."
              />
            }
          />
          <Route
            path="/about"
            element={
              <PageShell
                title="About Model"
                description="Dataset, algorithm, evaluation metrics, and model limitations."
              />
            }
          />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
