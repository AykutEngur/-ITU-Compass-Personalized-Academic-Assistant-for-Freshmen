"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "../../lib/api";
import {pageLink} from "../../lib/links.mjs";
import { formatDate } from "../../lib/dates.mjs";
import NavBar from "../components/NavBar";

const EXAMPLES = [
  "Staj yapabilmek için kaç kredi gerekli?",
  "Final sınavları ne zaman?",
  "Mezun olmama kaç kredim kaldı?",
  "Makine öğrenmesi çalışan hocalar kimler?",
  "Ortalamam düşerse ne olur?",
];

function Assistant() {
  const params = useSearchParams();
  const [conversations, setConversations] = useState([]);
  const [current, setCurrent] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [savedIds, setSavedIds] = useState([]);
  const [understood, setUnderstood] = useState({});
  const bottom = useRef(null);

  function loadList() {
    api("/api/conversations").then(setConversations).catch(() => {});
  }

  async function open(id) {
    setError("");
    try {
      const data = await api(`/api/conversations/${id}`);
      setCurrent(id);
      setMessages(data.messages);
    } catch (e) {
      setCurrent(null);
      setMessages([]);
      loadList();
      setError(e.detail);
    }
  }

  useEffect(() => {
    loadList();
    const c = params.get("c");
    if (c) open(Number(c));
  }, []);

  useEffect(() => {
    if (messages.length) bottom.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages]);

  function newConversation() {
    setCurrent(null);
    setMessages([]);
    setError("");
  }

  async function send(e, preset) {
    e?.preventDefault();
    const text = preset ?? question;
    if (loading) return;
    if (text.trim().length < 3) {
      setError("Enter at least three characters.");
      return;
    }
    setError("");
    setLoading(true);
    setMessages((m) => [...m, { message_id: "tmp", sender: "STUDENT", content: text, citations: [] }]);
    setQuestion("");
    try {
      const data = await api("/api/assistant/ask", { method: "POST", body: JSON.stringify({ question: text, conversation_id: current }) });
      if (data.stored === false && data.reply.evidence_status === "SERVICE_ERROR") {
        await open(data.conversation_id);
        setError(data.reply.content);
        loadList();
      } else if (data.stored === false) {
        // UC-04 A3: nothing was stored; the question stays in the input field.
        setMessages((m) => [...m.filter((x) => x.message_id !== "tmp"), { ...data.reply, message_id: "notice" }]);
        setQuestion(text);
      } else {
        const conv = await api(`/api/conversations/${data.conversation_id}`);
        setCurrent(data.conversation_id);
        setMessages(conv.messages);
        if (data.understood_as) setUnderstood((u) => ({ ...u, [data.reply.message_id]: data.understood_as }));
        loadList();
      }
    } catch (err) {
      setMessages((m) => m.filter((x) => x.message_id !== "tmp"));
      setQuestion(text);
      setError(err.detail);
    }
    setLoading(false);
  }

  async function saveAnswer(msg, index) {
    const q = messages[index - 1]?.content || "Answer";
    try {
      await api("/api/saved-items", {
        method: "POST",
        body: JSON.stringify({
          item_type: "ANSWER",
          title: q.slice(0, 120),
          data: { message_id: msg.message_id, conversation_id: current, question: q, answer: msg.content, citations: msg.citations },
        }),
      });
      setSavedIds([...savedIds, msg.message_id]);
    } catch (err) {
      setError(err.detail);
    }
  }

  return (
    <>
      <NavBar />
      <div className="wide">
        <div className="chat">
          <div className="box convs">
            <button className="small-btn primary" style={{ width: "100%", textAlign: "center", marginBottom: 10 }} onClick={newConversation}>+ New conversation</button>
            {conversations.length === 0 && <p className="muted">No conversations yet.</p>}
            {conversations.map((c) => (
              <button key={c.conversation_id} className={c.conversation_id === current ? "active" : ""} onClick={() => open(c.conversation_id)}>
                {c.title} <small>{formatDate(c.last_activity)}</small>
              </button>
            ))}
          </div>
          <div className="box chat-main">
            <h2>Academic assistant <span className="ai-badge">✦ AI</span></h2>
            <p className="muted">Ask about internships, course rules and key dates. View the <a target="_blank" rel="noreferrer" href="https://www.sis.itu.edu.tr/TR/mevzuat/lisans-yonetmelik.php">undergraduate regulations</a> and <a target="_blank" rel="noreferrer" href="https://www.takvim.sis.itu.edu.tr/AkademikTakvim/TR/akademik-takvim/index.php?takvimadi=15">calendar</a>.</p>
            <div className="messages">
              {messages.length === 0 && (
                <div className="empty">
                  <p className="muted">Ask in your own words, in Turkish or English. The AI works out what you mean, looks it up in ITU documents, your own record and the faculty directory, and searches ITU web sites when those have no answer. It cites what it used.</p>
                  <div className="chips">
                    {EXAMPLES.map((q) => <button key={q} type="button" className="chip" disabled={loading} onClick={() => send(null, q)}>{q}</button>)}
                  </div>
                </div>
              )}
              {messages.map((m, i) => (
                <div key={m.message_id + "-" + i} className={"msg " + (m.sender === "STUDENT" ? "student" : "assistant")}>
                  {understood[m.message_id] && <div className="understood">✦ Understood as: {understood[m.message_id]}</div>}
                  {m.evidence_status === "WEB" && <div className="understood">🌐 Not in the indexed documents: found by searching ITU web sites. Check the linked page.</div>}
                  {m.content}
                  {m.evidence_status === "PROFILE_INCOMPLETE" && <> <a href="/profile">Open your profile</a></>}
                  {m.sender === "ASSISTANT" && m.citations?.length > 0 && (
                    <div className="citations">
                      <b>Sources</b>
                      {m.citations.map(c => c.excerpts?.length && c.pages.length ? <details key={c.document_id}>
                        <summary>Check the original wording · {c.title}</summary>
                        {c.excerpts.map((x,i) => <blockquote key={i}>{c.location === "event" ? "Calendar" : (c.location || "page") + " " + x.page} · {x.text}</blockquote>)}
                      </details> : null)}
                      {m.citations.filter((c) => !c.pages.length).map((c) => (
                        <a key={c.document_id} href={c.official_url} target={c.location === "web" ? "_blank" : undefined} rel="noreferrer">[{(c.numbers || [c.number]).join(", ")}] {c.title}</a>
                      ))}
                      {m.citations.flatMap((c) => c.pages.map((page) => (
                        <a key={c.document_id + "-" + page} href={c.location && c.location !== "page" ? c.official_url : pageLink(c.official_url, page)} target="_blank" rel="noreferrer">
                          [{(c.numbers || [c.number]).join(", ")}] {c.title} · {c.version} · {c.location === "event" ? "Calendar" : (c.location || "page") + " " + page}
                        </a>
                      )))}
                    </div>
                  )}
                  {m.sender === "ASSISTANT" && (
                    <div className="notice">
                      Answers do not replace official academic advising.
                      {m.evidence_status === "SUPPORTED" && (
                        savedIds.includes(m.message_id)
                          ? <span className="tag green" style={{ marginLeft: 8 }}>Saved</span>
                          : <button className="small-btn" style={{ marginLeft: 8 }} onClick={() => saveAnswer(m, i)}>Save the answer</button>
                      )}
                    </div>
                  )}
                </div>
              ))}
              {loading && <div className="msg assistant thinking">✦ Reading your question and checking sources<span className="dots"><i /><i /><i /></span></div>}
              <div ref={bottom} />
            </div>
            {error && <div className="alert" style={{ marginTop: 10 }}>{error}</div>}
            <form onSubmit={send} className="row" style={{ marginTop: 12 }}>
              <div style={{ flex: 5 }}>
                <input aria-label="Academic question" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask an academic question..." maxLength={1000} />
              </div>
              <div style={{ flex: 1 }}>
                <button className="btn" style={{ marginTop: 0 }} disabled={loading}>Send</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </>
  );
}

export default function AssistantPage() {
  return (
    <Suspense>
      <Assistant />
    </Suspense>
  );
}
