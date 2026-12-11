# Dự án "Văn bản chuẩn" — Hệ thống điền tài liệu Word theo mẫu chuẩn

> File này là context cho Claude (và cho người mới vào dự án). Cập nhật khi có quyết định mới.

## 1. Bối cảnh
- Đơn vị có **154 máy tính** kết nối qua **mạng LAN nội bộ** → tính là **154 người dùng**.
- Nhân viên soạn văn bản hành chính bằng **Word (.docx)** theo thể thức do quản trị viên quy định.
- Hiện tại: quản trị viên gửi file Word mẫu → mỗi người tự mở Word ra sửa/điền → **sai thể thức** (lề, font, cỡ chữ, giãn dòng, viết hoa/thường, in đậm/nghiêng, dấu câu...).

## 2. Mục tiêu
- Nhân viên **không mở Word**, chỉ điền thông tin vào form trên trình duyệt.
- Hệ thống tự đưa thông tin vào đúng chỗ trong file mẫu → file Word xuất ra **giữ nguyên thể thức chuẩn của mẫu**.
- Tên dự án "Văn bản chuẩn": cán bộ chỉ điền nội dung, văn bản ra đúng mẫu, không cần chỉnh. (Tên cũ: "Mì ăn liền".)

## 3. Vai trò người dùng
| Vai trò | Đăng nhập | Việc làm |
|---|---|---|
| **Quản trị viên** | **Có** | Tự tải mẫu .docx lên, phân loại, sửa/thay/ẩn/xoá mẫu |
| **Nhân viên** | **Không** | Mở trang web, chọn mẫu, điền form, tải file Word về |

## 4. Mẫu văn bản
### 4.1. Hai khối thể thức (khác nhau cơ bản)
| Khối | Căn cứ thể thức hiện hành |
|---|---|
| **Văn bản chính quyền** (hành chính nhà nước) | Nghị định 30/2020/NĐ-CP về công tác văn thư (vẫn còn hiệu lực; Chính phủ có kế hoạch sửa đổi, dự kiến 03/2028) |
| **Văn bản Đảng** | Hướng dẫn 05-HD/VPTW ngày 27/5/2026 của Văn phòng Trung ương Đảng (thay thế Hướng dẫn 36-HD/VPTW năm 2018) |

Khác biệt gồm: lề trang, cỡ chữ, phần đầu văn bản (quốc hiệu/tiêu ngữ vs. tiêu đề "Đảng Cộng sản Việt Nam"), cách ghi số–ký hiệu, viết hoa/thường, in đậm/nghiêng, dấu câu.
→ **Mọi quy định thể thức nằm trong file mẫu.** Ứng dụng không tự "hiểu" Nghị định hay Hướng dẫn; quản trị viên chịu trách nhiệm làm mẫu đúng, ứng dụng đảm bảo nhân viên không phá được mẫu.

### 4.2. Danh mục mẫu
- **Thường xuyên (~5 loại):** kế hoạch, báo cáo, tờ trình, nghị quyết, công văn — mỗi loại có thể có bản chính quyền và bản Đảng.
- **Theo đợt / thời điểm:** báo cáo thành tích, bản kiểm điểm, ... — có nhiều biến thể tuỳ **cơ quan yêu cầu** và **năm**. Quản trị viên **tự bổ sung không giới hạn**.
- Mỗi mẫu có thông tin phân loại: **khối** (chính quyền / Đảng), **loại văn bản**, **mảng công tác** (kiểm tra giám sát, giáo dục chính trị, thi đua khen thưởng...; một mẫu thuộc được nhiều mảng, có thể để trống; danh sách mảng được seed sẵn, giao diện không cho thêm mảng), **ghi chú** (vd. "Theo yêu cầu Huyện uỷ, năm 2026"), **trạng thái** (đang dùng / ẩn).
- Nhân viên lọc mẫu theo khối, mảng công tác và loại văn bản; mẫu bị ẩn thì không hiện với nhân viên.

