/* SmartLock Web Admin — API client */
const API_BASE = "/api/v1";

window.SmartLockAPI = (() => {
  let token = null;
  let onUnauthorized = null;

  function setToken(t) { token = t; }
  function getToken() { return token; }
  function setUnauthorizedHandler(fn) { onUnauthorized = fn; }

  function headers(extra = {}) {
    const h = { Accept: "application/json", ...extra };
    if (token) h.Authorization = `Bearer ${token}`;
    return h;
  }

  async function request(method, path, body = null) {
    const opts = { method, headers: headers(body !== null ? { "Content-Type": "application/json" } : {}) };
    if (body !== null) opts.body = JSON.stringify(body);
    const res = await fetch(`${API_BASE}${path}`, opts);
    if (res.status === 401 && path !== "/auth/login" && path !== "/auth/register") {
      if (onUnauthorized) onUnauthorized();
      throw new Error("Phiên đã hết hạn. Vui lòng đăng nhập lại.");
    }
    if (res.status === 204) return null;
    let data = null;
    try { data = await res.json(); } catch (_) { data = null; }
    if (!res.ok) {
      const msg = (data && data.detail) || `Lỗi máy chủ (HTTP ${res.status}).`;
      const err = new Error(msg);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  async function download(path, filename) {
    const res = await fetch(`${API_BASE}${path}`, { headers: headers() });
    if (res.status === 401) {
      if (onUnauthorized) onUnauthorized();
      throw new Error("Phiên đã hết hạn.");
    }
    if (!res.ok) throw new Error(`Không tải được file (HTTP ${res.status}).`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  return {
    API_BASE,
    setToken,
    getToken,
    setUnauthorizedHandler,
    get: (path) => request("GET", path),
    post: (path, body) => request("POST", path, body),
    patch: (path, body) => request("PATCH", path, body),
    del: (path) => request("DELETE", path),
    download,
  };
})();
