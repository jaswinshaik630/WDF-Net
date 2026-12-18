import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, Users, TrendingUp, AlertTriangle, Upload } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import api from "../services/api";

export default function Dashboard() {
  const [datasets, setDatasets] = useState([]);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/datasets").then(async response => {
      setDatasets(response.data.datasets);
      const record = response.data.datasets[0];
      if (record) {
        localStorage.setItem("wdf_dataset", record._id);
        const dashboard = await api.get("/analytics/dashboard", {params:{dataset_id:record._id}});
        setData(dashboard.data);
      }
    }).catch(err => setError(err.response?.data?.detail || "Unable to load dashboard."))
      .finally(() => setLoading(false));
  }, []);

  const departments = data?.department_distribution || [];
  const workforceValue = data?.total_workforce == null
    ? "Unavailable"
    : Number(data.total_workforce).toLocaleString();
  const attritionValue = data?.attrition_rate == null
    ? "Unavailable"
    : `${Number(data.attrition_rate).toFixed(2)}%`;
  const cards = [
    ["Total workforce", workforceValue, data?.workforce_basis || data?.workforce_limitation, Users, "blue"],
    ["Predicted demand", data?.predicted_demand ?? "Unavailable", data?.predicted_demand_department || "No forecast yet", TrendingUp, "indigo"],
    ["Workforce gap", data?.workforce_gap ?? "Unavailable", data?.workforce_gap_limitation || "Compared with current department headcount", AlertTriangle, "amber"],
    ["Attrition rate", attritionValue, data?.attrition_basis || data?.attrition_limitation, Activity, "cyan"],
  ];

  return (
    <div className="page">
      <header className="page-header"><div><span className="eyebrow">Analytics overview</span><h1>Good morning, {localStorage.getItem("wdf_name") || "Planner"}</h1></div></header>
      {error && <div className="error">{error}</div>}
      {loading && <div className="empty-state"><p>Loading workforce data…</p></div>}
      {!loading && !error && !datasets.length && <div className="empty-state"><Upload/><h2>No dataset uploaded</h2><p>Upload a workforce CSV in Settings to begin.</p><Link className="primary" to="/app/settings">Open dataset settings</Link></div>}
      {!loading && datasets.length > 0 && <>
        <section className="kpi-grid">
          {cards.map(([label,value,detail,Icon,color],i) => <motion.article initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} transition={{delay:i*.07}} className="kpi-card" key={label}><div className={`kpi-icon ${color}`}><Icon/></div><span>{label}</span><strong>{value}</strong><small className="metric-detail">{detail}</small></motion.article>)}
        </section>
        <section className="dashboard-grid">
          <article className="panel"><div className="panel-head"><div><span>Department distribution</span><h3>{data?.department_distribution_type === "records" ? "Dataset records by team" : "Workforce by team"}</h3></div></div><div className="chart"><ResponsiveContainer width="100%" height={280}><BarChart data={departments}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value" fill="#3157d5" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div></article>
          <article className="panel"><div className="panel-head"><div><span>Chronological test holdout</span><h3>{data?.model_trained ? "Model evaluation" : "Awaiting training"}</h3></div></div><div className="model-status"><div className={`status-ring ${data?.model_trained ? "ready" : ""}`}><b>{data?.metrics?.r2 != null ? data.metrics.r2.toFixed(3) : "—"}</b><small>R²</small></div><dl><div><dt>MAE</dt><dd>{data?.metrics?.mae?.toFixed(2) ?? "—"}</dd></div><div><dt>RMSE</dt><dd>{data?.metrics?.rmse?.toFixed(2) ?? "—"}</dd></div></dl></div></article>
        </section>
      </>}
    </div>
  );
}
