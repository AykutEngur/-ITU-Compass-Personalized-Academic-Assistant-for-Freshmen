"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken, getUser } from "../../lib/api";
import NavBar from "../components/NavBar";
import CompletedCourses from "../components/CompletedCourses";

export default function ProfilePage() {
  const router = useRouter();
  const [departments, setDepartments] = useState([]);
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ department_id: "", entry_year: "", class_level: "", research_interests: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(false);

  const thisYear = new Date().getFullYear();
  const years = [];
  for (let y = thisYear; y >= thisYear - 8; y--) years.push(y);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    if (getUser()?.role === "ADMIN") {
      router.replace("/admin");
      return;
    }
    Promise.all([api("/api/departments"), api("/api/profile")])
      .then(([deps, prof]) => {
        setDepartments(deps);
        fill(prof);
      })
      .catch((err) => setError(err.detail));
  }, [router]);

  function fill(prof) {
    setProfile(prof);
    setForm({
      department_id: prof.department ? prof.department.department_id : "",
      entry_year: prof.entry_year || "",
      class_level: prof.class_level || "",
      research_interests: prof.research_interests || "",
    });
  }

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
    setSaved(false);
  }

  async function save(e) {
    e.preventDefault();
    setError("");
    setErrors({});
    setLoading(true);
    try {
      const body = {
        department_id: Number(form.department_id),
        entry_year: Number(form.entry_year),
        class_level: Number(form.class_level),
        research_interests: form.research_interests,
      };
      const prof = await api("/api/profile", { method: "PUT", body: JSON.stringify(body) });
      fill(prof);
      setSaved(true);
    } catch (err) {
      setErrors(err.errors || {});
      setError(err.detail || "Saving failed, please try again");
    }
    setLoading(false);
  }

  return (
    <>
      <NavBar />
      <div className="wide">
        <div className="grid2" style={{ gridTemplateColumns: "1fr 1.6fr" }}>
        <form className="box" onSubmit={save}>
          <h1>My academic profile</h1>
          {profile?.notice && <div className="info">{profile.notice}</div>}
          {error && <div className="alert">{error}</div>}

          <p className="info">SBL covers ITU semesters 1, 2, 5 and 6 only. ISE is a sample curriculum. Switching plans keeps previous records separate.</p>
          <label>Department</label>
          <select aria-label="Department" name="department_id" value={form.department_id} onChange={change} required className={errors.department_id ? "invalid" : ""}>
            <option value="">Choose your department</option>
            {departments.map((d) => (
              <option key={d.department_id} value={d.department_id}>{d.name} ({d.code})</option>
            ))}
          </select>

          <label>Entry year</label>
          <select aria-label="Entry year" name="entry_year" value={form.entry_year} onChange={change} required className={errors.entry_year ? "invalid" : ""}>
            <option value="">Choose your entry year</option>
            {years.map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
          {errors.entry_year && <div className="field-error">{errors.entry_year}</div>}

          <label>Class level</label>
          <select aria-label="Class level" name="class_level" value={form.class_level} onChange={change} required className={errors.class_level ? "invalid" : ""}>
            <option value="">Choose your class level</option>
            {[1, 2, 3, 4].map((c) => <option key={c} value={c}>{c}</option>)}
          </select>

          <label>Research interests</label>
          <textarea aria-label="Research interests" name="research_interests" rows={3} value={form.research_interests} onChange={change} placeholder="e.g. data analytics, AI in education" />

          {saved && profile?.curriculum && (
            <div className="success">
              Saved. Curriculum: <b>{profile.curriculum.department_code} · entry years {profile.curriculum.entry_year_from}–{profile.curriculum.entry_year_to || ""}</b>
            </div>
          )}
          {saved && !profile?.curriculum && <div className="success">Saved.</div>}

          <button className="btn" disabled={loading}>{loading ? "Saving..." : "Save profile"}</button>
        </form>
        <div className="box">
          <h2>Completed courses</h2>
          <CompletedCourses curriculumId={profile?.curriculum?.curriculum_version_id} />
        </div>
        </div>
      </div>
    </>
  );
}
