"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import NavBar from "../components/NavBar";

export default function Supervisors() {
  const [department, setDepartment] = useState("");
  const [query, setQuery] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [browsing, setBrowsing] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api("/api/profile").then((p) => setQuery(p.research_interests || "")).catch(() => {});
    api("/api/supervisors/departments").then(setDepartments).catch(() => {});
  }, []);

  async function load(request, browse) {
    setDepartment("");
    setError("");
    setLoading(true);
    try {
      setData(await request());
      setBrowsing(browse);
    } catch (err) {
      setError(err.detail);
    }
    setLoading(false);
  }

  function search(e) {
    e.preventDefault();
    load(() => api("/api/supervisors/match", { method: "POST", body: JSON.stringify({ query }) }), "");
  }

  const initials = (name) => name.split(" ").filter(Boolean).map((w) => w[0]).filter((_, i, a) => i === 0 || i === a.length - 1).join("");

  async function save(r) {
    await api("/api/saved-items", { method: "POST", body: JSON.stringify({ item_type: "FACULTY_MATCH", title: `${r.title} ${r.name}`, data: { ...r, query } }) });
    setSaved([...saved, r.faculty_id]);
  }

  return (
    <>
      <NavBar />
      <div className="wide">
        <div className="box">
          <h2>Find a thesis supervisor <span className="ai-badge">✦ AI</span></h2>
          <p className="muted">Describe what you want to work on in your own words, or browse a department.</p>
          <form onSubmit={search} className="row">
            <div style={{ flex: 5 }}>
              <input aria-label="Research topic" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Research interests, thesis topic or keywords" />
            </div>
            <div style={{ flex: 1 }}><button className="btn" style={{ marginTop: 0 }}>Search</button></div>
          </form>
          {departments.length > 0 && (
            <div className="chips left">
              {departments.map((d) => (
                <button key={d.code} type="button" className={"chip" + (browsing === d.code ? " on" : "")}
                  onClick={() => load(() => api("/api/supervisors/directory/" + d.code), d.code)}>{d.name} · {d.count}</button>
              ))}
            </div>
          )}
          {loading && <p className="muted">✦ Searching the faculty directory…</p>}
          {error && <div className="alert" style={{ marginTop: 10 }}>{error}</div>}
        </div>
        {data && (
          <div style={{ marginTop: 18 }}>
            {data.ai_keywords && <div className="understood">✦ AI also searched for: {data.ai_keywords}</div>}
            <p className="info">{data.notice}</p>
            {data.results.length > 0 && !browsing && <label>Department
              <select aria-label="Department" value={department} onChange={e => setDepartment(e.target.value)}>
                <option value="">All departments</option>
                {[...new Set(data.results.map(r => r.department_code))].map(code => <option key={code}>{code}</option>)}
              </select></label>}
            {data.message && <p>{data.message}</p>}
            <div className="card-list">
              {data.results.filter(r => !department || r.department_code === department).map((r) => (
                <div className="box faculty" key={r.faculty_id}>
                  <div className="faculty-head">
                    <span className="avatar" aria-hidden="true">{initials(r.name)}</span>
                    <h2>{r.title} {r.name} <span className="muted">· {r.department_code}</span></h2>
                    {r.score > 0 && <span className="tag">{r.score} shared term{r.score > 1 ? "s" : ""}</span>}
                  </div>
                  <div className="areas">
                    {(r.areas || r.matched_areas).map((x) => <span key={x} className={"area" + (r.matched_areas.includes(x) ? " hit" : "")}>{x}</span>)}
                  </div>
                  {r.related_work.length > 0 && (
                    <p><b>Related work:</b> {r.related_work.map((w) => `${w.title}${w.year ? ` (${w.year})` : ""}`).join("; ")}</p>
                  )}
                  <p className="muted">
                    <a href={r.official_url} target="_blank" rel="noreferrer">Official source</a> · last verified {r.last_verified_at}
                  </p>
                  {saved.includes(r.faculty_id)
                    ? <span className="tag green">Saved</span>
                    : <button className="small-btn" onClick={() => save(r)}>Save match</button>}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </>
  );
}
