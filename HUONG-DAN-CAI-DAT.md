# Cài đặt đồng bộ tiến độ bằng Gmail

Làm trên máy tính, khoảng 25 phút. Cần 2 tài khoản miễn phí: **Cloudflare** (giữ tiến độ) và **Google Cloud** (cho nút "Đăng nhập Google").

Chỉ tiến độ học được lưu lên cloud. Giọng nói của bé không bao giờ được gửi đi. Máy chủ không lưu email, chỉ lưu một mã băm của tài khoản Google, và tiến độ được mã hoá trước khi lưu.

## Phần 1: Cloudflare Worker (10 phút)

1. Đăng ký ở https://dash.cloudflare.com. Khi được hỏi tên miền con `workers.dev`, chọn một tên ngắn, ví dụ `vmdat`.
2. Vào **Workers & Pages**, bấm **Create**, chọn **Hello World**, đặt tên `phat-am`, rồi **Deploy**.
3. Bấm **Edit code**, xoá hết mã mẫu, dán toàn bộ nội dung file [`worker/worker.js`](worker/worker.js), rồi **Deploy**.
   Địa chỉ Worker sẽ có dạng `https://phat-am.vmdat.workers.dev`. Ghi lại địa chỉ này.
4. Vào **Storage & Databases**, chọn **KV**, bấm **Create**, đặt tên `ta8-sync`.
5. Quay lại Worker `phat-am`, vào **Settings**, chọn **Bindings**, bấm **Add**, chọn **KV namespace**:
   - Variable name: `SYNC`
   - KV namespace: `ta8-sync`

## Phần 2: Google Cloud: tạo nút đăng nhập (10 phút)

1. Vào https://console.cloud.google.com và tạo project mới, tên `tu-vung-tieng-anh-8`.
2. Vào **Google Auth Platform** (hoặc **APIs & Services**, rồi **OAuth consent screen**), bấm **Get started**:
   - App name: `Từ vựng Tiếng Anh 8`. Support email: Gmail của bạn.
   - Audience: **External**.
   - Contact email: Gmail của bạn, rồi bấm **Create**.
3. Vào mục **Audience**, phần **Test users**, bấm **Add users** và thêm **Gmail của bé** và **Gmail của bạn**.
   Để app ở chế độ Testing là đủ. Chỉ những Gmail có trong danh sách này mới đăng nhập được.
4. Vào **Clients**, bấm **Create client**:
   - Application type: **Web application**, Name: `phat-am`
   - **Authorized redirect URIs**: điền `https://phat-am.vmdat.workers.dev/auth/callback` (thay bằng đúng địa chỉ Worker của bạn, nhớ có `/auth/callback`)
   - Bấm **Create**, rồi ghi lại **Client ID** và **Client secret**.

## Phần 3: Điền cài đặt cho Worker (5 phút)

Vào Worker `phat-am`, chọn **Settings**, rồi **Variables and Secrets**, và bấm **Add** cho từng dòng:

| Tên | Loại | Giá trị |
|---|---|---|
| `ALLOWED_ORIGIN` | Text | `https://vmdat.github.io` |
| `ALLOWED_EMAILS` | Text | Gmail của bé và của bạn, cách nhau bằng dấu phẩy |
| `GOOGLE_CLIENT_ID` | Text | Client ID ở Phần 2 |
| `GOOGLE_CLIENT_SECRET` | **Secret** | Client secret ở Phần 2 |
| `SESSION_SECRET` | **Secret** | Một chuỗi ngẫu nhiên dài từ 40 ký tự trở lên (dùng trình tạo mật khẩu, hoặc lệnh `openssl rand -base64 36` trên máy Mac) |

Bấm **Deploy** sau khi thêm xong.

**Lưu ý:**
- Đừng dán Client secret hay SESSION_SECRET vào chat hay vào repo.
- **Đừng đổi SESSION_SECRET sau khi đã dùng.** Đổi khoá này thì mất toàn bộ dữ liệu đã lưu trên cloud, vì không giải mã được nữa.

## Phần 4: Gửi địa chỉ Worker

Gửi địa chỉ Worker (ví dụ `https://phat-am.vmdat.workers.dev`) để điền vào trang. Địa chỉ này không phải bí mật.

## Bé dùng thế nào

- Ở cuối trang, bé bấm **Đăng nhập Google để đồng bộ** và chọn Gmail của mình. Làm như vậy trên điện thoại và iPad.
- Tiến độ tự đồng bộ: vài giây sau khi học, khi mở lại trang, khi rời trang và khi có mạng trở lại.
- Phiên đăng nhập giữ được 180 ngày. Hết hạn thì trang nhắc bé đăng nhập lại.
- **Đăng xuất** thì tiến độ vẫn nằm trên máy đó. **Xoá dữ liệu trên cloud** thì xoá bản lưu trên cloud và đăng xuất.
