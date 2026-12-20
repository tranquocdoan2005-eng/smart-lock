# Bang dau day - Nhat Lock Firmware

| Linh kiem | Chan R4 Minima (thuc te) | Chan Wokwi / Mega (mo phong) | Ghi nho |
|-----------|--------------------------|------------------------------|---------|
| Servo 9g | D9 | D9 | Nguon servo phai du, khong lay tu 5V Arduino neu dong ap lon |
| Buzzer | D8 | D8 | |
| Den Do (Khoa) | D7 | D7 | |
| Den Xanh (Mo) | D6 | D6 | |
| Den Vang (Doi PIN/Khoa tam) | D5 | D5 | |
| HC-SR04 Ngoai TRIG | D4 | D4 | |
| HC-SR04 Ngoai ECHO | D3 | D3 | |
| HC-SR04 Trong TRIG | D2 | D2 | |
| HC-SR04 Trong ECHO | D1 | D1 | Neu sot chan, sua lai |
| MC-38 Cong tac cua | A0 | A0 | Xac nhan extremne (LOW=dong, HIGH=mo) |
| Keypad Hang 1 | A1 | A1 | |
| Keypad Hang 2 | A2 | A2 | |
| Keypad Hang 3 | A3 | A3 | |
| Keypad Hang 4 | A4 | A4 | |
| Keypad Cot 1 | A5 | A5 | |
| Keypad Cot 2 | D0 | D0 | |
| Keypad Cot 3 | D1 | D1 | |
| Keypad Cot 4 | D2 | D2 | Trang bi dot ngat voi HC-SR04 Trong ECHO, sua neu trung |
| LCD1602 SDA | SDA | SDA | |
| LCD1602 SCL | SCL | SCL | |

## Giai thich
- Ban thuc te R4 Minima dung USB Serial tach D0/D1.
- Wokwi co the su dung bo Mega de mo phong du chan.
- Mo mapping theo bo khi chuyen giua mo phong va thuc te.
- Khong su dung D0/D1 cho Serial debug vi chung la USB Serial cua R4.