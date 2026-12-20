# Giao thức Serial USB — Backend <-> Arduino UNO R4 Minima

## Cấu hình
- Baudrate: 115200
- Ký tự kết thúc: newline (`\n`)
- Mỗi dòng là một đối tượng JSON duy nhất.
- Backend tạo `id`, firmware phản hồi đúng `id`.
- Serial **không** in văn bản debug ngoài JSON.

## Backend -> Arduino (lenh dieu khien)
```json
{"id":"c1","cmd":"unlock","pin":"123456"}
{"id":"c2","cmd":"lock"}
{"id":"c3","cmd":"status"}
{"id":"c4","cmd":"change_pin","old_pin":"123456","new_pin":"654321"}
```

## Arduino -> Backend (ket qua xu ly)
```json
{"type":"result","id":"c1","ok":true,"code":"UNLOCKED","door":"closed","bolt_commanded":"unlocked"}
{"type":"result","id":"c2","ok":false,"code":"DOOR_OPEN","door":"open"}
```

## Arduino -> Backend (din h ky / khi trang thai thay doi)
```json
{"type":"telemetry","door":"closed","bolt_commanded":"locked","failed_attempts":0,"lockout_remaining_s":0,"distance_outside_cm":80,"distance_inside_cm":null,"alarm":"none"}
{"type":"event","event":"AUTH_FAILED","source":"KEYPAD"}
```

## Result code toi thieu
UNLOCKED, LOCKED, STATUS, PIN_CHANGED, AUTH_FAILED, LOCKOUT, DOOR_OPEN, INVALID_COMMAND, INVALID_PIN_FORMAT

## Gioi han
- Payload toi da 384 byte
- ID toi da 36 ky tu
- Kiem tra chuoi va kich thước truoc khi thuc thi
- Xu ly loi JSON khong treo loop
- Co the su dung ArduinoJson phù hợp kiem tra bo mo phong va R4