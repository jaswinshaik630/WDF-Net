import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, LockKeyhole, Mail, User } from "lucide-react";
import { motion } from "framer-motion";
import api from "../services/api";

export default function Auth({ mode }) {
  const register = mode === "register";
  const navigate = useNavigate();
  const [show, setShow] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventEvent?.();
    event.preventDefault();
    setLoading(true); setError("");
    try {
      const response = await api.post(`/auth/${register ? "register" : "login"}`, form);
      localStorage.setItem("wdf_token", response.data.access_token);
      localStorage.setItem("wdf_name", response.data.name);
      navigate("/app");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to continue. Check your details.");
    } finally { setLoading(false); }
  }

  return (
    <main className="auth-page">
      <motion.section initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="auth-card">
        <button className="brand" onClick={() => navigate("/")}><span className="brand-mark">W</span><b>WDF-Net</b></button>
        <h1>{register ? "Create your workspace" : "Welcome back"}</h1>
        <p>{register ? "Start building a more predictable workforce." : "Sign in to your workforce intelligence hub."}</p>
        <form onSubmit={submit}>
          {register && <label><span>Full name</span><div className="input"><User size={17}/><input value={form.name} onChange={e => setForm({...form, name:e.target.value})} required minLength={2} placeholder="Alex Morgan"/></div></label>}
          <label><span>Email address</span><div className="input"><Mail size={17}/><input type="email" value={form.email} onChange={e => setForm({...form, email:e.target.value})} required placeholder="alex@company.com"/></div></label>
          <label><span>Password</span><div className="input"><LockKeyhole size={17}/><input type={show ? "text" : "password"} value={form.password} onChange={e => setForm({...form, password:e.target.value})} required minLength={8} placeholder="At least 8 characters"/><button type="button" onClick={() => setShow(!show)}>{show ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div></label>
          {error && <div className="error">{error}</div>}
          <button className="primary full" disabled={loading}>{loading ? "Please wait..." : register ? "Create account" : "Sign in"}</button>
        </form>
        <p className="auth-switch">{register ? "Already have an account?" : "New to WDF-Net?"} <Link to={register ? "/login" : "/register"}>{register ? "Sign in" : "Create account"}</Link></p>
      </motion.section>
    </main>
  );
}
