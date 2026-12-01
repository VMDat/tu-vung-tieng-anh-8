# Kiểm thử

```
python3 -m http.server 8765 &                        # phục vụ trang trong repo (prog.py chạy được cả khi WORKER_URL đã điền)
python3 tests/prog.py && python3 tests/prog2.py      # lưu trên máy, sao lưu/khôi phục
python3 tests/flash_test.py                          # thẻ ghi nhớ: từ đã nhớ không quay lại khi đổi unit
python3 tests/learn_test.py                          # Thẻ ghi nhớ → Học (viết lại) → Ôn tập; từ trùng nghĩa
node tests/merge_test.mjs                            # hàm gộp tiến độ
node tests/schedule_test.mjs                         # lịch ôn 1, 3, 7, 14, 30 ngày theo ví dụ của bé
python3 tests/check_merge_copies.py                  # bản gộp trong trang và Worker giống shared/merge.js
node tests/fake_env.mjs &                            # Worker thật + Google giả (cổng 8790, 8791)
mkdir -p /tmp/gsite && sed 's#const WORKER_URL="[^"]*";#const WORKER_URL="http://localhost:8790";#' index.html > /tmp/gsite/index.html
(cd /tmp/gsite && python3 -m http.server 8766 &)
python3 tests/gsync_test.py                          # đồng bộ Gmail trên 2 thiết bị
python3 tests/review_test.py                         # ôn tập theo lịch, giả lập nhiều ngày + đồng bộ
```
