"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import Worksheet from "./Worksheet";
import LocalProgress from "./LocalProgress";
import NavBar from "../components/NavBar";

export default function Graduation() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/graduation").then(setData).catch((e) => setError(e.detail));
  }, []);

  return (
    <>
      <NavBar />
      <div className="wide">
        {error && <div className="info">{error} <a href="/profile">Check your profile</a></div>}
        {data && (
          <>
            <div className="box">
              <h2>{data.suny ? "ITU course progress" : "Graduation progress"}</h2>
              <div className="big">{data.completion_percent}%</div>
              <div className="bar"><div style={{ width: data.completion_percent + "%" }} /></div>
              <div className="muted">{data.earned_credits} of {data.required_credits} credits earned</div>
              {data.all_requirements_met
                ? <div className="success" style={{ marginTop: 10 }}>{data.notice}</div>
                : data.required_credits > 0 && data.earned_credits >= data.required_credits && <div className="muted">Shown as 99% because a required course or an elective group is still missing.</div>}
              {data.earned_credits === 0 && <div className="info" style={{ marginTop: 10 }}>You have not added any completed courses yet. <a href="/profile">Add them on your profile</a>.</div>}
            </div>
            {data.suny && <><LocalProgress /><Worksheet /></>}
            {data.suny && <section className="box" style={{ marginTop: 18 }}>
              <h2>Binghamton · suggested 64-credit outline</h2>
              {data.suny.entry_year >= 2026 && <p className="alert">Confirm your plan with ITU. The newer 65-credit plan uses different course codes. This estimate uses the older 62-credit plan.</p>}
              <p>Estimated ITU GPA from recorded grades only · {data.suny.estimate ?? "No grades yet"}</p>
              {data.suny.checks.map(c => <p key={c.term}>
                <b>{c.term === 8 ? "Graduation" : "Before semester " + c.term}</b>
                {c.minimum && <> · {c.minimum} or higher · {c.pending.length ? "Missing or below minimum — " + c.pending.join(", ") : "Course grades met"}</>}
                {c.threshold && <> · ITU GPA ≥ {c.threshold.toFixed(2)} ({c.gpa_ok === null ? "unknown" : c.gpa_ok ? "estimated met" : "below target"})</>}
              </p>)}
              <details><summary style={{ cursor: "pointer" }}>Suggested sequence · check catalog-specific rules</summary>
                <ul>
                  <li>3 · 17 cr — CS 101, CS 120, CS 210, MATH 327, WRIT 111 or EML 218</li>
                  <li>4 · 16 cr — CS 220, CS 310, MIS 311, OPM 311, GenEd B</li>
                  <li>7 · 16 cr — CS 485, CS 402, technical elective I, CS 397, GenEd USD or A</li>
                  <li>8 · 15 cr — CS 486, technical electives II and III, CS 397, GenEd USD or A</li>
                </ul>
                <p>Check GenEd choices in Degree Works. Avoid equivalent technical electives at both schools. Discrete Mathematics appears as ISE 112 in the plan and MTH 112 in the progression note. Confirm equivalence with your advisor.</p>
              </details>
              <details style={{ marginTop: 12 }}>
                <summary style={{ cursor: "pointer" }}>Alternative sequence · 2025–26 example</summary>
                <p><b>Fall 2025</b> · CS 101, CS 120, CS 210, MATH 327, OPM 311</p>
                <p><b>Spring 2026</b> · CS 220, CS 310, MIS 311, EML 218, HWS 215</p>
                <p>Each course appears once across lecture and lab sections. This example shows scheduling only. Verify credit, wellness and writing requirements in Degree Works.</p>
              </details>
              <p>Confirm internship approval and all degree requirements with both institutions. Degree Works alone does not cover ITU obligations.</p>
              <a href="https://www.binghamton.edu/international/dual-diploma-programs/roadmap.html">Binghamton roadmap</a> · <a href="https://canva.link/oggu43heirh0q14">June 2026 outline</a> · <a href="https://www.sis.itu.edu.tr/TR/mevzuat/UOLP-yonetmelik.php">ITU Article 19</a>
            </section>}
            <div className="grid2" style={{ marginTop: 18 }}>
              <div className="box">
                <h2>Remaining required courses ({data.required_remaining.length})</h2>
                <ul className="list">
                  {data.required_remaining.map((c) => (
                    <li key={c.course_code}><span><b>{c.course_code}</b> {c.name}</span><span className="muted">{c.credits} cr</span></li>
                  ))}
                </ul>
              </div>
              <div className="box">
                <h2>Elective groups</h2>
                {data.elective_groups.map((g) => (
                  <div key={g.category} style={{ marginBottom: 12 }}>
                    <b>{g.description || g.category}</b>
                    <div className="bar"><div style={{ width: Math.min(100, (g.earned_credits * 100) / (g.required_credits || 1)) + "%" }} /></div>
                    <div className="muted">{g.earned_credits} / {g.required_credits} credits · {g.remaining_credits} remaining</div>
                  </div>
                ))}
                <h2 style={{ marginTop: 18 }}>Completed required courses ({data.required_completed.length})</h2>
                <p className="muted">{data.required_completed.map((c) => c.course_code).join(", ")}</p>
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}
