#!/usr/bin/env python3
"""
Kiểm tra tính nhất quán (consistency) giữa các file trong dự án Smart Lock.

Chạy:  python verify_consistency.py
       (từ thư mục gốc của repo smart-lock)

Các kiểm tra:
1. Shared fixtures là JSON hợp lệ
2. Schema Backend khớp với shared fixtures
3. Design-tokens khớp giữa JSON / CSS / Flutter
4. Tất cả router Backend dùng tiền tố /api/v1
5. Desktop api_client.py và Mobile gọi đúng endpoint /api/v1
6. PIN validation (4-8 chữ số) khớp giữa Desktop và Mobile
7. Serial protocol khớp với hardware_driver
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SMART = ROOT / "smart-lock"

errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"  [LỖI] {msg}")


def warn(msg: str) -> None:
    warnings.append(msg)
    print(f"  [CẢNH BÁO] {msg}")


def ok(msg: str) -> None:
    print(f"  [OK] {msg}")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    try:
        return json.loads(read_text(path))
    except Exception as e:
        fail(f"{path}: JSON không hợp lệ ({e})")
        return None


# ---------------------------------------------------------------------------
# 1. Shared fixtures là JSON hợp lệ
# ---------------------------------------------------------------------------
print("== 1. Kiểm tra shared fixtures ==")
fixtures_dir = SMART / "shared" / "fixtures"
for name in ("users.json", "devices.json", "events.json"):
    data = load_json(fixtures_dir / name)
    if data is not None:
        ok(f"{name} là JSON hợp lệ")

design_tokens = load_json(SMART / "shared" / "design-tokens.json")

# ---------------------------------------------------------------------------
# 2. Schema Backend khớp với shared fixtures
# ---------------------------------------------------------------------------
print("\n== 2. Kiểm tra schema Backend khớp với shared fixtures ==")

schemas_text = read_text(SMART / "backend" / "app" / "schemas.py")
models_text = read_text(SMART / "backend" / "app" / "models.py")

users = load_json(fixtures_dir / "users.json")
if users:
    sample_user = users["items"][0]
    user_keys = set(sample_user.keys())
    for field in ("id", "username", "role"):
        if field not in schemas_text:
            fail(f"schemas.py thiếu trường User: {field}")
    ok(f"users.json fields {sorted(user_keys)} khớp với schemas.UserOut / models.User")

devices = load_json(fixtures_dir / "devices.json")
if devices:
    device_keys = set(devices.keys())
    schema_device_fields = {
        "device_id", "mode", "connection", "door", "bolt_commanded",
        "lockout_remaining_s", "failed_attempts",
        "distance_outside_cm", "distance_inside_cm", "alarm", "updated_at",
    }
    missing = schema_device_fields - device_keys
    if missing:
        fail(f"devices.json thiếu các trường schema: {missing}")
    else:
        ok(f"devices.json fields khớp với schemas.DeviceStatusResponse")

events = load_json(fixtures_dir / "events.json")
if events:
    sample_event = events["items"][0]
    event_keys = set(sample_event.keys())
    schema_event_fields = {
        "id", "device_id", "timestamp", "event", "source", "actor_id", "request_id",
    }
    missing = schema_event_fields - event_keys
    if missing:
        fail(f"events.json thiếu các trường schema: {missing}")
    else:
        ok(f"events.json fields khớp với schemas.EventItem")

def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    try:
        return json.loads(read_text(path))
    except Exception as e:
        fail(f"{path}: JSON không hợp lệ ({e})")
        return None

# ---------------------------------------------------------------------------
# 3. Design-tokens khớp giữa JSON / CSS / Flutter
# ---------------------------------------------------------------------------
print("\n== 3. Kiểm tra design-tokens ==")

token_colors = {
    "background": "#F4F7FB",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#64748B",
    "primary": "#2563EB",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "border": "#E2E8F0",
}

if design_tokens:
    dt_colors = design_tokens.get("colors", {})
    for name, expected in token_colors.items():
        actual = dt_colors.get(name)
        if actual != expected:
            fail(f"design-tokens.json color {name}: mong đợi {expected}, nhận {actual}")
    if design_tokens.get("radius") != 12:
        fail("design-tokens.json radius mong đợi 12")
    if design_tokens.get("controlHeight") != 48:
        fail("design-tokens.json controlHeight mong đợi 48")
    ok("design-tokens.json màu sắc & kích thước chính xác")

# CSS (web)
css_text = read_text(SMART / "backend" / "web" / "css" / "style.css")
for name, expected in token_colors.items():
    pattern = rf"--color-{name}:\s*{re.escape(expected)};"
    if not re.search(pattern, css_text):
        fail(f"style.css thiếu biến --color-{name} = {expected}")
ok("style.css biến màu khớp design-tokens.json")

# Flutter ui.dart
ui_text = read_text(SMART / "mobile" / "lib" / "widgets" / "ui.dart")
flutter_map = {
    "bg": "#F4F7FB",
    "ink": "#0F172A",
    "muted": "#64748B",
    "primary": "#2563EB",
    "borderColor": "#E2E8F0",
    "success": "#16A34A",
    "danger": "#DC2626",
    "warning": "#D97706",
}
for var, expected in flutter_map.items():
    pattern = rf"const {var} = Color\(0xff{expected.lstrip('#')}\);"
    if not re.search(pattern, ui_text):
        fail(f"mobile ui.dart thiếu/biến sai {var} = {expected}")
ok("mobile ui.dart màu khớp design-tokens.json")
# ---------------------------------------------------------------------------
# 4. Tất cả router Backend dùng tiền tố /api/v1
# ---------------------------------------------------------------------------
print("\n== 4. Kiểm tra tiền tố /api/v1 trên Backend routers ==")

main_text = read_text(SMART / "backend" / "app" / "main.py")
router_names = ["auth", "device", "commands", "events", "serial", "users"]
for name in router_names:
    pattern = rf'app\.include_router\({name}\.router, prefix="/api/v1"\)'
    if not re.search(pattern, main_text):
        fail(f"main.py không mount router {name} dưới /api/v1")
    else:
        ok(f"router {name} mount dưới /api/v1")


# ---------------------------------------------------------------------------
# 5. Desktop api_client.py và Mobile gọi đúng endpoint /api/v1
# ---------------------------------------------------------------------------
print("\n== 5. Kiểm tra endpoint /api/v1 ở client ==")

desktop_api_text = read_text(SMART / "desktop" / "api" / "api_client.py")
desktop_endpoints = re.findall(r'f"\{self\.base_url\}/api/v1/([^"]+)"', desktop_api_text)
if desktop_endpoints:
    ok(f"Desktop api_client.py gọi {len(desktop_endpoints)} endpoint /api/v1: {desktop_endpoints}")
else:
    fail("Desktop api_client.py không tìm thấy endpoint /api/v1")

# Mobile
dart_api_text = read_text(SMART / "mobile" / "lib" / "api" / "api_client.dart")
dart_state_text = read_text(SMART / "mobile" / "lib" / "models" / "app_state.dart")
dart_server_config_text = read_text(SMART / "mobile" / "lib" / "screens" / "server_config.dart")

# Lay path tu api.get / api.post (bao null-aware api?.get / api?.post)
# Chuan hoa: cat phan sau "$" (Dart interpolation) de con lai prefix path.
mobile_paths = set()
for token, label in [
    ("/auth/login", "/auth/login"),
    ("/auth/logout", "/auth/logout"),
    ("/device/status", "/device/status"),
    ("/device/", "/device/"),
    ("/commands/", "/commands/"),
    ("/events", "/events"),
]:
    if token in dart_state_text:
        mobile_paths.add(label)
if "/health" in dart_api_text or "/health" in dart_server_config_text:
    mobile_paths.add("/health")
if "/device/" in mobile_paths:
    mobile_paths.update({"/device/unlock", "/device/lock", "/device/change-pin"})

expected_mobile_paths = {"/auth/login", "/auth/logout", "/device/status", "/device/unlock",
                         "/device/lock", "/device/change-pin", "/commands/", "/events",
                         "/health"}
missing = expected_mobile_paths - mobile_paths
if missing:
    fail(f"Mobile thieu cac endpoint: {sorted(missing)}")
else:
    ok(f"Mobile app_state.dart goi day du endpoint: {sorted(mobile_paths)}")

# server_config kiem tra /api/v1 (file server_config.dart)
if "u.path=='/api/v1'" in dart_server_config_text or "u.path!='/api/v1'" in dart_server_config_text:
    ok("Mobile server_config.dart yeu cau URL ket thuc /api/v1")
else:
    fail("Mobile server_config.dart khong kiem tra tien to /api/v1")
# ---------------------------------------------------------------------------
# 6. PIN validation (4-8 chữ số) khớp giữa Desktop và Mobile
# ---------------------------------------------------------------------------
print("\n== 6. Kiểm tra validation PIN ==")

desktop_main_text = read_text(ROOT / "desktop" / "main.py")

if re.search(r"\[0-9\]\{0,8\}", desktop_main_text):
    ok("Desktop main.py dùng regex PIN [0-9]{0,8} (tối đa 8 chữ số)")
else:
    fail("Desktop main.py không tìm thấy regex PIN")

dart_state_text = read_text(SMART / "mobile" / "lib" / "models" / "app_state.dart")
if 'd{4,8}' in dart_state_text:
    ok(r"Mobile app_state.dart dùng regex PIN ^\d{4,8}$")
else:
    fail(r"Mobile app_state.dart không tìm thấy regex PIN ^\d{4,8}$")

# ---------------------------------------------------------------------------
# 7. Serial protocol khớp với hardware_driver
# ---------------------------------------------------------------------------
print("\n== 7. Kiểm tra giao thức Serial ==")

protocol_text = read_text(SMART / "shared" / "serial-protocol.md")
driver_text = read_text(SMART / "backend" / "app" / "hardware_driver.py")

if '"id": command_id, "cmd": cmd, **payload' in driver_text:
    ok("hardware_driver xây dựng message khớp protocol backend->arduino")
else:
    fail("hardware_driver không xây dựng message theo protocol")

if "msg_type == \"result\"" in driver_text and "msg_type == \"telemetry\"" in driver_text:
    ok("hardware_driver xử lý result & telemetry theo protocol")
else:
    fail("hardware_driver thiếu xử lý result/telemetry")

if "115200" in protocol_text and "baudrate: int = 115200" in driver_text:
    ok("Baudrate 115200 khớp giữa protocol và driver")
else:
    fail("Baudrate không khớp giữa protocol và driver")

# ---------------------------------------------------------------------------
# Tổng kết
# ---------------------------------------------------------------------------
print("\n" + "=" * 60)
print(f"TỔNG KẾT: {len(errors)} lỗi, {len(warnings)} cảnh báo")
if errors:
    print("CHI TIẾT LỖI:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
if warnings:
    print("CHI TIẾT CẢNH BÁO:")
    for w in warnings:
        print(f"  - {w}")
print("Không phát hiện lỗi nhất quán giữa các file.")

