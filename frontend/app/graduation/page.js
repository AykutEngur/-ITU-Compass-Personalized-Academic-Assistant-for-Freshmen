"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";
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
              <h2>Graduation progress</h2>
              <div className="big">{data.completion_percent}%</div>
              <div className="bar"><div style={{ width: data.completion_percent + "%" }} /></div>
              <div className="muted">{data.earned_credits} of {data.required_credits} credits earned</div>
              {data.all_requirements_met
                ? <div className="success" style={{ marginTop: 10 }}>{data.notice}</div>
                : data.required_credits > 0 && data.earned_credits >= data.required_credits && <div className="muted">Shown as 99% because a required course or an elective group is still missing.</div>}
              {data.earned_credits === 0 && <div className="info" style={{ marginTop: 10 }}>You have not added any completed courses yet. <a href="/profile">Add them on your profile</a>.</div>}
            </div>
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
