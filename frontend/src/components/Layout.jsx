import { useState } from "react";
import { NavLink } from "react-router-dom";
import Navbar from "./Navbar";

export default function Layout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="app-shell">
      <div className="mobile-topbar">
        <NavLink to="/" className="navbar-brand" style={{ color: "#ffffff", display: "flex", alignItems: "center", gap: "0.55rem", fontWeight: 700 }}>
          <span className="brand-badge">EP</span>
          <span>EduPredict</span>
        </NavLink>
        <button
          type="button"
          className="mobile-menu-btn"
          aria-label="Toggle navigation menu"
          aria-expanded={sidebarOpen}
          onClick={() => setSidebarOpen((prev) => !prev)}
        >
          {sidebarOpen ? "Close" : "Menu"}
        </button>
      </div>

      <div
        className={`sidebar-backdrop${sidebarOpen ? " open" : ""}`}
        onClick={() => setSidebarOpen(false)}
        aria-hidden="true"
      />

      <Navbar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="workspace">
        <main className="main-content">{children}</main>
        <footer className="app-footer">
          EduPredict — Student Performance Intelligence System (Advisory ML Estimates, 0–20 Scale)
        </footer>
      </div>
    </div>
  );
}
