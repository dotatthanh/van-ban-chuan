# Hướng dẫn quản trị viên: làm mẫu và đưa mẫu lên

## 1. Soạn mẫu trong Word
Soạn văn bản đúng thể thức (lề, phông, cỡ chữ, giãn dòng...). **Mẫu thế nào, văn bản xuất ra thế ấy.**
Chỗ cần cán bộ điền thì gõ ký hiệu trong hai ngoặc nhọn.

| Muốn | Gõ trong Word |
|---|---|
| Ô điền thường | `{{ho_ten}}` |
| Tự viết HOA | `{{trich_yeu\|in_hoa}}` |
| Viết thường hết | `{{chu_thich\|in_thuong}}` |
| Viết hoa chữ đầu | `{{trich_yeu\|hoa_dau}}` |
| Ngày dạng "ngày 08 tháng 12 năm 2026" | `{{ngay_ban_hanh\|ngay_chu}}` |
| Ngày dạng 08/12/2026 | `{{ngay_ban_hanh}}` |

Tên ký hiệu: chữ **không dấu**, số, gạch dưới; không có khoảng trắng.

**Mẹo đặt tên** để hệ thống tự đoán kiểu: `ngay_...` → ngày; `so_luong_...` → số;
`noi_dung...` và `noi_nhan` → đoạn văn dài; `bang_...` → bảng.

### Đoạn văn dài
- Ký hiệu phải **đứng riêng một đoạn** (ví dụ chỉ có `{{noi_dung}}`). Riêng dấu kết thúc được đứng ngay sau: `{{noi_dung}} ./.`
- Định dạng đoạn đó đúng thể thức (thụt đầu dòng, giãn dòng, căn đều, cỡ chữ). Mọi đoạn cán bộ gõ sẽ theo đúng định dạng này.
- Gạch đầu dòng mặc định là dấu `-` và thụt như đoạn mẫu. Muốn kiểu khác: tạo trong Word một style đoạn tên đúng là **Gạch đầu dòng** (có đánh dấu danh sách) — hệ thống sẽ dùng style đó.

### Bảng có số dòng thay đổi
Kẻ bảng gồm dòng tiêu đề và **một dòng mẫu**. Trong dòng mẫu gõ:

| `{{bang_ds.stt}}` | `{{bang_ds.ho_ten}}` | `{{bang_ds.chuc_vu}}` |

- Phần trước dấu chấm là tên bảng (bắt đầu bằng `bang_`), phần sau là tên cột.
- Cột `stt` được tự đánh số.

## 2. Đưa mẫu lên
1. Vào **Quản trị** → đăng nhập → **+ Tải mẫu mới**.
2. Nhập tên, khối (Chính quyền / Đảng), loại văn bản, mảng công tác, ghi chú, chọn file `.docx`.
   - **Mảng công tác:** tick được nhiều mảng (Kiểm tra giám sát, Giáo dục chính trị, Thi đua khen thưởng), hoặc để trống nếu không thuộc mảng nào.
3. Màn hình cấu hình: sửa **nhãn tiếng Việt** (cán bộ sẽ thấy nhãn này), kiểu, bắt buộc. Kiểu "Danh sách chọn" thì gõ mỗi lựa chọn một dòng.
4. Chọn trạng thái **Đang dùng** → **Lưu**.

Cấu hình đã lưu được nhớ theo tên ký hiệu: mẫu sau có cùng tên sẽ tự điền sẵn.

## 3. Khi hệ thống báo lỗi mẫu
- **"Ký hiệu hỏng"**: thiếu ngoặc. Xoá cả ký hiệu, gõ lại một mạch.
- **"Ký hiệu không hợp lệ"**: tên có dấu tiếng Việt hoặc khoảng trắng.
- **"có nhiều kiểu định dạng"** (chỉ là cảnh báo): một phần ký hiệu đậm/nghiêng khác phần còn lại; chọn cả ký hiệu và định dạng lại cho đồng nhất.
- Ký hiệu bị Word tách ngầm (do kiểm tra chính tả) được tự ghép lại, không cần xử lý.

## 4. Kiểm tra trước khi dùng thật
Điền thử một lần, mở file tải về **bằng Microsoft Word** và đối chiếu với thể thức quy định.

Mẫu ví dụ trong thư mục `mau-vi-du` chỉ để minh hoạ cách đặt ký hiệu, **không phải mẫu chuẩn thể thức**.
