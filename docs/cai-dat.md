# Cài đặt máy chủ Windows

## 1. Đóng gói (làm một lần, trên máy Windows có Internet)
1. Cài Python 3.12 từ python.org.
2. Chạy `code\windows\build.bat`. Kết quả nằm ở `code\dist\mi-an-lien\`.
3. Tải `nssm.exe` (bản 64-bit) từ nssm.cc, chép vào `code\dist\mi-an-lien\`.

## 2. Cài lên máy chủ (không cần Internet, không cần Python)
1. Chép cả thư mục `code\dist\mi-an-lien` vào máy chủ, ví dụ `C:\MiAnLien`.
2. Đặt **IP tĩnh** cho máy chủ trong mạng LAN; mạng đó phải được Windows xếp loại **Private** (hoặc Domain).
3. Chuột phải `cai-dat-dich-vu.bat` → **Run as administrator**. Phần mềm sẽ tự chạy mỗi khi bật máy.
4. Mở `http://localhost:8000/admin`, đăng nhập `admin` / `admin`, rồi vào **Đổi mật khẩu** ngay (mật khẩu mới ít nhất 8 ký tự).
5. Trên một máy khác, mở `http://<IP máy chủ>:8000` để kiểm tra.

Đổi cổng: sửa dòng `set PORT=8000` trong `cai-dat-dich-vu.bat` trước khi chạy.

## 3. Sao lưu và khôi phục
- Tự sao lưu lúc 11:30 hằng ngày vào `C:\MiAnLien\sao-luu`. Nên định kỳ chép các file này sang ổ khác / USB.
- Sao lưu ngay: chạy `sao-luu.bat D:\SaoLuu`.
- Khôi phục: dừng dịch vụ (`nssm stop MiAnLien`), giải nén file sao lưu đè vào thư mục `data`, rồi `nssm start MiAnLien`.

## 4. Quên mật khẩu quản trị
Mở Command Prompt (Run as administrator) trong `C:\MiAnLien`:

    mi-an-lien.exe --seed-admin

Lệnh trên đưa về `admin` / `admin`. Muốn tự đặt mật khẩu khác: `mi-an-lien.exe --reset-password`.

## 5. Cập nhật phiên bản
`nssm stop MiAnLien` → chép đè các file mới (**giữ nguyên** thư mục `data`) → `nssm start MiAnLien`.

Khi khởi động, phần mềm tự bổ sung cơ sở dữ liệu cũ cho khớp bản mới (mẫu đã có giữ nguyên).
Ba mảng công tác mặc định được tạo sẵn; nếu thiếu, chạy `mi-an-lien.exe --seed-areas`.

## Lưu ý
Phần mềm chạy HTTP trong mạng nội bộ (không mã hoá). Không mở cổng này ra Internet.
