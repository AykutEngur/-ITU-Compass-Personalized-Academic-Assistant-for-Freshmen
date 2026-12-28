"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import NavBar from "../components/NavBar";

const CATEGORY = { REQUIRED: "Required courses", TECH_ELECTIVE: "Technical electives" };

function Guidance({ data }) {
  return (
    <>
      {Object.entries(data.eligible).map(([cat, items]) => (
        <div key={cat} style={{ marginBottom: 14 }}>
          <h3 style={{ fontSize: 15 }}>{CATEGORY[cat] || cat}</h3>
          <table>
            <thead><tr><th>Course</th><th>Credits</th><th>Why eligible</th></tr></thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.course_code}>
                  <td><b>{c.course_code}</b> {c.name}</td>
                  <td>{c.credits}</td>
                  <td className="muted">{c.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
      {Object.keys(data.eligible).length === 0 && <p className="muted">No eligible courses.</p>}
      <h3 style={{ fontSize: 15 }}>Blocked courses</h3>
      {data.blocked.length === 0 && <p className="muted">No blocked courses.</p>}
      <table>
        <tbody>
          {data.blocked.map((c) => (
            <tr key={c.course_code}>
              <td><b>{c.course_code}</b> {c.name}</td>
              <td>
                {c.missing.map((m) => (
                  <span key={m.course_code} className="tag red" style={{ marginRight: 4 }}>
                    needs {m.course_code} (min {m.min_grade}{m.current_grade ? `, you have ${m.current_grade}` : ""})
                  </span>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

export default function Planner() {
  const [courses, setCourses] = useState([]);
  const [guidance, setGuidance] = useState(null);
  const [selected, setSelected] = useState("");
  const [check, setCheck] = useState(null);
  const [changes, setChanges] = useState([{ course_code: "", outcome: "PASS", grade: "CC" }]);
  const [scenario, setScenario] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    Promise.all([api("/api/planner/courses"), api("/api/planner/guidance")])
      .then(([c, g]) => {
        setCourses(c);
        setGuidance(g);
      })
      .catch((e) => setError(e.detail));
  }, []);

  async function checkCourse(code) {
    setSelected(code);
    setCheck(null);
    if (!code) return;
    try {
      setCheck(await api(`/api/planner/eligibility/${encodeURIComponent(code)}`));
    } catch (e) {
      setError(e.detail);
    }
  }

  function setChange(i, field, value) {
    const copy = [...changes];
    copy[i] = { ...copy[i], [field]: value };
    setChanges(copy);
  }

  async function runScenario() {
    setError("");
    setMessage("");
    try {
      const body = changes.filter((c) => c.course_code).map((c) => ({ ...c, grade: c.outcome === "FAIL" ? null : c.grade }));
      setScenario(await api("/api/planner/what-if", { method: "POST", body: JSON.stringify({ changes: body }) }));
    } catch (e) {
      setError(e.detail);
    }
  }

  async function save(type, title, data) {
    try {
      await api("/api/saved-items", { method: "POST", body: JSON.stringify({ item_type: type, title, data }) });
      setMessage("Saved to your dashboard.");
    } catch (e) {
      setError(e.detail);
    }
  }

  if (error && !guidance) {
    return (
      <>
        <NavBar />
        <div className="wide"><div className="info">{error} <a href="/profile">Check your profile</a></div></div>
      </>
    );
  }

  return (
    <>
      <NavBar />
      <div className="wide">
        {message && <div className="success">{message}</div>}
        <div className="grid2" style={{ marginTop: 10 }}>
          <div className="box">
            <h2>Can I take this course?</h2>
            <select value={selected} onChange={(e) => checkCourse(e.target.value)}>
              <option value="">Choose a course</option>
              {courses.map((c) => <option key={c.course_code} value={c.course_code}>{c.course_code} – {c.name}</option>)}
            </select>
            {check && (
              <div style={{ marginTop: 12 }}>
                {check.already_passed && <span className="tag green">You already passed this course</span>}
                {check.eligible && <span className="tag green">Eligible</span>}
                {!check.eligible && !check.already_passed && <span className="tag red">Not eligible yet</span>}
                <ul className="list">
                  {check.unmet_prerequisites.map((m) => (
                    <li key={m.course_code}>Missing {m.course_code} with at least {m.min_grade}{m.current_grade ? ` (your grade: ${m.current_grade})` : ""}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          <div className="box">
            <h2>What-if scenario</h2>
            <p className="muted">Try outcomes without changing your real records.</p>
            {changes.map((c, i) => (
              <div className="row" key={i} style={{ marginBottom: 8 }}>
                <div style={{ flex: 3 }}>
                  <select value={c.course_code} onChange={(e) => setChange(i, "course_code", e.target.value)}>
                    <option value="">Course</option>
                    {courses.map((x) => <option key={x.course_code} value={x.course_code}>{x.course_code}</option>)}
                  </select>
                </div>
                <div style={{ flex: 2 }}>
                  <select value={c.outcome} onChange={(e) => setChange(i, "outcome", e.target.value)}>
                    <option value="PASS">Pass</option>
                    <option value="FAIL">Fail</option>
                    <option value="RETAKE">Retake</option>
                  </select>
                </div>
                {c.outcome !== "FAIL" && (
                  <div style={{ flex: 1 }}>
                    <select value={c.grade} onChange={(e) => setChange(i, "grade", e.target.value)}>
                      {(c.outcome === "RETAKE" ? ["AA", "BA", "BB", "CB", "CC", "DC", "DD", "FF"] : ["AA", "BA", "BB", "CB", "CC", "DC", "DD"]).map((g) => <option key={g}>{g}</option>)}
                    </select>
                  </div>
                )}
              </div>
            ))}
            <div className="row">
              <button className="small-btn" onClick={() => setChanges([...changes, { course_code: "", outcome: "PASS", grade: "CC" }])}>+ Add course</button>
              <button className="small-btn primary" onClick={runScenario}>Run scenario</button>
            </div>
            {error && guidance && <div className="alert" style={{ marginTop: 10 }}>{error}</div>}
          </div>
        </div>

        {scenario && (
          <div className="box hypo" style={{ marginTop: 18 }}>
            <h2><span className="tag yellow">Hypothetical</span> Scenario result</h2>
            {scenario.no_change && <div className="info">No change in eligibility or progress.</div>}
            <p>
              Graduation progress: <b>{scenario.progress_before ?? "–"}% → {scenario.progress_after ?? "–"}%</b> · credits {scenario.credits_before} → {scenario.credits_after}
            </p>
            <p>Newly eligible: {scenario.newly_eligible.length ? scenario.newly_eligible.join(", ") : "none"}</p>
            {scenario.passed_in_scenario.length > 0 && <p>Passed in this scenario: {scenario.passed_in_scenario.join(", ")}</p>}
            <p>No longer eligible: {scenario.no_longer_eligible.length ? scenario.no_longer_eligible.join(", ") : "none"}</p>
            <button className="small-btn" onClick={() => save("SCENARIO", "What-if: " + scenario.changes.map((c) => `${c.course_code} ${c.outcome}`).join(", "), scenario)}>Save scenario</button>
          </div>
        )}

        {guidance && (
          <div className="box" style={{ marginTop: 18 }}>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <h2>Course guidance for next semester</h2>
              <button className="small-btn" style={{ flex: 0 }} onClick={() => save("COURSE_PLAN", "Course plan", guidance)}>Save plan</button>
            </div>
            <Guidance data={guidance} />
          </div>
        )}
      </div>
    </>
  );
}
