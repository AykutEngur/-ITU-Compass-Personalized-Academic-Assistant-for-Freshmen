"use client";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";

const GRADES = ["AA", "BA+", "BA", "BB+", "BB", "CB+", "CB", "CC+", "CC", "DC+", "DC", "DD+", "DD", "FF", "VF"];

function semesters() {
  const year = new Date().getFullYear();
  const list = [];
  for (let y = year; y >= year - 6; y--) {
    list.push(`${y} Fall`, `${y} Summer`, `${y} Spring`);
  }
  return list;
}

export default function CompletedCourses({ curriculumId }) {
  const [records, setRecords] = useState([]);
  const [courses, setCourses] = useState([]);
  const [form, setForm] = useState({ course_code: "", semester: "", letter_grade: "" });
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState(null);
  const [retake, setRetake] = useState(null);

  function load() {
    api("/api/profile/courses").then(setRecords).catch(() => {});
    if (curriculumId) api("/api/planner/courses").then(setCourses).catch(() => setCourses([]));
  }

  useEffect(load, [curriculumId]);

  async function submit(e, confirmRetake = false) {
    if (e) e.preventDefault();
    setError(null);
    try {
      const body = JSON.stringify({ ...form, confirm_retake: confirmRetake });
      const data = editing
        ? await api(`/api/profile/courses/${editing}`, { method: "PUT", body })
        : await api("/api/profile/courses", { method: "POST", body });
      setRecords(data);
      setForm({ course_code: "", semester: "", letter_grade: "" });
      setEditing(null);
      setRetake(null);
    } catch (err) {
      if (err.status === 409 && err.detail?.needs_retake_confirmation) {
        setRetake(err.detail.message);
      } else if (err.detail?.field) {
        setError(err.detail);
      } else {
        setError({ message: typeof err.detail === "string" ? err.detail : "Please fill in course, semester and grade" });
      }
    }
  }

  function edit(r) {
    setEditing(r.record_id);
    setForm({ course_code: r.course_code, semester: r.semester, letter_grade: r.letter_grade });
  }

  async function remove(id) {
    if (!window.confirm("Remove this course record? The planner and tracker will no longer use it.")) return;
    setRecords(await api(`/api/profile/courses/${id}`, { method: "DELETE" }));
  }

  if (!curriculumId) {
    return <p className="muted">Save your department and entry year to add completed courses.</p>;
  }

  return (
    <div>
      <form onSubmit={submit} className="row">
        <div style={{ flex: 3 }}>
          <label>Course</label>
          <select aria-label="Course code" value={form.course_code} onChange={(e) => setForm({ ...form, course_code: e.target.value, letter_grade: "" })} className={error?.field === "course_code" ? "invalid" : ""}>
            <option value="">Choose a course</option>
            {courses.map((c) => <option key={c.course_code} value={c.course_code}>{c.course_code} – {c.name}</option>)}
          </select>
        </div>
        <div style={{ flex: 2 }}>
          <label>Semester</label>
          <select aria-label="Semester" value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value })} className={error?.field === "semester" ? "invalid" : ""}>
            <option value="">Semester</option>
            {semesters().map((s) => <option key={s}>{s}</option>)}
          </select>
        </div>
        <div style={{ flex: 1 }}>
          <label>Grade</label>
          <select aria-label="Letter grade" value={form.letter_grade} onChange={(e) => setForm({ ...form, letter_grade: e.target.value })} className={error?.field === "letter_grade" ? "invalid" : ""}>
            <option value="">Grade</option>
            {(courses.find(c => c.course_code === form.course_code)?.category === "NONCREDIT" ? ["BL", "BZ"] : GRADES).map((g) => <option key={g}>{g}</option>)}
          </select>
        </div>
        <div style={{ flex: 1 }}>
          <button className="small-btn primary" style={{ width: "100%", padding: 10 }}>{editing ? "Update" : "Add course"}</button>
        </div>
      </form>
      {error && <div className="field-error" style={{ marginTop: 6 }}>{error.message}</div>}
      {retake && (
        <div className="info" style={{ marginTop: 10 }}>
          {retake}{" "}
          <button className="small-btn primary" onClick={() => submit(null, true)}>Yes, it is a retake</button>{" "}
          <button className="small-btn" onClick={() => setRetake(null)}>Cancel</button>
        </div>
      )}
      <table style={{ marginTop: 14 }}>
        <thead><tr><th>Course</th><th>Semester</th><th>Grade</th><th>Status</th><th></th></tr></thead>
        <tbody>
          {records.length === 0 && <tr><td colSpan={5} className="muted">No completed courses yet.</td></tr>}
          {records.map((r) => (
            <tr key={r.record_id}>
              <td><b>{r.course_code}</b> {r.name}</td>
              <td>{r.semester}</td>
              <td>{r.letter_grade}</td>
              <td><span className={"tag " + (r.status.startsWith("Passed") ? "green" : "red")}>{r.status}</span></td>
              <td style={{ whiteSpace: "nowrap" }}>
                <button className="link-btn" style={{ color: "#1f2f5c" }} onClick={() => edit(r)}>Edit</button>
                <button className="link-btn" onClick={() => remove(r.record_id)}>Remove</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
