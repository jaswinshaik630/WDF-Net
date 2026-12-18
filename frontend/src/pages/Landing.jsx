import { motion } from "framer-motion";
import { ArrowRight, BarChart3, BrainCircuit, ShieldCheck, TrendingUp } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function Landing() {
  const navigate = useNavigate();
  return (
    <main className="landing">
      <nav className="landing-nav">
        <button className="brand" onClick={() => navigate("/")}><span className="brand-mark">W</span><b>WDF-Net</b></button>
        <div><button className="text-button" onClick={() => navigate("/login")}>Sign in</button><button className="primary" onClick={() => navigate("/register")}>Get started</button></div>
      </nav>
      <section className="hero">
        <motion.div initial={{opacity:0,x:-20}} animate={{opacity:1,x:0}} transition={{duration:.5}}>
          <span className="eyebrow">Workforce intelligence platform</span>
          <h1>Plan your workforce.<br/><em>Lead with certainty.</em></h1>
          <p>Turn real workforce data into department forecasts, staffing insights, and confident hiring decisions with transparent machine learning.</p>
          <div className="hero-actions"><button className="primary" onClick={() => navigate("/register")}>Start forecasting <ArrowRight size={17}/></button><button className="secondary" onClick={() => navigate("/login")}>View platform</button></div>
        </motion.div>
        <motion.div className="hero-visual" initial={{opacity:0,scale:.96}} animate={{opacity:1,scale:1}}>
          <div className="orb orb-a"/><div className="orb orb-b"/>
          <div className="forecast-card">
            <div className="card-top"><span>Demand forecast</span><span className="live">Live</span></div>
            <div className="forecast-number">1,248 <small>employees</small></div>
            <div className="bar-chart">{[42,56,51,68,64,78,86,92].map((height,i)=><i key={i} style={{height:`${height}%`}}/> )}</div>
            <div className="mini-stats"><span><b>+8.4%</b> Growth</span><span><b>3.2%</b> Attrition</span></div>
          </div>
        </motion.div>
      </section>
      <section className="feature-grid">
        {[
          [BrainCircuit,"Real ML forecasting","Train and compare genuine NumPy Ridge models."],
          [TrendingUp,"Demand planning","Forecast by department and planning horizon."],
          [BarChart3,"Workforce analytics","Explore trends, distributions, and staffing gaps."],
          [ShieldCheck,"Transparent results","Chronological validation and uncertainty ranges."],
        ].map(([Icon,title,text]) => <article key={title}><Icon/><h3>{title}</h3><p>{text}</p></article>)}
      </section>
    </main>
  );
}
