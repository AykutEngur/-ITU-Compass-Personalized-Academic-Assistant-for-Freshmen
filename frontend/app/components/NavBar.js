"use client";
import "../compass.css";
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api, clearSession, getUser, getToken } from "../../lib/api";

const STUDENT_LINKS = [
  ["/dashboard", "Dashboard"],
  ["/assistant", "Assistant"],
  ["/planner", "Planner"],
  ["/graduation", "Graduation"],
  ["/supervisors", "Supervisors"],
  ["/profile", "Profile"],
];

export default function NavBar() {
  const router = useRouter();
  const pathname = usePathname();
  const [scope, setScope] = useState("");
  const [user, setUser] = useState(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setUser(getUser());
    if (getUser()?.role === "STUDENT") api("/api/profile").then(p => setScope(p.department?.code || "")).catch(() => {});

  }, [router]);

  async function logout() {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch (e) {}
    clearSession();
    router.push("/login");
  }

  const links = user?.role === "ADMIN" ? [["/admin", "Admin panel"]] : STUDENT_LINKS;

  return (
    <><nav className="nav">
      <div className="logo">ITU <span>Compass</span></div>
      <div className="nav-links">
        {links.map(([href, label]) => (
          <a key={href} href={href} className={pathname === href ? "active" : ""} aria-current={pathname === href ? "page" : undefined}>{label}</a>
        ))}
      </div>
      <div className="right">
        {user && <span className="who">{user.display_name} · {user.role === "ADMIN" ? "Administrator" : "Student"}</span>}
        <button onClick={logout}>Log out</button>
      </div>
    </nav>
    {scope === "SBL" && <div className="demo-banner">ITU credits only · Check partner terms and progression rules under Graduation. <a href="https://obs.itu.edu.tr/public/DersPlan/DersPlanlariList?planTipiKodu=uolp&amp;programKodu=SBL_LS">Official plan</a></div>}
    {scope === "ISE" && <div className="demo-banner">ISE · Sample curriculum. Choose SBL for the ITU portion of the SUNY program.</div>}
    </>
  );
}
