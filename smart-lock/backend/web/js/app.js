
/* Nhat Lock Web UI - Client side (part 1: init, login, logout) */
const API_BASE = "/api/v1";
let token = null;
let currentUser = null;
let statusInterval = null;

const els = {
  cardLogin: document.getElementById("cardLogin"),
  cardControl: document.getElementById("cardControl"),
  cardHistory: document.getElementById("cardHistory"),
  cardSettings: document.getElementById("cardSettings"),
  cardUsers: document.getElementById("cardUsers"),
  formLogin: document.getElementById("formLogin"),
  inputUser: document.getElementById("inputUser"),
  inputPass: document.getElementById("inputPass"),
  inputClient: document.getElementById("inputClient"),
  msgLogin: document.getElementById("msgLogin"),
  btnLogout: document.getElementById("btnLogout"),
  userDisplay: document.getElementById("userDisplay"),
  modeValue: document.getElementById("modeValue"),
  connStatus: document.getElementById("connStatus"),
  connBadge: document.getElementById("connBadge"),
  inputPin: document.getElementById("inputPin"),
  btnUnlock: document.getElementById("btnUnlock"),
  btnLock: document.getElementById("btnLock"),
  msgPin: document.getElementById("msgPin"),
  resultArea: document.getElementById("resultArea"),
  resultBox: document.getElementById("resultBox"),
  valAlarm: document.getElementById("valAlarm"),
  valDoor: document.getElementById("valDoor"),
  valBolt: document.getElementById("valBolt"),
  valConn: document.getElementById("valConn"),
  historyList: document.getElementById("historyList"),
  usersList: document.getElementById("usersList"),
  settingsMode: document.getElementById("settingsMode"),
  settingsBackend: document.getElementById("settingsBackend"),
  navItems: document.querySelectorAll(".nav-item"),
  navAdmin: document.querySelector(".nav-admin"),
};

function showPage(page) {
  [els.cardLogin, els.cardControl, els.cardHistory, els.cardSettings, els.cardUsers].forEach(c => c.classList.add("hidden"));
  els.navItems.forEach(n => n.classList.remove("active"));
  const active = document.querySelector(`[data-page="${page}"]`);
  if (active) active.classList.add("active");
  if (page === "control") { els.cardControl.classList.remove("hidden"); startStatusPolling(); }
  else { stopStatusPolling(); }
  if (page === "history") { els.cardHistory.classList.remove("hidden"); loadHistory(); }
  if (page === "settings") { els.cardSettings.classList.remove("hidden"); renderSettings(); }
  if (page === "users") { els.cardUsers.classList.remove("hidden"); loadUsers(); }
  if (page === "login") els.cardLogin.classList.remove("hidden");
}

function startStatusPolling() {
  stopStatusPolling();
  fetchStatus();
  statusInterval = setInterval(fetchStatus, 2000);
}
function stopStatusPolling() { if (statusInterval) clearInterval(statusInterval); statusInterval = null; }

async function fetchStatus() {
  try {
    const r = await fetch(`${API_BASE}/device/status`, { headers: authHeader() });
    if (r.status === 401) { handleUnauthorized(); return; }
    if (!r.ok) return;
    const data = await r.json();
    renderStatus(data);
  } catch (e) { setConnUI("offline", "Mat ket noi backend"); }
}

