# Cài đặt đồng bộ tiến độ bằng Gmail (đã cài xong ngày 30/11/2026)

Chỉ tiến độ học được lưu lên cloud. Giọng nói của bé không bao giờ được gửi đi. Máy chủ không lưu email, chỉ lưu mã băm của tài khoản Google. Tiến độ được mã hoá trước khi lưu.

## Đang dùng gì

- **Trang:** https://vmdat.github.io/tu-vung-tieng-anh-8/ (GitHub Pages).
- **Worker:** `tu-vung-tieng-anh-8`, địa chỉ https://tu-vung-tieng-anh-8.vominhdat312.workers.dev. Cloudflare tự lấy mã từ thư mục `worker/` của repo, nên mỗi lần đẩy mã lên nhánh `main` là Worker tự cập nhật. Cấu hình nằm trong `worker/wrangler.jsonc`.
- **Kho KV:** `ta8-sync`, gắn vào Worker với tên `SYNC`. Trong kho có khoá `cfg:secret` do Worker tự tạo để ký phiên đăng nhập và mã hoá dữ liệu. **Đừng xoá khoá này**: xoá là mất toàn bộ dữ liệu trên cloud.
- **Google Cloud:** project `tu-vung-tieng-anh-8`, OAuth client `phat-am` (Web application), redirect URI `https://tu-vung-tieng-anh-8.vominhdat312.workers.dev/auth/callback`. App để ở chế độ Testing, nên chỉ những Gmail có trong mục **Audience → Test users** mới đăng nhập được.

## Khoá bí mật trong Cloudflare

Vào Worker, chọn **Settings**, rồi **Variables and Secrets**. Các khoá đều là loại Secret:

| Tên | Nội dung |
|---|---|
| `GOOGLE_CLIENT_SECRET` | Client secret của OAuth client `phat-am` |
| `ALLOWED_EMAILS` | Gmail được phép, viết thường, cách nhau bằng dấu phẩy |

**Thêm hoặc đổi Gmail:** sửa `ALLOWED_EMAILS` trong Cloudflare, **và** thêm Gmail đó vào Test users bên Google.

## Bé dùng thế nào

- Ở cuối trang, bé bấm **Đăng nhập Google để đồng bộ** và chọn Gmail của mình. Làm như vậy trên điện thoại và iPad.
- Tiến độ tự đồng bộ: vài giây sau khi học, khi mở lại trang, khi rời trang và khi có mạng trở lại.
- Phiên đăng nhập giữ được 180 ngày. Hết hạn thì trang nhắc bé đăng nhập lại.
- **Đăng xuất** thì tiến độ vẫn nằm trên máy đó. **Xoá dữ liệu trên cloud** thì xoá bản lưu trên cloud và đăng xuất.

## Chi phí

Gói miễn phí của Cloudflare, Google Cloud (chỉ dùng phần đăng nhập) và GitHub Pages đều đủ dùng. Không có thẻ thanh toán nào gắn vào, nên nếu có vượt giới hạn thì chỉ báo lỗi, không trừ tiền.
