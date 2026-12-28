"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, saveSession } from "../../lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ display_name: "", email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setErrors({});
    setLoading(true);
    try {
      await api("/api/auth/register", { method: "POST", body: JSON.stringify(form) });
      const session = await api("/api/auth/login", { method: "POST", body: JSON.stringify({ email: form.email, password: form.password }) });
      saveSession(session);
      router.push("/profile");
    } catch (err) {
      setErrors(err.errors || {});
      setError(err.detail);
    }
    setLoading(false);
  }

  return (
    <div className="center">
      <form className="card" onSubmit={handleSubmit}>
        <h1>Create your account</h1>
        {error && (
          <div className="alert">
            {error}
            {error.includes("already registered") && <> · <a href="/login">Log in</a></>}
          </div>
        )}
        <label>Display name</label>
        <input aria-label="Display name" name="display_name" value={form.display_name} onChange={change} className={errors.display_name ? "invalid" : ""} />
        {errors.display_name && <div className="field-error">{errors.display_name}</div>}
        <label>E-mail</label>
        <input aria-label="E-mail" name="email" type="email" value={form.email} onChange={change} className={errors.email ? "invalid" : ""} />
        {errors.email && <div className="field-error">{errors.email}</div>}
        <label>Password</label>
        <input aria-label="Password" name="password" type="password" value={form.password} onChange={change} className={errors.password ? "invalid" : ""} />
        {errors.password && <div className="field-error">{errors.password}</div>}
        <div className="note">At least 8 characters with a letter and a number. Do not use your ITU password.</div>
        <button className="btn" disabled={loading}>{loading ? "Creating account..." : "Register"}</button>
        <div className="links">
          Already registered? <a href="/login">Log in</a>
        </div>
      </form>
    </div>
  );
}