## 5. Luồng sử dụng
**Quản trị viên:**
1. Soạn mẫu trong Word đúng thể thức, chỗ cần nhân viên điền thì gõ ký hiệu, vd. `{{ho_ten}}`, `{{trich_yeu}}`.
2. Đăng nhập → tải mẫu lên, chọn khối và loại văn bản. Hệ thống tự đọc các ký hiệu và tạo form.

**Nhân viên:**
3. Mở trình duyệt, vào địa chỉ máy chủ trong LAN → chọn khối, loại văn bản, mẫu.
4. Điền form → bấm tạo → tải về file .docx đúng thể thức.

## 6. Yêu cầu chức năng
- Quản trị viên đăng nhập; tải lên / thay / ẩn / xoá mẫu .docx; gắn khối, loại văn bản, mảng công tác, ghi chú.
- Tự nhận diện các trường trong mẫu và sinh form.
- Kiểu trường:
  - Văn bản ngắn, số, ngày tháng, danh sách chọn.
  - **Đoạn văn dài** (nhiều đoạn), ô soạn thảo chỉ cho phép **in đậm, in nghiêng, gạch đầu dòng**. Font, cỡ chữ, giãn dòng, lề, kiểu gạch đầu dòng luôn lấy theo mẫu.
  - **Bảng có số dòng thay đổi** (nhân viên thêm/bớt dòng).
- Trường có quy tắc chữ cố định (vd. trích yếu / tên loại phải IN HOA) → mẫu khai báo, hệ thống tự chuyển, nhân viên gõ kiểu gì cũng ra đúng.
- Kiểm tra dữ liệu (trường bắt buộc, định dạng ngày/số).
- Xuất **chỉ file .docx** (không cần PDF).
- **Không lưu** văn bản nhân viên đã tạo trên máy chủ: tạo xong là tải về. Máy chủ chỉ lưu mẫu.

## 7. Yêu cầu chung
- Chạy trong **mạng LAN**, không cần Internet; nhân viên dùng trình duyệt, không cài gì.
- **Máy chủ chạy Windows.**
- **154 người dùng**; tải thực tế nhẹ (mỗi lần tạo chỉ ghép 1 file Word), một máy chủ văn phòng là đủ.
- Giao diện **chỉ tiếng Việt**; nội dung tiếng Việt có dấu hiển thị và xuất ra đúng.
- File xuất ra phải giống hệt thể thức mẫu khi mở bằng Microsoft Word.
- Dễ cài, dễ chạy trên một máy Windows.

## 8. Công nghệ (đề xuất, đã rà soát với yêu cầu)
Tất cả miễn phí, mã nguồn mở, chạy offline trong LAN.

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ / web | Python + **FastAPI**, chạy bằng **uvicorn** |
| Trang HTML | **Jinja2** (render giao diện tiếng Việt) |
| Tải file lên | **python-multipart** |
| Đăng nhập quản trị | Session cookie + mật khẩu băm (**bcrypt**) |
| Ghép mẫu Word | **docxtpl** (+ **python-docx** đi kèm) |
| Ô soạn thảo đoạn văn | **Quill** — file JS/CSS **đặt sẵn trên máy chủ**, không dùng CDN |
| Xem trước (tuỳ chọn) | **docx-preview** (JS, hiển thị .docx ngay trong trình duyệt) |
| Lưu trữ | Thư mục file mẫu + **SQLite** |
| Đóng gói / chạy nền | **PyInstaller** (.exe) + **NSSM** (chạy như Windows service, tự khởi động cùng máy) |

