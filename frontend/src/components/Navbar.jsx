import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/predict", label: "Predict Score" },
  { to: "/analytics", label: "Analytics" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About Model" },
];

export default function Navbar({ isOpen = false, onClose }) {
  return (
    <aside
      className={`sidebar${isOpen ? " open" : ""}`}
      aria-label="Sidebar Navigation"
    >
      <div className="sidebar-top">
        <NavLink to="/" className="sidebar-brand" onClick={onClose}>
          <span className="brand-badge">EP</span>
          <span>
            EduPredict
            <span className="brand-subtitle">Performance Intelligence</span>
          </span>
        </NavLink>

        <nav className="sidebar-nav" aria-label="Primary Navigation">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={onClose}
              className={({ isActive }) =>
                `nav-link${isActive ? " active" : ""}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="sidebar-footer">
        <div>Primary Target: G3 (0–20)</div>
        <span className="sidebar-pill">Early-Prediction Scope</span>
      </div>
    </aside>
  );
}
