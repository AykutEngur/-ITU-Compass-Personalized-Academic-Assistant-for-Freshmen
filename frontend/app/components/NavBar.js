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
  const [user, setUser] = useState(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setUser(getUser());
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
      {links.map(([href, label]) => (
        <a key={href} href={href} className={pathname === href ? "active" : ""}>{label}</a>
      ))}
      <div className="right">
        {user && <span>{user.display_name} · {user.role === "ADMIN" ? "Administrator" : "Student"}</span>}
        <span>|</span>
        <button onClick={logout}>Log out</button>
      </div>
    </nav>
    {user?.email?.endsWith("@demo.itucompass.dev") && <div className="demo-banner">Demo account · Courses and events are examples. Confirm academic decisions with ITU.</div>}
    </>
  );
}
