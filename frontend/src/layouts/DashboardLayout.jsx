import { BarChart3, BrainCircuit, Building2, FileText, LayoutDashboard, Settings, Sparkles, Upload, LogOut } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

const links = [
  ["/app", "Overview", LayoutDashboard],
  ["/app/forecast", "Forecasting", Sparkles],
  ["/app/analytics", "Analytics", BarChart3],
  ["/app/models", "Model Lab", BrainCircuit],
  ["/app/reports", "Reports", FileText],
  ["/app/settings", "Settings", Settings],
];

export default function DashboardLayout() {
  const navigate = useNavigate();
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand" onClick={() => navigate("/app")}><span className="brand-mark">W</span><b>WDF-Net</b></button>
        <nav>
          {links.map(([path, label, Icon]) => (
            <NavLink end={path === "/app"} key={path} to={path} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
              <Icon size={18} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <button className="logout" onClick={() => { localStorage.clear(); navigate("/login"); }}>
          <LogOut size={18} /> Sign out
        </button>
      </aside>
      <main className="workspace"><Outlet /></main>
    </div>
  );
}
