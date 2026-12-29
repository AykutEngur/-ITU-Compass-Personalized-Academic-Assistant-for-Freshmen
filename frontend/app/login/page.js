"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, saveSession } from "../../lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const flash = sessionStorage.getItem("flash");
    if (flash) {
      setInfo(flash);
      sessionStorage.removeItem("flash");
    }
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await api("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      saveSession(data);
      router.push(data.user.role === "ADMIN" ? "/admin" : "/dashboard");
    } catch (err) {
      setError(err.status === 422 ? "E-mail or password is incorrect" : err.detail);
    }
    setLoading(false);
  }

  return (
    <div className="center">
      <form className="card" onSubmit={handleSubmit}>
        <div className="brand">ITU <span>Compass</span></div>
        <h1>Log in to ITU Compass</h1>
        <p className="lead">Official answers with page references, course planning and graduation tracking.</p>
        {info && <div className="info">{info}</div>}
        {error && <div className="alert">{error}</div>}
        <label>E-mail</label>
        <input aria-label="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <label>Password</label>
        <input aria-label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <button className="btn" disabled={loading}>{loading ? "Logging in..." : "Log in"}</button>
        <div className="links">
          No account yet? <a href="/register">Register</a>
        </div>
      </form>
    </div>
  );
}
