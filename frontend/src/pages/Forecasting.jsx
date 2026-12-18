import { useEffect, useState } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid, Area, AreaChart } from "recharts";
import { Link } from "react-router-dom";
import api from "../services/api";

export default function Forecasting() {
  const [datasets, setDatasets] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [datasetId, setDatasetId] = useState(localStorage.getItem("wdf_dataset") || "");
  const [form, setForm] = useState({department:"",months:6,business_growth:5,attrition_rate:3,new_projects:1});
  const [result, setResult] = useState(null);
  const [error,setError]=useState("");
  const [loading,setLoading]=useState(false);
  const [datasetsLoading,setDatasetsLoading]=useState(true);

  useEffect(() => {
    api.get("/datasets").then(r=>{
      setDatasets(r.data.datasets);
      const selected = datasetId || r.data.datasets[0]?._id;
      if (selected) {
        setDatasetId(selected); localStorage.setItem("wdf_dataset", selected);
        const record=r.data.datasets.find(d=>d._id===selected);
        const names=Object.keys(record?.departments||{});
        setDepartments(names); setForm(f=>({...f,department:names[0]||""}));
      }
    }).catch(e=>setError(e.response?.data?.detail||"Unable to load datasets.")).finally(()=>setDatasetsLoading(false));
  },[]);

  async function submit(e){
    e.preventDefault(); setLoading(true); setError("");
    try {
      const r=await api.post("/forecast",{...form,months:Number(form.months),business_growth:Number(form.business_growth),attrition_rate:Number(form.attrition_rate),new_projects:Number(form.new_projects)},{params:{dataset_id:datasetId}});
      setResult(r.data);
    } catch(e){setError(e.response?.data?.detail||"Prediction could not be generated.");}
    finally{setLoading(false);}
  }

  return <div className="page"><header className="page-header"><div><span className="eyebrow">Planning engine</span><h1>Workforce forecasting</h1></div></header>
    {!datasetsLoading&&!datasets.length&&!error&&<div className="empty-state"><h2>No dataset available</h2><p>Upload a real monthly workforce dataset before forecasting.</p><Link className="primary" to="/app/settings">Open dataset settings</Link></div>}
    {datasets.length>0&&
    <div className="forecast-layout">
      <form className="panel forecast-form" onSubmit={submit}>
        <h3>Forecast assumptions</h3>
        <label>Dataset<select value={datasetId} onChange={e=>{setDatasetId(e.target.value);localStorage.setItem("wdf_dataset",e.target.value);const d=datasets.find(x=>x._id===e.target.value);const names=Object.keys(d?.departments||{});setDepartments(names);setForm({...form,department:names[0]||""})}}>{datasets.map(d=><option key={d._id} value={d._id}>{d.filename}</option>)}</select></label>
        <label>Department<select value={form.department} onChange={e=>setForm({...form,department:e.target.value})}><option value="">Select department</option>{departments.map(d=><option key={d}>{d}</option>)}</select></label>
        <label>Forecast horizon<select value={form.months} onChange={e=>setForm({...form,months:e.target.value})}>{[1,3,6,12,24].map(n=><option key={n} value={n}>{n} month{n>1?"s":""}</option>)}</select></label>
        <label>Business growth (%)<input type="number" value={form.business_growth} onChange={e=>setForm({...form,business_growth:e.target.value})}/></label>
        <label>Expected attrition (%)<input type="number" value={form.attrition_rate} onChange={e=>setForm({...form,attrition_rate:e.target.value})}/></label>
        <label>New projects<input type="number" value={form.new_projects} onChange={e=>setForm({...form,new_projects:e.target.value})}/></label>
        {error&&<div className="error">{error}</div>}
        <button className="primary full" disabled={loading||!datasetId||!form.department}>{loading?"Calculating...":"Run forecast"}</button>
      </form>
      <div className="panel forecast-output">
        {!result?<div className="empty-chart"><div className="pulse-dot"/><h3>Ready for analysis</h3><p>Configure assumptions and run a model prediction.</p></div>:<>
          <div className="forecast-head"><div><span>Predicted headcount</span><strong>{result.predicted_headcount}</strong></div><div className="confidence">Uncertainty range available</div></div>
          <div className="chart"><ResponsiveContainer width="100%" height={300}><AreaChart data={result.forecast}><defs><linearGradient id="forecastFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#3157d5" stopOpacity=".28"/><stop offset="95%" stopColor="#3157d5" stopOpacity="0"/></linearGradient></defs><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="month"/><YAxis/><Tooltip/><Area type="monotone" dataKey="upper" stroke="none" fill="#dfe7ff"/><Area type="monotone" dataKey="predicted" stroke="#3157d5" strokeWidth={3} fill="url(#forecastFill)"/><Line type="monotone" dataKey="lower" stroke="#93a4ce" strokeDasharray="5 5"/></AreaChart></ResponsiveContainer></div>
          <p className="explanation">{result.explanation}</p>
        </>}
      </div>
    </div>}
  </div>
}
