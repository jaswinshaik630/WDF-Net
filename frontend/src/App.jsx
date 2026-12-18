import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AnimatePresence } from "framer-motion";
import Landing from "./pages/Landing";
import Auth from "./pages/Auth";
import DashboardLayout from "./layouts/DashboardLayout";
import Dashboard from "./pages/Dashboard";
import Forecasting from "./pages/Forecasting";
import Analytics from "./pages/Analytics";
import ModelLab from "./pages/ModelLab";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";

function Protected({ children }) {
  return localStorage.getItem("wdf_token") ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname}>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Auth mode="login" />} />
        <Route path="/register" element={<Auth mode="register" />} />
        <Route
          path="/app"
          element={<Protected><DashboardLayout /></Protected>}
        >
          <Route index element={<Dashboard />} />
          <Route path="forecast" element={<Forecasting />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="models" element={<ModelLab />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<Settings />} />
        </Route>
      </Routes>
    </AnimatePresence>
  );
}
