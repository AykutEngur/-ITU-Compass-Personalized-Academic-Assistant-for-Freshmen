import { useState } from "react";
import { api } from "../../lib/api";

export default function Worksheet() {
  const [audit, setAudit] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function read(event) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    setAudit(null);
    try {
      setAudit(await api("/api/graduation/worksheet", { method: "POST", body }));
    } catch (e) {
      setError(e.detail || "Could not read this file.");
    } finally {
      setBusy(false);
    }
  }
  return <section className="box" style={{marginTop:18}}>
    <h2>Combined degree audit · 2024–25 IS</h2>
    <p>Use the original Degree Works PDF with all four credit shortfalls. The server reads it in memory. Results clear when you leave this page.</p>
    <form onSubmit={read}>
      <label>Degree Works worksheet
        <input type="file" name="file" required accept="application/pdf" disabled={busy}
          onChange={()=>{setAudit(null);setError("");}} style={{maxWidth:"100%"}} />
      </label>
      <button className="btn" disabled={busy}>{busy ? "Reading…" : "Review worksheet"}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {audit && <div aria-live="polite">
      <h3>Degree Works · {audit.date}</h3>
      <p><b>{audit.requirements}% of requirements · {audit.credits}% of credits</b></p>
      {audit.rows.map(r=><div key={r.title} style={{marginBottom:12}}>
        <b>{r.title}</b> · {r.applied} / {r.required} · {r.left} remaining
        <div className="bar"><div style={{width:100*r.applied/r.required+"%"}} /></div>
      </div>)}
      <p>Includes {audit.transfer} transfer credits and any applicable in-progress work. Categories overlap. Do not add ITU credits again.</p>
      <p>Overall GPA {audit.overall.toFixed(2)} · Major GPA {audit.major.toFixed(2)} · Minimum {audit.minimum.toFixed(2)} for each</p>
      {audit.writing && audit.pending.some(([,v])=>v.startsWith("WRIT")) && <p className="info">EML 218 covers GenEd J. The major still lists WRIT 111. Ask your DDP advisor to confirm a substitution before registering.</p>}
      {audit.excluded && <p>DDP 304 appears over the limit. No additional credit applied.</p>}
      <details open><summary>Detected outstanding items by semester</summary>
        <ul>{audit.pending.map(([term,item])=><li key={term+item}><b>{term}</b> · {item}</li>)}</ul>
      </details>
      <details><summary>Confirmed transfer matches</summary>
        <ul>{Object.entries(audit.transfers).map(([code,targets])=><li key={code}>{code} → {targets.join(" + ")}</li>)}</ul>
      </details>
      {audit.electives.length>0 && <details><summary>Senior technical elective options</summary>
        <p>CS {audit.electives.join(", ")}. Confirm prerequisites and overlapping security or transfer credit with your advisor.</p>
      </details>}
      <p className="muted">Partial checklist from the uploaded audit. Verify exceptions, internships and final clearance with both schools.</p>
    </div>}
  </section>;
}
