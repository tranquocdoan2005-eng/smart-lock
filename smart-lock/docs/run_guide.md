# Huong dan chay tung che do

## Che do Mock (mac dinh)
```powershell
.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python -m backend.tools.init_admin
$env:DEVICE_MODE="mock"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- Du lieu duoc danh dau "DU LIEU GIA LAP", tach khoi du lieu thuc.
- Nguoi 2 va 3 co the su dung mock server de lam song song.

## Che do Hardware (R4 thuc)
1. Ket noi Arduino UNO R4 Minima USB.
2. Dong Serial Monitor truoc khi backend mo cong (tranh tranh cap cong).
3. Chay backend:
   ```powershell
   $env:DEVICE_MODE="hardware"
   python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
   ```
4. Qua Desktop admin: GET serial/ports -> chon COM -> POST connect.

## Bind LAN (cho Mobile ket noi)
- Lay IPv4 WiFi: `ipconfig`
- Chay backend host `0.0.0.0` hoac IP LAN.
- Client dung `http://<IP-LAN>:8000`, KHONG dung `0.0.0.0`.
- Chi mo cong 8000 trong mang Private, tu dong tich cuc firewall.

## Cong cu terminal mock
```powershell
python -m backend.tools.mock_terminal
```
- Lenh: `unlock 123456`, `lock`, `status`, `event AUTH_FAILED`, `exit`.