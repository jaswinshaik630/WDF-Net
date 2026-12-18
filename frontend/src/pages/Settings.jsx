import { useEffect, useState } from "react";
import { Upload, Database, UserRound, Moon } from "lucide-react";
import api from "../services/api";

export default function Settings(){
  const [datasets,setDatasets]=useState([]); const [message,setMessage]=useState(""); const [uploading,setUploading]=useState(false);
  async function load(){const r=await api.get("/datasets");setDatasets(r.data.datasets);if(r.data.datasets[0])localStorage.setItem("wdf_dataset",r.data.datasets[0]._id)}
  useEffect(()=>{load().catch(()=>{})},[]);
  async function upload(e){const file=e.target.files[0];if(!file)return;const form=new FormData();form.append("file",file);setUploading(true);setMessage("");try{const r=await api.post("/datasets/upload",form,{headers:{"Content-Type":"multipart/form-data"}});localStorage.setItem("wdf_dataset",r.data.dataset_id);setMessage(r.data.summary.suitable_monthly_forecast?"Dataset uploaded and ready for training.":r.data.summary.limitation);await load()}catch(e){setMessage(e.response?.data?.detail||"Upload failed.");}finally{setUploading(false)}}
  return <div className="page"><header className="page-header"><div><span className="eyebrow">Workspace</span><h1>Settings</h1></div></header>
    <div className="settings-grid">
      <article className="panel"><h3><Database/> Dataset management</h3><p>Upload a CSV with monthly workforce data. Recommended columns: month, department, required_headcount, attrition_rate, business_growth, and new_projects.</p><label className="upload-box"><Upload/><b>{uploading?"Uploading...":"Choose CSV dataset"}</b><input type="file" accept=".csv,text/csv" onChange={upload}/></label>{message&&<div className="notice">{message}</div>}<div className="dataset-list">{datasets.map(d=><div key={d._id}><b>{d.filename}</b><span>{d.rows} rows · {d.columns} columns</span></div>)}</div></article>
      <article className="panel"><h3><UserRound/> Profile</h3><dl className="profile-list"><div><dt>Name</dt><dd>{localStorage.getItem("wdf_name")||"WDF user"}</dd></div><div><dt>Session</dt><dd>JWT authenticated</dd></div></dl></article>
      <article className="panel"><h3><Moon/> Appearance</h3><p>Theme preference is saved for this browser session.</p><button className="secondary" onClick={()=>document.body.classList.toggle("dark")}>Toggle display mode</button></article>
    </div>
  </div>
}
