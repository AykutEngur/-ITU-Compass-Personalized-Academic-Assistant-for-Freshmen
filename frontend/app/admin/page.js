"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken, getUser } from "../../lib/api";
import NavBar from "../components/NavBar";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const STATUS_TAG = { ACTIVE: "green", FAILED: "red", SUPERSEDED: "yellow", ARCHIVED: "", UPLOADED: "" };
const EMPTY_DOC = {
  title: "", document_type: "REGULATION", version: "", publication_date: "", official_url: "",
  entry_year_from: "", entry_year_to: "", applicability_scope: "UNIVERSITY", department_codes: "",
};

function Documents() {
  const [docs, setDocs] = useState([]);
  const [form, setForm] = useState(EMPTY_DOC);
  const [file, setFile] = useState(null);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  function load() {
    api("/api/admin/documents").then(setDocs);
  }
  useEffect(load, []);

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function upload(e) {
    e.preventDefault();
    setErrors({});
    setMessage("");
    setBusy(true);
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.append(k, v));
    if (file) body.append("file", file);
    let res;
    try {
      res = await fetch(API_URL + "/api/admin/documents", { method: "POST", headers: { Authorization: `Bearer ${getToken()}` }, body });
    } catch (e) {
      setBusy(false);
      setMessage("Cannot reach the server, please try again later");
      return;
    }
    if (res.status === 401) {
      sessionStorage.clear();
      sessionStorage.setItem("flash", "Your session has expired");
      window.location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({}));
    setBusy(false);
    if (!res.ok) {
      setErrors(data.detail?.errors || {});
      setMessage(data.detail?.message || "Upload failed");
      return;
    }
    setMessage(data.status === "ACTIVE" ? `Uploaded and indexed (${data.chunks} passages).` : `Uploaded, but processing failed: ${data.failure_reason}`);
    setForm(EMPTY_DOC);
    setFile(null);
    load();
  }

  async function action(id, kind) {
    if (kind === "archive" && !window.confirm("Archive this document? It will no longer be used in answers.")) return;
    try {
      await api(`/api/admin/documents/${id}/${kind}`, { method: "POST" });
    } catch (err) {
      setMessage(err.detail);
    }
    load();
  }

  const err = (f) => errors[f] && <div className="field-error">{errors[f]}</div>;

  return (
    <div className="grid2" style={{ gridTemplateColumns: "1fr 1.6fr" }}>
      <form className="box" onSubmit={upload}>
        <h2>Upload a document</h2>
        {message && <div className="info">{message}</div>}
        <label>PDF file</label>
        <input aria-label="PDF document" type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0])} />
        {err("file")}
        <label>Title</label>
        <input aria-label="Title" name="title" value={form.title} onChange={change} className={errors.title ? "invalid" : ""} />
        {err("title")}
        <div className="row">
          <div>
            <label>Type</label>
            <select aria-label="Document type" name="document_type" value={form.document_type} onChange={change}>
              {["REGULATION", "CURRICULUM", "CALENDAR", "DIRECTIVE", "OTHER"].map((t) => <option key={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label>Version</label>
            <input aria-label="Version" name="version" value={form.version} onChange={change} className={errors.version ? "invalid" : ""} />
            {err("version")}
          </div>
        </div>
        <label>Publication date</label>
        <input aria-label="Publication date" name="publication_date" type="date" value={form.publication_date} onChange={change} className={errors.publication_date ? "invalid" : ""} />
        {err("publication_date")}
        <label>Official URL</label>
        <input aria-label="Official URL" name="official_url" value={form.official_url} onChange={change} className={errors.official_url ? "invalid" : ""} />
        {err("official_url")}
        <div className="row">
          <div>
            <label>Entry years from</label>
            <input aria-label="Entry year from" name="entry_year_from" value={form.entry_year_from} onChange={change} placeholder="any" />
          </div>
          <div>
            <label>to</label>
            <input aria-label="Entry year to" name="entry_year_to" value={form.entry_year_to} onChange={change} placeholder="open" />
            {err("entry_year_to")}
          </div>
        </div>
        <label>Applies to</label>
        <select aria-label="Applicability scope" name="applicability_scope" value={form.applicability_scope} onChange={change}>
          <option value="UNIVERSITY">University-wide</option>
          <option value="DEPARTMENT">Specific departments</option>
        </select>
        {form.applicability_scope === "DEPARTMENT" && (
          <>
            <label>Department codes (comma separated)</label>
            <input aria-label="Department codes" name="department_codes" value={form.department_codes} onChange={change} placeholder="ISE, BLG" className={errors.department_codes ? "invalid" : ""} />
            {err("department_codes")}
          </>
        )}
        <button className="btn" disabled={busy}>{busy ? "Uploading and indexing..." : "Upload"}</button>
      </form>
      <div className="box">
        <h2>Documents</h2>
        <table>
          <thead><tr><th>Title</th><th>Version</th><th>Scope</th><th>Status</th><th></th></tr></thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.document_id}>
                <td><a href={d.official_url} target="_blank" rel="noreferrer">{d.title}</a><div className="muted">{d.document_type}</div></td>
                <td>{d.version}</td>
                <td className="muted">{d.applicability_scope === "UNIVERSITY" ? "University" : d.departments.join(", ")}</td>
                <td>
                  <span className={"tag " + STATUS_TAG[d.status]}>{d.status}</span><div className="muted">{d.indexed_pages} indexed sections · {d.chunks} chunks</div>
                  {d.failure_reason && <div className="field-error">{d.failure_reason}</div>}
                </td>
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="small-btn" onClick={() => {
                    setForm({...EMPTY_DOC, title:d.title, document_type:d.document_type, applicability_scope:d.applicability_scope,
                      department_codes:d.departments.join(","), entry_year_from:d.entry_year_from ?? "", entry_year_to:d.entry_year_to ?? ""});
                    setFile(null);
                    setErrors({});
                    const input = document.querySelector('input[type="file"]');
                    input.value = "";
                    input.focus();
                    setMessage("Select a new PDF and enter its version, date and official URL.");
                  }}>Upload new version</button>{" "}
                  {d.status === "FAILED" && <button className="small-btn" onClick={() => action(d.document_id, "retry")}>Retry</button>}{" "}
                  {d.status !== "ARCHIVED" && <button className="small-btn danger" onClick={() => action(d.document_id, "archive")}>Archive</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Faculty() {
  const empty = { name: "", title: "", department_code: "ISE", research_areas: "", publications: "", official_url: "", last_verified_at: "" };
  const [list, setList] = useState([]);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");

  function load() {
    api("/api/admin/faculty").then(setList);
  }
  useEffect(load, []);

  async function add(e) {
    e.preventDefault();
    setError("");
    try {
      const pubs = form.publications.split("\n").filter((x) => x.trim()).map(t => form.original?.find(p => p.title === t) || {title:t});
      const {original, faculty_id, ...fields} = form;
      await api("/api/admin/faculty" + (faculty_id ? "/" + faculty_id : ""), { method: faculty_id ? "PUT" : "POST", body: JSON.stringify({ ...fields, publications: pubs }) });
      setForm(empty);
      load();
    } catch (err) {
      setError(typeof err.detail === "string" ? err.detail : "Please check the fields");
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this faculty profile?")) return;
    await api(`/api/admin/faculty/${id}`, { method: "DELETE" });
    load();
  }

  const ch = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  return (
    <div className="grid2" style={{ gridTemplateColumns: "1fr 1.6fr" }}>
      <form className="box" onSubmit={add}>
        <h2>{form.faculty_id ? "Edit" : "Add"} faculty profile</h2>
        {error && <div className="alert">{error}</div>}
        <label>Name</label><input aria-label="Name" name="name" value={form.name} onChange={ch} />
        <div className="row">
          <div><label>Title</label><input aria-label="Title" name="title" value={form.title} onChange={ch} placeholder="Prof. Dr." /></div>
          <div><label>Department</label><input aria-label="Department" name="department_code" value={form.department_code} onChange={ch} /></div>
        </div>
        <label>Research areas (comma separated)</label><input aria-label="Research areas" name="research_areas" value={form.research_areas} onChange={ch} />
        <label>Publications or projects (one per line)</label><textarea aria-label="Publications" name="publications" rows={3} value={form.publications} onChange={ch} />
        <label>Official profile URL</label><input aria-label="Official URL" name="official_url" value={form.official_url} onChange={ch} />
        <label>Last verified</label><input aria-label="Last verified" name="last_verified_at" type="date" value={form.last_verified_at} onChange={ch} />
        <button className="btn">Save profile</button>{form.faculty_id && <button type="button" onClick={() => setForm(empty)}>Cancel</button>}
      </form>
      <div className="box">
        <h2>Faculty profiles ({list.length})</h2>
        <ul className="list">
          {list.map((f) => (
            <li key={f.faculty_id}>
              <span><b>{f.title} {f.name}</b> · {f.department_code}<div className="muted">{f.research_areas.join(", ")}</div></span>
              <button className="link-btn" onClick={() => {
                setForm({...f, research_areas:f.research_areas.join(", "), original:f.publications, publications:f.publications.map(p => p.title).join("\n")});
                document.querySelector('input[name="name"]').focus();
              }}>Edit</button><button className="link-btn" onClick={() => remove(f.faculty_id)}>Delete</button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Curricula() {
  const [list, setList] = useState([]);
  const [json, setJson] = useState("");
  const [editing, setEditing] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function edit(id) {
    setError("");
    setMessage("");
    try {
      const data = await api(`/api/admin/curricula/${id}`);
      setJson(JSON.stringify(data, null, 2));
      setEditing(id);
    } catch (err) {
      setError(err.detail);
    }
  }

  function cancelEdit() {
    setEditing(null);
    setJson("");
  }

  function load() {
    api("/api/admin/curricula").then(setList);
  }
  useEffect(load, []);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setMessage("");
    let data;
    try {
      data = JSON.parse(json);
    } catch {
      setError("This is not valid JSON");
      return;
    }
    try {
      if (editing) {
        await api(`/api/admin/curricula/${editing}`, { method: "PUT", body: JSON.stringify(data) });
        setMessage("Changes saved. The planner and tracker use them immediately.");
      } else {
        await api("/api/admin/curricula", { method: "POST", body: JSON.stringify(data) });
        setMessage("Curriculum version saved.");
      }
      setJson("");
      setEditing(null);
      load();
    } catch (err) {
      setError(err.detail);
    }
  }

  return (
    <div className="grid2" style={{ gridTemplateColumns: "1.4fr 1fr" }}>
      <form className="box" onSubmit={submit}>
        <h2>{editing ? `Edit curriculum version ${editing} (JSON)` : "Add curriculum version (JSON)"}</h2>
        <p className="muted">Courses, prerequisites and graduation requirements. Cycles, unknown courses and overlapping entry years are rejected.</p>
        {message && <div className="success">{message}</div>}
        {error && <div className="alert">{error}</div>}
        <textarea aria-label="Curriculum JSON" rows={14} value={json} onChange={(e) => setJson(e.target.value)} style={{ fontFamily: "monospace", fontSize: 13 }} />
        <button className="btn">{editing ? "Validate and save changes" : "Validate and save"}</button>
        {editing && <button type="button" className="small-btn" style={{ marginTop: 8 }} onClick={cancelEdit}>Cancel editing</button>}
      </form>
      <div className="box">
        <h2>Curriculum versions</h2>
        <ul className="list">
          {list.map((v) => (
            <li key={v.curriculum_version_id}>
              <span>{v.department_code} · entry years {v.entry_year_from}–{v.entry_year_to || ""}</span>
              <span>
                {v.is_validated && <span className="tag green">validated</span>}{" "}
                <button className="link-btn" onClick={() => edit(v.curriculum_version_id)}>Edit</button>
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Events() {
  const empty = { title: "", start_date: "", end_date: "", link: "" };
  const [list, setList] = useState([]);
  const [form, setForm] = useState(empty);
  const [errors, setErrors] = useState({});

  function load() {
    api("/api/admin/events").then(setList);
  }
  useEffect(load, []);

  async function add(e) {
    e.preventDefault();
    setErrors({});
    try {
      await api("/api/admin/events" + (form.event_id ? "/" + form.event_id : ""), { method: form.event_id ? "PUT" : "POST", body: JSON.stringify(form) });
      setForm(empty);
      load();
    } catch (err) {
      setErrors(err.detail?.errors || err.errors || {});
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this event?")) return;
    await api(`/api/admin/events/${id}`, { method: "DELETE" });
    load();
  }

  const ch = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  return (
    <div className="grid2" style={{ gridTemplateColumns: "1fr 1.6fr" }}>
      <form className="box" onSubmit={add}>
        <h2>{form.event_id ? "Edit" : "Add"} academic event</h2>
        <label>Title</label><input aria-label="Title" name="title" value={form.title} onChange={ch} />
        {errors.title && <div className="field-error">{errors.title}</div>}
        <div className="row">
          <div><label>Start</label><input aria-label="Date" type="date" name="start_date" value={form.start_date} onChange={ch} /></div>
          <div><label>End</label><input aria-label="Date" type="date" name="end_date" value={form.end_date} onChange={ch} /></div>
        </div>
        {(errors.start_date || errors.end_date) && <div className="field-error">{errors.start_date || errors.end_date}</div>}
        <label>Link (optional)</label><input aria-label="Link" name="link" value={form.link} onChange={ch} />{errors.link && <div role="alert">{errors.link}</div>}
        <button className="btn">Save event</button>{form.event_id && <button type="button" onClick={() => setForm(empty)}>Cancel</button>}
      </form>
      <div className="box">
        <h2>Events</h2>
        <ul className="list">
          {list.map((e) => (
            <li key={e.event_id}>
              <span>{e.title}<div className="muted">{e.start_date} – {e.end_date}</div></span>
              <button className="link-btn" onClick={() => { setForm({...e, link:e.link || ""}); document.querySelector('input[name="title"]').focus(); }}>Edit</button><button className="link-btn" onClick={() => remove(e.event_id)}>Delete</button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

const TABS = { documents: ["Documents", Documents], curricula: ["Curricula", Curricula], faculty: ["Faculty profiles", Faculty], events: ["Academic events", Events] };

export default function AdminPage() {
  const router = useRouter();
  const [tab, setTab] = useState("documents");
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getToken()) return router.replace("/login");
    if (getUser()?.role !== "ADMIN") return router.replace("/dashboard");
    api("/api/admin/overview").then(setOverview).catch((e) => setError(e.detail));
  }, [router]);

  const Current = TABS[tab][1];

  return (
    <>
      <NavBar />
      <div className="wide">
        {error && <div className="alert">{error}</div>}
        {overview && (
          <p className="muted">
            {overview.student_accounts} student accounts · {overview.documents} documents · {overview.faculty_profiles} faculty profiles
          </p>
        )}
        <div className="row" style={{ marginBottom: 16, flexWrap: "wrap" }}>
          {Object.entries(TABS).map(([key, [label]]) => (
            <button key={key} aria-pressed={tab === key} className={"small-btn" + (tab === key ? " primary" : "")} style={{ flex: 0, whiteSpace: "nowrap" }} onClick={() => setTab(key)}>{label}</button>
          ))}
        </div>
        {overview && <Current />}
      </div>
    </>
  );
}
