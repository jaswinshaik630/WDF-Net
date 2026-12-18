import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import api from "../services/api";

export default function Reports(){
  const [history,setHistory]=useState([]); const [error,setError]=useState(""); const [loading,setLoading]=useState(true);
  useEffect(()=>{const id=localStorage.getItem("wdf_dataset");if(!id){setError("Select or upload a dataset in Settings to view forecast reports.");setLoading(false);return}api.get("/forecast/history",{params:{dataset_id:id}}).then(r=>setHistory(r.data.history)).catch(e=>setError(e.response?.data?.detail||"Unable to load reports")).finally(()=>setLoading(false));},[]);
  async function download(type){
    const id=localStorage.getItem("wdf_dataset"); if(!id){setError("Select a dataset in Settings first.");return}
    setError("");try{const r=await api.get(`/reports/${type}`,{params:{dataset_id:id},responseType:"blob"});
      const url=URL.createObjectURL(r.data); const a=document.createElement("a");a.href=url;a.download=`wdf-report.${type}`;a.click();URL.revokeObjectURL(url);
    }catch(e){setError(e.response?.data?.detail||"Report could not be generated.");}
  }
  return <div className="page"><header className="page-header"><div><span className="eyebrow">Reporting center</span><h1>Forecast reports</h1></div></header>{error&&<div className="error">{error}</div>}
    {loading&&<div className="notice">Loading forecast history…</div>}
    <section className="report-actions"><button className="report-button" disabled={!localStorage.getItem("wdf_dataset")||!history.length} onClick={()=>download("pdf")}><FileText/><span><b>PDF report</b><small>Executive summary</small></span><Download/></button><button className="report-button" disabled={!localStorage.getItem("wdf_dataset")||!history.length} onClick={()=>download("xlsx")}><FileSpreadsheet/><span><b>Excel workbook</b><small>Structured forecast data</small></span><Download/></button><button className="report-button" disabled={!localStorage.getItem("wdf_dataset")||!history.length} onClick={()=>download("csv")}><FileSpreadsheet/><span><b>CSV export</b><small>Raw forecast results</small></span><Download/></button></section>
    <article className="panel"><h3>Previous forecasts</h3><div className="table-wrap"><table><thead><tr><th>Date</th><th>Department</th><th>Horizon</th><th>Predicted</th></tr></thead><tbody>{history.map((row,i)=><tr key={row._id||i}><td>{new Date(row.created_at).toLocaleString()}</td><td>{row.inputs.department}</td><td>{row.inputs.months} months</td><td>{row.outputs.predicted_headcount}</td></tr>)}</tbody></table>{!history.length&&<div className="table-empty">No forecast history yet.</div>}</div></article>
  </div>
}
