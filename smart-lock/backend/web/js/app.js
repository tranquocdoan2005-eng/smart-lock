/* SmartLock Web Admin — Application controller */
(() => {
  const api = window.SmartLockAPI;

  const PAGE_META = {
    dashboard: { title: "Tổng quan", sub: "Theo dõi trạng thái khóa thông minh theo thời gian thực" },
    control: { title: "Điều khiển cửa", sub: "Mở khóa bằng mã PIN, khóa cửa và xem cảm biến" },
    history: { title: "Lịch sử sự kiện", sub: "Tra cứu, lọc và xuất nhật ký hoạt động" },
    pin: { title: "Đổi mã PIN", sub: "Cập nhật mã PIN mở khóa trên thiết bị" },
    users: { title: "Quản lý người dùng", sub: "Thêm, phân quyền, đặt lại mật khẩu và xóa tài khoản" },
    serial: { title: "Thiết bị & Serial", sub: "Quản lý kết nối cổng COM Arduino và trạng thái thiết bị" },
    commands: { title: "Nhật ký lệnh", sub: "Theo dõi kết quả thực thi các lệnh điều khiển" },
    settings: { title: "Cài đặt hệ thống", sub: "Thông tin backend và cấu hình hiển thị" },
  };

  let currentUser = null;
  let currentPage = "dashboard";
  let pollTimer = null;
  let pollMs = Number(localStorage.getItem("smartlock_poll_ms") || 2000);
  let lastStatus = null;
  let eventsCursor = null;
  let confirmCallback = null;

  const $ = (id) => document.getElementById(id);

  function escapeHtml(val) {
    return String(val ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function formatTime(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleString("vi-VN", { hour12: false });
    } catch (_) {
      return iso;
    }
  }

  function uuid() {
    if (crypto && crypto.randomUUID) return crypto.randomUUID();
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
    });
  }

  function toast(message, type = "info") {
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    $("toastContainer").appendChild(el);
    setTimeout(() => el.remove(), 3500);
  }

  function setMsg(id, text, type = "error") {
    const el = $(id);
    if (!el) return;
    el.textContent = text || "";
    el.className = `msg ${text ? type : ""}`;
  }

  function openConfirm(title, message, onOk) {
    $("confirmTitle").textContent = title;
    $("confirmMessage").textContent = message;
    confirmCallback = onOk;
    $("confirmModal").classList.remove("hidden");
  }

  function closeConfirm() {
    confirmCallback = null;
    $("confirmModal").classList.add("hidden");
  }

  function isAdmin() {
    return currentUser && currentUser.role === "admin";
  }

  function setAuthView(view) {
    $("authShell").classList.remove("hidden");
    $("appShell").classList.add("hidden");
    $("cardLogin").classList.toggle("hidden", view !== "login");
    $("cardRegister").classList.toggle("hidden", view !== "register");
  }

  function showApp() {
    $("authShell").classList.add("hidden");
    $("appShell").classList.remove("hidden");
    $("userDisplay").textContent = currentUser.username;
    $("userRoleBadge").textContent = currentUser.role;
    $("userAvatar").textContent = currentUser.username.slice(0, 1).toUpperCase();
    $("sidebarRoleLabel").textContent = isAdmin() ? "Admin Portal" : "Operator Portal";
    document.querySelectorAll(".nav-admin-only").forEach((el) => {
      el.classList.toggle("hidden", !isAdmin());
    });
    $("pollIntervalSelect").value = String(pollMs);
    navigate("dashboard");
    startPolling();
  }

  function navigate(page) {
    const adminPages = ["users", "serial", "commands", "settings"];
    if (adminPages.includes(page) && !isAdmin()) {
      page = "dashboard";
    }
    currentPage = page;
    document.querySelectorAll(".page").forEach((p) => p.classList.add("hidden"));
    const target = $(`page-${page}`);
    if (target) target.classList.remove("hidden");

    document.querySelectorAll(".nav-item").forEach((item) => {
      item.classList.toggle("active", item.dataset.page === page);
    });

    const meta = PAGE_META[page] || PAGE_META.dashboard;
    $("pageTitle").textContent = meta.title;
    $("pageSubtitle").textContent = meta.sub;

    closeSidebar();

    if (page === "dashboard") { refreshStatus(); refreshStats(); loadRecentEvents(); }
    if (page === "control") refreshStatus();
    if (page === "history") loadEvents(true);
    if (page === "users") loadUsers();
    if (page === "serial") { loadSerialPorts(); refreshStatus(); }
    if (page === "commands") loadCommands();
    if (page === "settings") checkHealth();
  }

  function closeSidebar() {
    $("sidebar").classList.remove("open");
    $("sidebarBackdrop").classList.remove("open");
  }

  function startPolling() {
    stopPolling();
    if (!currentUser || pollMs <= 0) return;
    pollTimer = setInterval(() => {
      if (!currentUser) return;
      refreshStatus();
      if (currentPage === "dashboard") {
        refreshStats();
        loadRecentEvents();
      }
    }, pollMs);
  }

  function stopPolling() {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
  }

  function logoutWithReason(reason = "") {
    stopPolling();
    api.setToken(null);
    currentUser = null;
    lastStatus = null;
    $("inputPass").value = "";
    setAuthView("login");
    setMsg("msgLogin", reason, reason ? "error" : "");
  }

  api.setUnauthorizedHandler(() => {
    logoutWithReason("Phiên đã hết hạn. Vui lòng đăng nhập lại.");
  });

  /* ---------- Auth ---------- */
  async function handleLogin(e) {
    e.preventDefault();
    const username = $("inputUser").value.trim();
    const password = $("inputPass").value;
    if (!username || !password) {
      setMsg("msgLogin", "Vui lòng nhập đầy đủ tài khoản và mật khẩu.", "error");
      return;
    }
    const btn = $("btnLoginSubmit");
    btn.disabled = true;
    setMsg("msgLogin", "");
    try {
      const data = await api.post("/auth/login", { username, password, client: "WEB" });
      api.setToken(data.access_token);
      currentUser = data.user;
      $("inputPass").value = "";
      toast(`Chào mừng ${currentUser.username}!`, "success");
      showApp();
    } catch (err) {
      setMsg("msgLogin", err.message || "Sai tài khoản hoặc mật khẩu.", "error");
    } finally {
      btn.disabled = false;
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    const username = $("regUser").value.trim();
    const password = $("regPass").value;
    const confirmPassword = $("regConfirmPass").value;
    if (username.length < 3) {
      setMsg("msgRegister", "Tài khoản phải tối thiểu 3 ký tự.", "error");
      return;
    }
    if (password.length < 6) {
      setMsg("msgRegister", "Mật khẩu phải tối thiểu 6 ký tự.", "error");
      return;
    }
    if (password !== confirmPassword) {
      setMsg("msgRegister", "Mật khẩu nhập lại không khớp.", "error");
      return;
    }
    const btn = $("btnRegisterSubmit");
    btn.disabled = true;
    setMsg("msgRegister", "");
    try {
      await api.post("/auth/register", {
        username, password, confirm_password: confirmPassword, client: "WEB",
      });
      $("regUser").value = "";
      $("regPass").value = "";
      $("regConfirmPass").value = "";
      $("inputUser").value = username;
      $("inputPass").value = "";
      setAuthView("login");
      setMsg("msgLogin", "Đăng ký thành công! Vui lòng đăng nhập.", "success");
      toast("Đăng ký thành công. Hãy đăng nhập để tiếp tục.", "success");
    } catch (err) {
      setMsg("msgRegister", err.message || "Đăng ký thất bại.", "error");
    } finally {
      btn.disabled = false;
    }
  }

  function handleLogout() {
    api.post("/auth/logout").catch(() => {});
    logoutWithReason("");
    toast("Đã đăng xuất.", "info");
  }

  /* ---------- Status & Dashboard ---------- */
  async function refreshStatus() {
    if (!currentUser) return;
    try {
      const s = await api.get("/device/status");
      lastStatus = s;
      renderStatus(s);
    } catch (_) {
      $("sidebarDot").className = "dot offline";
      $("sidebarConnText").textContent = "Mất kết nối backend";
      $("connBadge").className = "badge danger";
      $("connBadge").textContent = "OFFLINE";
    }
  }

  function renderStatus(s) {
    const isOnline = s.connection === "online";
    const isHw = s.mode === "hardware";
    const doorText = s.door === "closed" ? "Đóng" : s.door === "open" ? "Mở" : "Không rõ";
    const boltText = s.bolt_commanded === "locked" ? "Đã khóa" : s.bolt_commanded === "unlocked" ? "Đang mở" : "Không rõ";
    const connText = isOnline ? "ONLINE" : s.connection === "stale" ? "DỮ LIỆU CŨ" : "OFFLINE";
    const alarmText = !s.alarm || s.alarm === "none" ? "Bình thường" : s.alarm;

    $("modeBadge").className = `badge ${isHw ? "success" : "warning"}`;
    $("modeBadge").textContent = isHw ? "THỰC TẾ" : "GIẢ LẬP";
    $("connBadge").className = `badge ${isOnline ? "success" : "danger"}`;
    $("connBadge").textContent = connText;
    $("sidebarDot").className = `dot ${isOnline ? "online" : "offline"}`;
    $("sidebarConnText").textContent = isOnline ? (isHw ? "Arduino đang kết nối" : "Mock đang hoạt động") : "Thiết bị ngoại tuyến";

    // Dashboard KPI
    $("kpiDoor").textContent = doorText;
    $("kpiBolt").textContent = boltText;
    $("kpiAlarm").textContent = alarmText;
    $("kpiFailed").textContent = `${s.failed_attempts || 0} lần nhập sai`;
    $("kpiLockout").textContent = s.lockout_remaining_s > 0 ? `Khóa tạm còn ${s.lockout_remaining_s}s` : "Không khóa tạm";
    $("kpiUpdated").textContent = `Cập nhật: ${formatTime(s.updated_at)}`;
    $("mockNotice").classList.toggle("hidden", isHw);

    // Control page
    $("valDoor").textContent = doorText;
    $("valBolt").textContent = boltText;
    $("valConn").textContent = connText;
    $("valAlarm").textContent = alarmText;
    $("valDistOut").textContent = s.distance_outside_cm != null ? `${s.distance_outside_cm} cm` : "—";
    $("valDistIn").textContent = s.distance_inside_cm != null ? `${s.distance_inside_cm} cm` : "—";

    const lockedOut = s.lockout_remaining_s > 0;
    const lockoutBanner = $("lockoutBanner");
    lockoutBanner.classList.toggle("hidden", !lockedOut);
    if (lockedOut) {
      lockoutBanner.textContent = `Thiết bị đang tạm khóa do nhập sai PIN nhiều lần. Thử lại sau ${s.lockout_remaining_s} giây.`;
    }
    const disableCtrl = !isOnline || lockedOut;
    $("btnUnlock").disabled = disableCtrl;
    $("btnLock").disabled = disableCtrl || s.door === "open";
    $("inputPin").disabled = disableCtrl;

    // Serial device info
    $("infoDeviceId").textContent = s.device_id || "door-01";
    $("infoMode").textContent = isHw ? "Hardware (Arduino)" : "Mock (Giả lập)";
    $("infoConn").textContent = connText;
    $("infoUpdatedAt").textContent = formatTime(s.updated_at);
  }

  async function refreshStats() {
    if (!isAdmin()) return;
    try {
      const st = await api.get("/admin/stats");
      $("kpiUsers").textContent = st.total_users;
      $("kpiUsersSub").textContent = `${st.admin_users} Admin / ${st.operator_users} Operator`;
      $("kpiEventsToday").textContent = st.events_today;
      $("kpiEventsTotal").textContent = `Tổng: ${st.total_events}`;
      $("kpiCommands").textContent = `${st.succeeded_commands} / ${st.failed_commands}`;
      $("kpiCommandsTotal").textContent = `Tổng lệnh: ${st.total_commands}`;
    } catch (_) {}
  }

  async function loadRecentEvents() {
    try {
      const data = await api.get("/events?limit=6");
      const tbody = $("recentEventsBody");
      if (!data.items || data.items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty">Chưa có sự kiện nào.</td></tr>';
        return;
      }
      tbody.innerHTML = data.items.map((e) => `
        <tr>
          <td>${escapeHtml(formatTime(e.timestamp))}</td>
          <td>${escapeHtml(e.event)}</td>
          <td><span class="badge primary">${escapeHtml(e.source)}</span></td>
          <td>${escapeHtml(e.actor_id || "—")}</td>
        </tr>
      `).join("");
    } catch (_) {}
  }

  /* ---------- Device Control ---------- */
  function showCommandResult(res) {
    const box = $("resultBox");
    box.classList.remove("hidden", "success", "error", "pending");
    if (res.status === "succeeded") {
      box.classList.add("success");
      box.textContent = `Thành công: ${res.code || ""} ${res.message ? "— " + res.message : ""}`;
    } else if (res.status === "failed" || res.status === "timed_out") {
      box.classList.add("error");
      box.textContent = `Thất bại: ${res.code || ""} ${res.message ? "— " + res.message : ""}`;
    } else {
      box.classList.add("pending");
      box.textContent = "Đang xử lý lệnh...";
    }
  }

  async function pollCommand(requestId) {
    for (let i = 0; i < 12; i++) {
      await new Promise((r) => setTimeout(r, 400));
      try {
        const res = await api.get(`/commands/${requestId}`);
        showCommandResult(res);
        if (res.status !== "pending") {
          refreshStatus();
          return res;
        }
      } catch (_) {}
    }
    return null;
  }

  async function handleUnlock() {
    const pin = $("inputPin").value.trim();
    if (!/^\d{4,8}$/.test(pin)) {
      setMsg("msgPin", "Mã PIN phải gồm 4–8 chữ số.", "error");
      return;
    }
    setMsg("msgPin", "");
    const requestId = uuid();
    try {
      await api.post("/device/unlock", { request_id: requestId, pin });
      $("inputPin").value = "";
      showCommandResult({ status: "pending" });
      await pollCommand(requestId);
    } catch (err) {
      setMsg("msgPin", err.message, "error");
    }
  }

  async function handleLock() {
    setMsg("msgPin", "");
    const requestId = uuid();
    try {
      await api.post("/device/lock", { request_id: requestId });
      showCommandResult({ status: "pending" });
      await pollCommand(requestId);
    } catch (err) {
      setMsg("msgPin", err.message, "error");
    }
  }

  async function handleChangePin(e) {
    e.preventDefault();
    const oldPin = $("oldPin").value.trim();
    const newPin = $("newPin").value.trim();
    const confirmNew = $("confirmNewPin").value.trim();
    if (!/^\d{4,8}$/.test(oldPin) || !/^\d{4,8}$/.test(newPin)) {
      setMsg("msgChangePin", "Mã PIN phải gồm 4–8 chữ số.", "error");
      return;
    }
    if (newPin !== confirmNew) {
      setMsg("msgChangePin", "PIN mới nhập lại không khớp.", "error");
      return;
    }
    const btn = $("btnChangePin");
    btn.disabled = true;
    setMsg("msgChangePin", "");
    const requestId = uuid();
    try {
      await api.post("/device/change-pin", { request_id: requestId, old_pin: oldPin, new_pin: newPin });
      const res = await pollCommand(requestId);
      if (res && res.status === "succeeded") {
        setMsg("msgChangePin", "Đổi mã PIN thành công!", "success");
        toast("Đã cập nhật mã PIN.", "success");
        $("formChangePin").reset();
      } else {
        setMsg("msgChangePin", (res && res.message) || "Đổi mã PIN thất bại.", "error");
      }
    } catch (err) {
      setMsg("msgChangePin", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  }

  /* ---------- History Events ---------- */
  async function loadEvents(reset = true) {
    if (reset) eventsCursor = null;
    const params = new URLSearchParams({ limit: "30" });
    const src = $("eventSource").value;
    const q = $("eventSearch").value.trim();
    if (src) params.set("source", src);
    if (q) params.set("q", q);
    if (!reset && eventsCursor) params.set("before_id", eventsCursor);

    const tbody = $("eventsBody");
    if (reset) tbody.innerHTML = '<tr><td colspan="5" class="empty">Đang tải...</td></tr>';
    try {
      const data = await api.get(`/events?${params.toString()}`);
      eventsCursor = data.next_cursor;
      const rows = (data.items || []).map((e) => `
        <tr>
          <td>${escapeHtml(formatTime(e.timestamp))}</td>
          <td>${escapeHtml(e.event)}</td>
          <td><span class="badge primary">${escapeHtml(e.source)}</span></td>
          <td>${escapeHtml(e.actor_id || "—")}</td>
          <td class="mono">${escapeHtml(e.request_id || "—")}</td>
        </tr>
      `).join("");
      if (reset) {
        tbody.innerHTML = rows || '<tr><td colspan="5" class="empty">Không có sự kiện phù hợp.</td></tr>';
      } else if (rows) {
        tbody.insertAdjacentHTML("beforeend", rows);
      }
      $("btnEventsMore").classList.toggle("hidden", !eventsCursor);
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  async function exportEvents() {
    const params = new URLSearchParams();
    const src = $("eventSource").value;
    const q = $("eventSearch").value.trim();
    if (src) params.set("source", src);
    if (q) params.set("q", q);
    try {
      await api.download(`/events/export?${params.toString()}`, "smartlock_events.csv");
      toast("Đã xuất file smartlock_events.csv.", "success");
    } catch (err) {
      toast(err.message, "error");
    }
  }

  /* ---------- Users (Admin) ---------- */
  async function loadUsers() {
    if (!isAdmin()) return;
    const q = $("userSearch").value.trim();
    const tbody = $("usersBody");
    tbody.innerHTML = '<tr><td colspan="4" class="empty">Đang tải...</td></tr>';
    try {
      const data = await api.get(`/users${q ? `?q=${encodeURIComponent(q)}` : ""}`);
      const items = data.items || [];
      if (items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty">Không tìm thấy người dùng nào.</td></tr>';
        return;
      }
      tbody.innerHTML = items.map((u) => {
        const isSelf = currentUser && u.username === currentUser.username;
        return `
          <tr>
            <td><strong>${escapeHtml(u.username)}</strong> ${isSelf ? '<span class="badge primary">Bạn</span>' : ""}</td>
            <td><span class="badge ${u.role === "admin" ? "warning" : "success"}">${escapeHtml(u.role.toUpperCase())}</span></td>
            <td>${escapeHtml(formatTime(u.created_at))}</td>
            <td class="text-right">
              <button class="btn btn-outline btn-xs" data-edit-user='${escapeHtml(JSON.stringify(u))}'>Sửa</button>
              <button class="btn btn-danger btn-xs" data-del-id="${escapeHtml(u.id)}" data-del-name="${escapeHtml(u.username)}" ${isSelf ? "disabled" : ""}>Xóa</button>
            </td>
          </tr>
        `;
      }).join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  function openUserModal(user = null) {
    setMsg("msgUserModal", "");
    $("formUserModal").reset();
    if (user) {
      $("userModalTitle").textContent = `Sửa người dùng: ${user.username}`;
      $("modalUserId").value = user.id;
      $("modalUsername").value = user.username;
      $("modalUsername").disabled = true;
      $("modalRole").value = user.role;
      $("modalPassword").required = false;
      $("modalPasswordLabel").textContent = "Mật khẩu mới (để trống nếu giữ nguyên)";
    } else {
      $("userModalTitle").textContent = "Thêm người dùng mới";
      $("modalUserId").value = "";
      $("modalUsername").disabled = false;
      $("modalRole").value = "operator";
      $("modalPassword").required = true;
      $("modalPasswordLabel").textContent = "Mật khẩu (tối thiểu 6 ký tự)";
    }
    $("userModal").classList.remove("hidden");
  }

  function closeUserModal() {
    $("userModal").classList.add("hidden");
  }

  async function handleSaveUser(e) {
    e.preventDefault();
    const id = $("modalUserId").value;
    const username = $("modalUsername").value.trim();
    const role = $("modalRole").value;
    const password = $("modalPassword").value;
    setMsg("msgUserModal", "");
    try {
      if (id) {
        const body = { role };
        if (password) {
          if (password.length < 6) {
            setMsg("msgUserModal", "Mật khẩu phải tối thiểu 6 ký tự.", "error");
            return;
          }
          body.password = password;
        }
        await api.patch(`/users/${id}`, body);
        toast("Đã cập nhật người dùng.", "success");
      } else {
        if (!username || password.length < 6) {
          setMsg("msgUserModal", "Nhập tên tài khoản và mật khẩu tối thiểu 6 ký tự.", "error");
          return;
        }
        await api.post("/users", { username, password, role });
        toast(`Đã thêm tài khoản ${username}.`, "success");
      }
      closeUserModal();
      loadUsers();
      refreshStats();
    } catch (err) {
      setMsg("msgUserModal", err.message, "error");
    }
  }

  /* ---------- Serial (Admin) ---------- */
  async function loadSerialPorts() {
    if (!isAdmin()) return;
    try {
      const data = await api.get("/serial/ports");
      const sel = $("serialPortSelect");
      const ports = data.items || [];
      sel.innerHTML = ports.length
        ? ports.map((p) => `<option value="${escapeHtml(p.port)}">${escapeHtml(p.port)} — ${escapeHtml(p.description)}</option>`).join("")
        : '<option value="">Không tìm thấy cổng COM</option>';
    } catch (err) {
      setMsg("msgSerial", err.message, "error");
    }
  }

  async function handleSerialConnect() {
    const port = $("serialPortSelect").value || "MOCK";
    const baudrate = Number($("serialBaudSelect").value) || 115200;
    try {
      const res = await api.post("/serial/connect", { port, baudrate });
      setMsg("msgSerial", `Đã kết nối (${res.port} — chế độ ${res.mode}).`, "success");
      toast("Đã kết nối thiết bị.", "success");
      refreshStatus();
    } catch (err) {
      setMsg("msgSerial", err.message, "error");
    }
  }

  async function handleSerialDisconnect() {
    try {
      await api.post("/serial/disconnect");
      setMsg("msgSerial", "Đã ngắt kết nối thiết bị.", "success");
      toast("Đã ngắt kết nối thiết bị.", "info");
      refreshStatus();
    } catch (err) {
      setMsg("msgSerial", err.message, "error");
    }
  }

  /* ---------- Commands (Admin) ---------- */
  async function loadCommands() {
    if (!isAdmin()) return;
    const status = $("cmdStatusFilter").value;
    const tbody = $("commandsBody");
    tbody.innerHTML = '<tr><td colspan="6" class="empty">Đang tải...</td></tr>';
    try {
      const data = await api.get(`/commands?limit=50${status ? `&status=${encodeURIComponent(status)}` : ""}`);
      const items = data.items || [];
      if (items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">Chưa có lệnh nào.</td></tr>';
        return;
      }
      tbody.innerHTML = items.map((c) => {
        const cls = c.status === "succeeded" ? "success" : c.status === "pending" ? "primary" : "danger";
        return `
          <tr>
            <td>${escapeHtml(formatTime(c.created_at))}</td>
            <td><strong>${escapeHtml(c.cmd)}</strong></td>
            <td><span class="badge ${cls}">${escapeHtml(c.status)}</span></td>
            <td class="mono">${escapeHtml(c.code || "—")}</td>
            <td>${escapeHtml(c.message || "—")}</td>
            <td class="mono">${escapeHtml(c.id)}</td>
          </tr>
        `;
      }).join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  /* ---------- Settings ---------- */
  async function checkHealth() {
    $("settingsBackend").textContent = window.location.origin;
    try {
      const h = await api.get("/health");
      $("settingsHealth").textContent = h.status === "ok" ? "Hoạt động tốt" : h.status;
      $("settingsVersion").textContent = h.version || "—";
      $("settingsMode").textContent = h.mode === "hardware" ? "Hardware (Arduino)" : "Mock (Giả lập)";
    } catch (err) {
      $("settingsHealth").textContent = "Lỗi kết nối";
    }
  }

  /* ---------- Wire Events ---------- */
  function bindEvents() {
    // Auth
    $("formLogin").addEventListener("submit", handleLogin);
    $("formRegister").addEventListener("submit", handleRegister);
    $("linkToRegister").addEventListener("click", (e) => { e.preventDefault(); setMsg("msgRegister", ""); setAuthView("register"); });
    $("linkToLogin").addEventListener("click", (e) => { e.preventDefault(); setMsg("msgLogin", ""); setAuthView("login"); });
    $("btnLogout").addEventListener("click", handleLogout);

    // Password toggles
    document.querySelectorAll(".btn-eye").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = $(btn.dataset.toggle);
        if (input) input.type = input.type === "password" ? "text" : "password";
      });
    });

    // Navigation
    document.querySelectorAll(".nav-item").forEach((item) => {
      item.addEventListener("click", (e) => {
        e.preventDefault();
        navigate(item.dataset.page);
      });
    });
    document.querySelectorAll("[data-nav]").forEach((btn) => {
      btn.addEventListener("click", () => navigate(btn.dataset.nav));
    });
    $("btnMenu").addEventListener("click", () => {
      $("sidebar").classList.toggle("open");
      $("sidebarBackdrop").classList.toggle("open");
    });
    $("sidebarBackdrop").addEventListener("click", closeSidebar);

    // Control & PIN
    $("btnUnlock").addEventListener("click", handleUnlock);
    $("btnLock").addEventListener("click", handleLock);
    $("inputPin").addEventListener("keydown", (e) => { if (e.key === "Enter") handleUnlock(); });
    $("formChangePin").addEventListener("submit", handleChangePin);

    // Events
    $("btnEventFilter").addEventListener("click", () => loadEvents(true));
    $("eventSource").addEventListener("change", () => loadEvents(true));
    $("eventSearch").addEventListener("keydown", (e) => { if (e.key === "Enter") loadEvents(true); });
    $("btnEventsMore").addEventListener("click", () => loadEvents(false));
    $("btnEventExport").addEventListener("click", exportEvents);

    // Users
    $("btnUserSearch").addEventListener("click", loadUsers);
    $("userSearch").addEventListener("keydown", (e) => { if (e.key === "Enter") loadUsers(); });
    $("btnOpenAddUser").addEventListener("click", () => openUserModal(null));
    $("btnCloseUserModal").addEventListener("click", closeUserModal);
    $("btnCancelUserModal").addEventListener("click", closeUserModal);
    $("formUserModal").addEventListener("submit", handleSaveUser);
    $("usersBody").addEventListener("click", (e) => {
      const editBtn = e.target.closest("[data-edit-user]");
      if (editBtn) {
        openUserModal(JSON.parse(editBtn.dataset.editUser));
        return;
      }
      const delBtn = e.target.closest("[data-del-id]");
      if (delBtn && !delBtn.disabled) {
        const id = delBtn.dataset.delId;
        const name = delBtn.dataset.delName;
        openConfirm("Xóa người dùng", `Bạn chắc chắn muốn xóa tài khoản "${name}"?`, async () => {
          try {
            await api.del(`/users/${id}`);
            toast(`Đã xóa tài khoản ${name}.`, "success");
            loadUsers();
            refreshStats();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }
    });

    // Confirm modal
    $("btnConfirmCancel").addEventListener("click", closeConfirm);
    $("btnConfirmOk").addEventListener("click", async () => {
      const fn = confirmCallback;
      closeConfirm();
      if (fn) await fn();
    });

    // Serial
    $("btnRefreshPorts").addEventListener("click", loadSerialPorts);
    $("btnSerialConnect").addEventListener("click", handleSerialConnect);
    $("btnSerialDisconnect").addEventListener("click", handleSerialDisconnect);

    // Commands
    $("cmdStatusFilter").addEventListener("change", loadCommands);
    $("btnCmdRefresh").addEventListener("click", loadCommands);

    // Settings
    $("btnCheckHealth").addEventListener("click", checkHealth);
    $("pollIntervalSelect").addEventListener("change", (e) => {
      pollMs = Number(e.target.value);
      localStorage.setItem("smartlock_poll_ms", String(pollMs));
      startPolling();
      toast("Đã lưu chu kỳ cập nhật.", "success");
    });
  }

  bindEvents();
  setAuthView("login");
})();
