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

  useEffect(() => {
    api("/api/profile").then((p) => setQuery(p.research_interests || "")).catch(() => {});
  }, []);

  async function search(e) {
    e.preventDefault();
    setDepartment("");
    setError("");
    try {
      setData(await api("/api/supervisors/match", { method: "POST", body: JSON.stringify({ query }) }));
    } catch (err) {
      setError(err.detail);
    }
  }

  async function save(r) {
    await api("/api/saved-items", { method: "POST", body: JSON.stringify({ item_type: "FACULTY_MATCH", title: `${r.title} ${r.name}`, data: { ...r, query } }) });
    setSaved([...saved, r.faculty_id]);
  }

  return (
    <>
      <NavBar />
      <div className="wide">
        <div className="box">
          <h2>Find a thesis supervisor</h2>
          <form onSubmit={search} className="row">
            <div style={{ flex: 5 }}>
              <input aria-label="Research topic" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Research interests, thesis topic or keywords" />
            </div>
            <div style={{ flex: 1 }}><button className="btn" style={{ marginTop: 0 }}>Search</button></div>
          </form>
          {error && <div className="alert" style={{ marginTop: 10 }}>{error}</div>}
        </div>
        {data && (
          <div style={{ marginTop: 18 }}>
            {data.results.length > 0 && <label>Department
              <select aria-label="Department" value={department} onChange={e => setDepartment(e.target.value)}>
                <option value="">All departments</option>
                {[...new Set(data.results.map(r => r.department_code))].map(code => <option key={code}>{code}</option>)}
              </select></label>}
            {data.message && <p>{data.message}</p>}
            <div className="card-list">
              {data.results.filter(r => !department || r.department_code === department).map((r) => (
                <div className="box" key={r.faculty_id}>
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <h2 style={{ flex: 4 }}>{r.title} {r.name} <span className="muted">· {r.department_code}</span></h2>
                    <span className="tag" style={{ flex: 0, whiteSpace: "nowrap" }}>{r.score} shared term{r.score > 1 ? "s" : ""}</span>
                  </div>
                  <p className="info">{data.notice}</p>
                  <p><b>Matched areas:</b> {r.matched_areas.join(", ") || r.shared_terms.join(", ")}</p>
                  {r.related_work.length > 0 && (
                    <p><b>Related work:</b> {r.related_work.map((w) => `${w.title}${w.year ? ` (${w.year})` : ""}`).join("; ")}</p>
                  )}
                  <p className="muted">
                    <a href={r.official_url} target="_blank" rel="noreferrer">Official profile</a> · last verified {r.last_verified_at}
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
