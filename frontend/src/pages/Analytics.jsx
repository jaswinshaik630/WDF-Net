import { useEffect, useState } from "react";
import { Bar, BarChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid, Cell } from "recharts";
import api from "../services/api";

const colors=["#3157d5","#7391ee","#9fb1ee","#bfcbea","#6f82a8","#c7d2fe"];

export default function Analytics(){
  const [data,setData]=useState(null); const [error,setError]=useState(""); const [loading,setLoading]=useState(true);
  useEffect(()=>{const id=localStorage.getItem("wdf_dataset");if(!id){setError("Select or upload a dataset in Settings to view analytics.");setLoading(false);return}api.get("/analytics/employee",{params:{dataset_id:id}}).then(r=>setData(r.data)).catch(e=>setError(e.response?.data?.detail||"Analytics unavailable")).finally(()=>setLoading(false));},[]);
  const departmentData=data?.workforce?.department_distribution||[];
  return <div className="page"><header className="page-header"><div><span className="eyebrow">People intelligence</span><h1>Employee analytics</h1></div></header>{error&&<div className="error">{error}</div>}{loading&&<div className="notice">Loading dataset analytics…</div>}
    {data&&<><section className="kpi-grid four"><article className="kpi-card"><span>Current workforce</span><strong>{data.workforce.total_workforce==null?"Unavailable":data.workforce.total_workforce.toLocaleString()}</strong><small className="metric-detail">{data.workforce.workforce_basis||data.workforce.workforce_limitation}</small></article><article className="kpi-card"><span>Observed attrition</span><strong>{data.workforce.attrition_rate==null?"Unavailable":`${data.workforce.attrition_rate.toFixed(2)}%`}</strong><small className="metric-detail">{data.workforce.attrition_basis||data.workforce.attrition_limitation}</small></article><article className="kpi-card"><span>Dataset records</span><strong>{data.dataset.rows.toLocaleString()}</strong><small className="metric-detail">{data.dataset.columns} columns · {data.dataset.duplicate_rows} duplicate rows</small></article></section><div className="analytics-grid">
    <article className="panel"><h3>{data.workforce.department_distribution_type==="records"?"Department records":"Department workforce"}</h3><div className="chart"><ResponsiveContainer width="100%" height={260}><PieChart><Pie data={departmentData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={95}>{departmentData.map((_,i)=><Cell key={i} fill={colors[i%colors.length]}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer></div></article>
    <article className="panel"><h3>Job role distribution</h3><div className="chart"><ResponsiveContainer width="100%" height={260}><BarChart data={data?.job_roles||[]} layout="vertical"><CartesianGrid strokeDasharray="3 3" horizontal={false}/><XAxis type="number"/><YAxis type="category" dataKey="name" width={90}/><Tooltip/><Bar dataKey="value" fill="#3157d5" radius={[0,6,6,0]}/></BarChart></ResponsiveContainer></div></article>
    <article className="panel"><h3>Attrition pattern</h3><div className="chart"><ResponsiveContainer width="100%" height={260}><BarChart data={data?.attrition||[]}><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value" fill="#7391ee" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div></article>
    <article className="panel"><h3>Education levels</h3><div className="chart"><ResponsiveContainer width="100%" height={260}><BarChart data={data?.education||[]}><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value" fill="#9fb1ee" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div></article>
  </div></>}
  </div>
}
