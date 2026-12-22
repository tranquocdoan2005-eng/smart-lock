# SmartLock Mobile 1.1 — client API thật

## Cài vào repo hiện tại (nhánh phi)
Dừng Flutter. Sao lưu lib/ hiện tại trước; đổi tên lib cũ thành bản sao **bên ngoài repo**, rồi chép lib/ của gói mới vào mobile/. Không trộn với demo_state.dart cũ. Chép pubspec.yaml và test/; chép android/app/src/debug/AndroidManifest.xml nếu chưa có (nếu có thì hợp nhất thuộc tính). Không đè AndroidManifest.xml main hay file Gradle. Tên SmartLock đã đặt trong lib; giữ android:label SmartLock đã sửa trước đây.

Tại mobile/:
    flutter pub get
    flutter analyze
    flutter test
    flutter run -d chrome --web-port=7357

Không thay Backend/shared. Mã nguồn giữ thiết kế và cấu trúc Flutter của nhóm. Gói này chưa được biên dịch vì máy tạo file không có Flutter/Dart.

## Backend cần chạy sau khi người 1 xử lý các lỗi bên dưới
Ở PowerShell, thư mục repo:
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    cd backend
Lưu ý sau cd backend, Python của venv nằm ở **..\.venv\Scripts\python.exe**.
Sau khi backend có bản sửa startup và khởi tạo bảng:
    ..\.venv\Scripts\python.exe init_admin.py
    $env:DEVICE_MODE="mock"
    ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Không chạy nhiều worker, không mở thiết bị COM từ mobile. Chỉ người 1 tạo tài khoản; không dùng tài khoản demo cũ.
Trong Mobile, cấu hình http://127.0.0.1:8000/api/v1 khi backend chạy cùng máy, bấm kiểm tra kết nối, lưu, đăng nhập.
Chrome web-port 7357 cần backend cho phép CORS origin http://localhost:7357 (hoặc origin đúng URL trình duyệt) và Authorization/Content-Type. Không tắt bảo mật Chrome.

## Các điểm Backend cần người 1 sửa (kiểm tra source commit df2dea2618cb1fe1ad65a5f65a29d31cac853262)
- app/main.py import router trước khi driver được khai báo; device/commands/serial import ngược app.main.serial_driver gây import vòng. auth router dùng Optional trước khi import. Chuyển driver sang module quản lý độc lập/lifespan, lấy driver sống bằng dependency.
- Driver hiện luôn None; DEVICE_MODE chưa được dùng để tạo MockDriver/HardwareDriver. Mock cần connect, cập nhật trạng thái định kỳ 2s, ghi event và kết quả vào DB.
- /api/v1/health khai báo sau mount "/" -> route tĩnh có thể chặn. Đưa health trước mount.
- FastAPI trả tuple (dict, 202) thay vì HTTP 202. Chuyển sang status_code=202. Mobile tạm nhận chính xác wrapper [object,202] của bản code hiện tại và luôn kiểm tra request_id.
- commands router trả bản pending DB trước kết quả driver; phải cập nhật DB theo phản hồi, timeout và idempotency, không tái thực thi ID cũ. Trạng thái phải có updated_at UTC và stale/offline đúng.
- Mock mở chốt đồng thời đặt door=open, timer 5s chỉ khóa nếu door=closed; cần mô phỏng đóng cửa riêng; không sửa client để giả lập thành công.
- auth.create_token chưa lưu client source; backend cần gắn MOBILE/WEB/DESKTOP đúng trong events.
- cursor hiện lọc UUID < before_id nhưng sort created_at; cần dùng cursor theo thứ tự nhất quán.
- CORS cho origin Chrome demo cố định. Không cho phép công khai hay bỏ kiểm tra token.
- shared/openapi.yaml được nhắc trong README nhưng không có trong ZIP; đối chiếu router/schemas + PDF; shared còn mang tên Nhat Lock, nhóm cần thống nhất SmartLock. Không sửa shared từ Mobile.
- Môi trường authoring thiếu sqlalchemy/serial/passlib nên import thử dừng ở thiếu sqlalchemy. Các lỗi trên được phân tích tĩnh, chưa chạy server thành công.

## Android
Nếu backend cùng mạng LAN: người 1 bind 0.0.0.0 chỉ trên mạng Private và cấu hình firewall giới hạn LAN; nhập IPv4 máy chủ (không dùng localhost trên điện thoại).
Debug manifest kèm theo cho HTTP LAN trong debug; không có cấu hình bỏ bảo mật release. Không dùng HTTP trên mạng công cộng. Dùng HTTPS cho triển khai thật.
    flutter build apk --debug
APK tại build/app/outputs/flutter-apk/app-debug.apk. Nếu Android project skeleton thiếu Gradle/resources hãy báo lại trước khi tạo lại project. Chưa có APK được build tại đây.

## Kiểm thử sau tích hợp
- health, login đúng/sai, logout, hết phiên 401.
- mock được backend chọn và nhãn DỮ LIỆU GIẢ LẬP.
- POST đúng/sai PIN; lệnh pending không báo thành công, kiểm tra command GET đúng ID, không gửi lại POST khi timeout.
- khóa khi cửa đóng, từ chối khi cửa mở, khóa tạm 30 giây và tự khóa do firmware/backend.
- status 2s khi app foreground, stale >8s/offline khóa nút; tắt backend rồi kết nối lại chỉ đọc trạng thái/tra cứu ID cũ.
- Kiểm tra lịch sử, phân trang, đổi PIN, URL lưu qua khởi động; không lưu PIN/token/mật khẩu.
- Backend mock rồi R4 thật: so sánh trạng thái và lịch sử Web/Desktop/Mobile.
- Các file test unit được cung cấp nhưng chưa thực thi. Không coi việc dựng client là kiểm thử phần cứng.
