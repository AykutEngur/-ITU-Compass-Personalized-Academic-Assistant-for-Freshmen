const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken() {
  if (typeof window === "undefined") return null;
  return sessionStorage.getItem("token");
}

export function saveSession(data) {
  sessionStorage.setItem("token", data.access_token);
  sessionStorage.setItem("user", JSON.stringify(data.user));
}

export function getUser() {
  if (typeof window === "undefined") return null;
  const user = sessionStorage.getItem("user");
  return user ? JSON.parse(user) : null;
}

export function clearSession() {
  sessionStorage.removeItem("token");
  sessionStorage.removeItem("user");
}

export async function api(path, options = {}) {
  const headers = options.body instanceof FormData ? {} : { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(API_URL + path, { ...options, headers });
  } catch (e) {
    throw { status: 0, detail: "Cannot reach the server, please try again later" };
  }

  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));

  if (res.status === 401 && token) {
    clearSession();
    sessionStorage.setItem("flash", body.detail || "Your session has expired");
    window.location.href = "/login";
  }
  if (!res.ok) throw { status: res.status, detail: body.detail, errors: body.errors || {} };
  return body;
}
