"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import {openLink} from "../../lib/links.mjs";
import { formatRange } from "../../lib/dates.mjs";
import NavBar from "../components/NavBar";

const TYPE_LABEL = { ANSWER: "Answer", COURSE_PLAN: "Course plan", SCENARIO: "What-if", FACULTY_MATCH: "Faculty match" };

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [allEvents, setAllEvents] = useState(false);

  function load() {
    setError("");
    api("/api/dashboard").then(setData).catch((e) => setError(e.detail));
  }

  useEffect(load, []);

  async function remove(id) {
    if (!window.confirm("Remove this saved item?")) return;
    await api(`/api/saved-items/${id}`, { method: "DELETE" });
    load();
  }


  return (
    <>
      <NavBar />
      <div className="wide">
        {error && <div className="alert">{error}</div>}
        {data && (
          <>
            <h1>Welcome, {data.display_name}</h1>
            {!data.profile_complete && (
              <div className="info">Your profile is not complete yet. <a href="/profile">Complete your profile</a> to get personal answers and plans.</div>
            )}
            <div className="grid2">
              <div className="box">
                <h2>Graduation progress</h2>
                {data.progress_error ? (
                  <div className="alert">{data.progress_error} <button className="small-btn" onClick={load}>Retry</button></div>
                ) : data.progress ? (
                  <>
                    <div className="big">{data.progress.completion_percent}%</div>
                    <div className="bar"><div style={{ width: data.progress.completion_percent + "%" }} /></div>
                    <div className="muted">{data.progress.earned_credits} / {data.progress.required_credits} credits · {data.progress.required_remaining} required courses left</div>
                    <p><a href="/graduation">Open graduation tracker</a></p>
                  </>
                ) : (
                  <p className="muted">{data.progress_notice || "Not available until a curriculum version applies to your profile."}</p>
                )}
              </div>
              <div className="box">
                <h2>Upcoming academic events</h2>
                {data.widget_errors?.includes("events") ? <div role="alert">Could not load this section. <button onClick={load}>Retry</button></div> : data.events.length === 0 && <p className="muted">No upcoming events.</p>}
                <ul className="list">
                  {(allEvents ? data.events : data.events.slice(0, 5)).map((e) => (
                    <li key={e.event_id}>
                      <span>{e.link ? <a href={e.link} target="_blank" rel="noreferrer">{e.title}</a> : e.title}</span>
                      <span className="when">{formatRange(e.start_date, e.end_date)}</span>
                    </li>
                  ))}
                </ul>
                {data.events.length > 5 && (
                  <button className="text-btn" onClick={() => setAllEvents(!allEvents)}>
                    {allEvents ? "Show fewer" : `Show all ${data.events.length} events`}
                  </button>
                )}
              </div>
              <div className="box">
                <h2>Recent conversations</h2>
                {data.widget_errors?.includes("recent_conversations") ? <div role="alert">Could not load this section. <button onClick={load}>Retry</button></div> : data.recent_conversations.length === 0 && <p className="muted">No conversations yet. <a href="/assistant">Ask a question</a></p>}
                <ul className="list">
                  {data.recent_conversations.map((c) => (
                    <li key={c.conversation_id}><a href={`/assistant?c=${c.conversation_id}`}>{c.title}</a></li>
                  ))}
                </ul>
              </div>
              <div className="box">
              <h2>Saved items</h2>
              {data.widget_errors?.includes("saved_items") ? <div role="alert">Could not load this section. <button onClick={load}>Retry</button></div> : data.saved_items.length === 0 && <p className="muted">You have no saved items. You can save answers, course plans, what-if scenarios and faculty matches.</p>}
              <ul className="list">
                {data.saved_items.map((s) => (
                  <li key={s.saved_item_id}>
                    <span>
                      <span className="tag">{TYPE_LABEL[s.item_type]}</span>{" "}
                      {openLink(s) ? <a href={openLink(s)} target={s.item_type === "FACULTY_MATCH" ? "_blank" : undefined} rel="noreferrer">{s.title}</a> : s.title}
                    </span>
                    <button className="link-btn" onClick={() => remove(s.saved_item_id)}>Remove</button>
                  </li>
                ))}
              </ul>
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}
