# Nhat Lock - Smart Lock (Nhom 3 nguoi)

## Cau truc kho luu tru
```
smart-lock/
 shared/         # Hop dong (Nguoi 1 quan ly)
 backend/        # Nguoi 1: FastAPI + SQLite + pyserial
 web/            # Nguoi 1: HTML/CSS/JS (duoc phuc vu tu backend)
 firmware/       # Nguoi 1: Arduino sketch + diagram + pin mapping
 mobile/         # Nguoi 2: Flutter
 desktop/        # Nguoi 3: PySide6
 docs/           # Huong dan, anh, ket qua kiem tra
```

## Lenh chay (tu thu muc goc, PowerShell)

```powershell
# 1. Tao moi truong Python
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Cai dat thu vien backend
pip install -r backend/requirements.txt

# 3. Tao tai khoan admin dau tien (KHONG hardcode mat khau)
python -m backend.tools.init_admin

# 4. Chay backend che do mock (mac dinh bind localhost)
$env:DEVICE_MODE="mock"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Chay Desktop (cua so terminal khac)
```powershell
pip install -r desktop/requirements.txt
python -m desktop.main
```

### Chay Mobile (terminal tai mobile/)
```powershell
flutter pub get
flutter run
```

### Chay che do hardware (R4 thuc)
1. Ket noi Arduino UNO R4 Minima qua USB.
2. Dong Serial Monitor truoc khi backend mo cong.
3. Qua Desktop admin (trang Ket noi thiet bi) chon COM va nhan Connect.
4. Chay backend: `$env:DEVICE_MODE="hardware" && python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`

## Luu quang trong
- Web tren may chu: `http://localhost:8000`
- Mobile va may dong doi: `http://<IP-LAN>:8000` (vi du `http://192.168.1.10:8000`)
- Khong nhap `0.0.0.0` lam URL client.
- Chi cho pinh cong 8000 trong mang Private, gioi han mang noi bo.
- HTTP LAN chua ma hoa, chi su dung trong mang thu nghiem tin cay.
- Khong cong khai duong hamm cong khai (ngrok, Cloudflare Tunnel...).

## Bach giao moi lan
- Danh sach file thay doi
- Cach cai chay
- Cau giao mau khong chua bi mat (.env.example)
- Ket qua kiem tra thuc te
- Anh giao dien
- Gioi han con lai