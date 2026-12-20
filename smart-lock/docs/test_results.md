# Ket qua kiem tra (cap nhat sau moi moc)

| Kịch bản | Moi truong | Ket qua mong doi | Ket qua quan sat | Nguoi kiem tra | Trang thai |
|----------|-----------|-----------------|-----------------|----------------|------------|
| Dang nhap dung/sai | Mock | 200 / 401 | | | Chua chay |
| PIN dung/sai | Mock | Mo khoa / Khong mo | | | Chua chay |
| Khoa khi cua mo | Mock | Tu choi (409/DOOR_OPEN) | | | Chua chay |
| Stale (>8s) | Mock | Trang thai du lieu cu | | | Chua chay |
| Timeout lenh (5s) | Mock | timed_out | | | Chua chay |
| Khong phat lai lenh | Mock | Cung request_id chi chay 1 lan | | | Chua chay |
| Het phien (8h) | Mock | 401, yeu cau dang nhap | | | Chua chay |
| Ghi log khong lo bi mat | Mock | Log khong co PIN/token | | | Chua chay |

## Xac nhan giao dien
- Web: chup anh theo cung trang thai tham chieu cho Mobile/Desktop.
- Label "GIA LAP" luon hien ro o che do mock.