function renderStatus(data) {
  const doorLabel = data.door === "closed" ? "Dong" : data.door === "open" ? "Mo" : "Khong ro";
  const boltLabel = data.bolt_commanded === "locked" ? "Da khoa" : data.bolt_commanded === "unlocked" ? "Da mo khoa" : "Khong ro";
  const connLabel = data.connection === "online" ? "Online" : data.connection === "offline" ? "Ngat ket noi" : "Du lieu cu";
  els.valDoor.textContent = doorLabel;
  els.valBolt.textContent = boltLabel;
  els.valConn.textContent = connLabel;
  els.valAlarm.textContent = data.alarm === "none" ? "Khong" : data.alarm;
  els.modeValue.textContent = data.mode === "hardware" ? "Thuc te" : "Gia lap";
  document.getElementById("modeLabel").style.color = data.mode === "hardware" ? "var(--color-success)" : "var(--color-warning)";
  const badge = els.connBadge;
  badge.textContent = `${data.mode === "hardware" ? "THUC TE" : "GIA LAP"}  ${connLabel}`;
  badge.style.background = data.connection === "online" ? "#DCFCE7" : "#FEE2E2";
  badge.style.color = data.connection === "online" ? "var(--color-success)" : "var(--color-danger)";
  setConnUI(data.connection, data.mode === "hardware" ? "Ket noi Arduino" : "Chay gia lap");
  const offline = data.connection !== "online";
  els.btnUnlock.disabled = offline;
  els.btnLock.disabled = offline;
  els.inputPin.disabled = offline;
}
function setConnUI(status, text) {
  els.connStatus.textContent = text;
  els.connStatus.style.color = status === "online" ? "var(--color-success)" : "var(--color-danger)";
}
function authHeader() { return token ? { "Authorization": `Bearer ${token}` } : {}; }
async function handleLogin(e) {
  e.preventDefault();
  const body = { username: els.inputUser.value, password: els.inputPass.value, client: els.inputClient.value };
  try {
    const r = await fetch(`${API_BASE}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (r.status === 401) { els.msgLogin.textContent = "Sai tai khoan hoac mat khau."; return; }
    if (!r.ok) { els.msgLogin.textContent = "Dang nhap that bai."; return; }
    const data = await r.json();
    token = data.access_token;
    currentUser = data.user;
    els.userDisplay.textContent = `${currentUser.username} (${currentUser.role})`;
    if (currentUser.role === "admin") els.navAdmin.style.display = "block";
    showPage("control");
  } catch (e) { els.msgLogin.textContent = "Khong ket noi duoc backend."; }
}
function handleLogout() {
  stopStatusPolling();
  fetch(`${API_BASE}/auth/logout`, { method: "POST", headers: authHeader() }).catch(() => {});
  token = null; currentUser = null;
  els.inputUser.value = ""; els.inputPass.value = ""; els.msgLogin.textContent = "";
  els.navAdmin.style.display = "none";
  showPage("login");
}
async function handleUnlock() {
  const pin = els.inputPin.value.trim();
  if (!pin || !/^\d{4,8}$/.test(pin)) { els.msgPin.textContent = "PIN phai co 4-8 chu so."; return; }
  const requestId = crypto.randomUUID ? crypto.randomUUID() : Date.now().toString();
  els.msgPin.textContent = "Dang gui lenh..."; els.resultArea.style.display = "none";
  try {
    const r = await fetch(`${API_BASE}/device/unlock`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeader() }, body: JSON.stringify({ request_id: requestId, pin }) });
    if (r.status === 401) { handleUnauthorized(); return; }
    if (r.status === 409) { els.msgPin.textContent = "He thong dang xu ly lenh khac."; return; }
    if (r.status === 503) { els.msgPin.textContent = "Mat ket noi thiet bi."; return; }
    if (!r.ok) { els.msgPin.textContent = "Loi he thong."; return; }
    pollCommandResult(requestId);
  } catch (e) { els.msgPin.textContent = "Khong ket noi duoc backend."; }
}
async function handleLock() {
  const requestId = crypto.randomUUID ? crypto.randomUUID() : Date.now().toString();
  els.msgPin.textContent = "Dang gui lenh khoa..."; els.resultArea.style.display = "none";
  try {
    const r = await fetch(`${API_BASE}/device/lock`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeader() }, body: JSON.stringify({ request_id: requestId }) });
    if (r.status === 401) { handleUnauthorized(); return; }
    pollCommandResult(requestId);
  } catch (e) { els.msgPin.textContent = "Khong ket noi duoc backend."; }
}
async function pollCommandResult(requestId) {
  for (let i = 0; i < 10; i++) {
    await new Promise(res => setTimeout(res, 500));
    try {
      const r = await fetch(`${API_BASE}/commands/${requestId}`, { headers: authHeader() });
      if (!r.ok) continue;
      const data = await r.json();
      showResult(data);
      if (data.status !== "pending") break;
    } catch (e) { /* ignore */ }
  }
}
function showResult(data) {

async function loadHistory() {
  els.historyList.textContent = "Dang tai...";
  try {
    const r = await fetch(`${API_BASE}/events?limit=20`, { headers: authHeader() });
    if (!r.ok) { els.historyList.textContent = "Khong tai duoc lich su."; return; }
    const data = await r.json();
    if (!data.items || data.items.length === 0) { els.historyList.innerHTML = "<em>Chua co su kien.</em>"; return; }
    els.historyList.innerHTML = data.items.map(e => `
      <div style="padding:8px 0; border-bottom:1px solid var(--color-border);">
        <div style="font-weight:600">${e.event}</div>
        <div style="font-size:12px;color:var(--color-muted)">${e.source} ${e.actor_id ? "(actor: "+e.actor_id+")" : ""} ${e.timestamp}</div>
      </div>
    `).join("");
  } catch (e) { els.historyList.textContent = "Loi tai lich su."; }
}
async function renderSettings() {
  try {
    const r = await fetch(`${API_BASE}/device/status`, { headers: authHeader() });
    if (r.ok) { const d = await r.json(); els.settingsMode.textContent = d.mode === "hardware" ? "Thuc te" : "Gia lap"; els.settingsBackend.textContent = window.location.origin; }
  } catch (e) {}
}
async function loadUsers() {
  els.usersList.textContent = "Dang tai...";
  try {
    const r = await fetch(`${API_BASE}/users`, { headers: authHeader() });
    if (!r.ok) { els.usersList.textContent = "Khong tai duoc danh sach nguoi dung."; return; }
    const data = await r.json();
    if (!data.items || data.items.length === 0) { els.usersList.innerHTML = "<em>Chua co nguoi dung.</em>"; return; }
    els.usersList.innerHTML = data.items.map(u => `<div style="padding:8px 0; border-bottom:1px solid var(--color-border);"><strong>${u.username}</strong> <span style="color:var(--color-muted)">(${u.role})</span></div>`).join("");
  } catch (e) { els.usersList.textContent = "Loi tai nguoi dung."; }
}
function handleUnauthorized() { token = null; currentUser = null; stopStatusPolling(); showPage("login"); els.msgLogin.textContent = "Het phien, vui long dang nhap lai."; }
els.formLogin.addEventListener("submit", handleLogin);
els.btnLogout.addEventListener("click", handleLogout);
els.btnUnlock.addEventListener("click", handleUnlock);
els.btnLock.addEventListener("click", handleLock);
els.navItems.forEach(n => n.addEventListener("click", (e) => { e.preventDefault(); showPage(n.dataset.page); }));
els.inputPin.addEventListener("input", () => { els.msgPin.textContent = ""; els.resultArea.style.display = "none"; });
showPage("login");
  els.resultArea.style.display = "block";
  const box = els.resultBox;
  box.className = "result-box";
  if (data.status === "succeeded") { box.classList.add("success"); box.textContent = `Thanh cong: ${data.code || ""} - ${data.message || ""}`; els.msgPin.textContent = ""; els.inputPin.value = ""; }
  else if (data.status === "failed") { box.classList.add("error"); box.textContent = `That bai: ${data.code || ""} - ${data.message || ""}`; els.msgPin.textContent = ""; els.inputPin.value = ""; }
  else if (data.status === "timed_out") { box.classList.add("error"); box.textContent = "Het han lenh (timeout)."; }
  else { box.classList.add("pending"); box.textContent = "Dang xu ly..."; }
}