### Phần phải tự viết (thư viện không có sẵn)
1. **Cấu hình trường sau khi tải mẫu**: docxtpl chỉ đọc ra tên ký hiệu. Quản trị viên khai báo thêm cho từng trường: nhãn tiếng Việt, kiểu (chữ, số, ngày, chọn, đoạn văn, bảng), bắt buộc hay không, các lựa chọn. Lưu trong SQLite.
   - Giảm công khai báo: (a) **thư viện trường dùng chung** — trường đã khai báo ở mẫu trước (vd. `trich_yeu`, `ngay_ban_hanh`, `noi_nhan`) tự áp lại cho mẫu mới; (b) **đoán kiểu theo tên** — `ngay_*` → ngày, `so_luong_*` → số, `noi_dung*` → đoạn văn, `bang_*` → bảng; (c) mặc định: văn bản ngắn, bắt buộc. Quản trị viên chỉ cần sửa trường mới hoặc đoán sai.
2. **Kiểm tra mẫu khi tải lên**: Word hay tách `{{ho_ten}}` thành nhiều mảnh (do kiểm tra chính tả, đổi định dạng giữa chừng) → ký hiệu hỏng. Hệ thống phải báo lỗi rõ ràng, chỉ ra ký hiệu nào hỏng.
3. **Chuyển nội dung Quill → Word**: tự viết bộ chuyển đoạn văn, đậm, nghiêng, gạch đầu dòng thành subdocument, dùng style của mẫu. Gạch đầu dòng cần style danh sách có sẵn trong mẫu; nếu mẫu không có thì dùng dấu "-" + thụt lề lấy từ đoạn mẫu.
4. **Bộ lọc tiếng Việt**: in hoa (`upper`), ngày kiểu "ngày 08 tháng 12 năm 2026".
5. **Form bảng thêm/bớt dòng**: JavaScript thuần.

### Cài đặt máy chủ
- Máy chủ đặt **IP tĩnh** trong LAN; mở cổng ứng dụng trên **Windows Firewall**.
- Sao lưu định kỳ thư mục mẫu + file SQLite.

### Rủi ro cần thử sớm
- Gõ tiếng Việt bằng Unikey/EVKey (Telex, VNI) trong ô soạn thảo Quill trên các trình duyệt đang dùng.
- Gạch đầu dòng xuất ra mở bằng Word đúng thể thức với cả mẫu chính quyền và mẫu Đảng.

## 9. Câu hỏi còn mở
- (chưa có)

## 10. Quy ước làm việc
- Trao đổi và viết tài liệu bằng **tiếng Việt**.
- Mã nguồn đặt trong `van-ban-chuan/code` (dữ liệu, tài liệu, file mẫu nằm ngoài `code`); tên biến/hàm bằng tiếng Anh, chú thích có thể tiếng Việt.
- Ưu tiên giải pháp đơn giản, ít phụ thuộc, dễ cài cho văn phòng.

## 11. Quyết định khi lập trình (08/12/2026)
- Đoạn văn dài **không dùng subdocument** của docxtpl: hệ thống tự nhân bản định dạng đoạn + chữ của chính chỗ đặt ký hiệu (`code/app/richtext.py`). Ký hiệu đoạn văn phải đứng riêng một đoạn.
- Gạch đầu dòng: dùng style đoạn tên **"Gạch đầu dòng"** nếu mẫu có, không thì dấu "-" + thụt lề của đoạn mẫu.
- Bảng: quản trị viên gõ `{{bang_ten.cot}}` trong một dòng mẫu, không viết lệnh `{% %}`; cột `stt` tự đánh số.
- Bộ lọc trong mẫu: `in_hoa`, `in_thuong`, `hoa_dau`, `ngay_chu`. Ngày < 10 và tháng 1, 2 thêm số 0.
- Ký hiệu bị Word tách mảnh được tự ghép; chỉ báo lỗi khi hỏng thật (thiếu ngoặc, tên có dấu...).
- Tài khoản quản trị seed sẵn `admin` / `admin` khi chưa có tài khoản (theo yêu cầu người dùng, không còn trang tạo tài khoản). Đặt lại: `code/run.py --seed-admin`.
