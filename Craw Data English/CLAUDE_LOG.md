# CLAUDE_LOG — nhật ký dự án (đọc file này trước khi làm tiếp)

> File này để Claude (phiên sau) nắm nhanh bối cảnh. Người dùng nói tiếng Việt, nên trả lời bằng tiếng Việt.
> Cập nhật lần cuối: 2026-12-09.

## 1. Mục tiêu
- Người dùng đã **mua** 2 khóa trên moon.vn và lấy toàn bộ nội dung về thành **ngân hàng câu hỏi cá nhân** để tự học.
- Sau này dùng ngân hàng này để **soạn đề thi thử vào lớp 10**: chọn câu ngẫu nhiên theo ma trận đề, không lặp câu đã dùng. Có thể dùng skill `de-thi-tieng-anh-vao-10` để xuất PDF.
- 2 khóa:
  - `20834107`: Tổng Ôn Tiếng Anh 9 Tập 2 - 2k11
  - `23805920`: Tổng ôn Tiếng Anh 9 - Tập 1 - 2K12

## 2. Ràng buộc bắt buộc (người dùng đã đặt ra, luôn tuân theo)
- Chỉ dùng cá nhân, **không phân phối lại** nội dung của Moon (tài liệu trả phí, có bản quyền).
- **Không bao giờ** in, xuất hay chép token đăng nhập moon.vn ra bất cứ đâu.
  - Việc xuất phiên đăng nhập sang trình duyệt khác đã bị từ chối. Không thử lại, không tìm cách lách.
- **Không** dịch ngược header X-Crypto-Session, không giải mã content API của Moon.
- **Không** tự nộp bài kiểm tra trên Moon khi chưa hỏi người dùng.
- Giữ kín thông tin cá nhân của người dùng (tên, email). Tên đã được lọc khỏi dữ liệu raw.
- Chỉ commit hoặc push khi người dùng yêu cầu.
  - Nếu đang ở nhánh mặc định thì tạo nhánh mới trước.
  - Không commit secret.
  - Cuối commit message ghi `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## 3. Trạng thái hiện tại: crawl và bổ sung đã XONG
Cấu trúc folder (khoảng 25 MB):
```
Link.txt                 link 2 khóa
README.md                tài liệu cho người dùng (schema DB, cách chạy lại)
CLAUDE_LOG.md            file này
question_bank.db         SQLite – NGUỒN DỮ LIỆU CHÍNH (~6.6 MB)
raw/<course>/<lesson>.json   489 bài dữ liệu thô
markdown/                489 file .md để đọc (đáp án nằm trong <details>)
media/                   252 ảnh
pdf/                     21710819.pdf, 21710823.pdf (chỉ là bảng tự chấm bài viết)
supplement/              tf_passages.json, writing.json, exercises.json (phần Claude soạn bù)
normalize_report.txt     báo cáo QA
crawler/                 code (xem mục 5)
```

Số liệu trong DB:
- **4839 câu hỏi**:
  - `moon`: 4602
  - `claude`: 225
  - `moon+claude_answer`: 12
- **1244 từ vựng**.
- 27 câu tự luận (không phải writing) chưa tách được đáp án riêng, nhưng có lời giải đầy đủ.
- 4 cảnh báo QA còn lại, nhỏ, có thể bỏ qua:
  - passage 17 câu 4: thiếu đáp án
  - bài 24116082 câu 7: thiếu lời giải
  - bài 24116466 câu 6: thiếu lời giải
  - bài 24116694 câu 11: thiếu đáp án

## 4. Schema DB (tóm tắt, chi tiết xem README.md)
- `questions(lesson_id, number, seq, source_qid, section, passage_id, type, stem, options_json, answer, explanation, topic, tags, media, used_count, source)`
  - `type`: `mcq`, `reading_mcq`, `cloze_mcq`, `cloze_sentence`, `open`, `pronunciation`, `stress`, `matching`, `arrangement`, `writing`, `true_false`, `classification`.
  - `source`: `moon` | `claude` | `moon+claude_answer`.
    - Khi làm đề, **phải quyết định** có dùng câu `source!='moon'` hay không.
    - Chỉ lấy câu gốc: `WHERE source='moon'`.
  - `used_count`: tăng lên khi câu đã được dùng trong một đề.
  - Phần gạch chân lưu dạng `<u>..</u>` trong `options_json`. Khi xuất LaTeX thì đổi thành `\underline{}`.
- `passages(id, lesson_id, section, text, explanation, source)`
- `vocab(word, pos, ipa, meaning_vi, example, word_family, collocations, syn_ant, topic, lesson_id, number)`
- `lessons(..., kind, status, n_questions, question_format)`
  - `status`: `ok` | `unsupported_on_web` | `no_text_content`.
- View `v_questions` = câu hỏi + tên bài/chương + đoạn văn.

## 5. Pipeline và code
```
python crawler/normalize.py      # raw/ + supplement/ + underline_visual.txt -> question_bank.db (+ QA report)
python crawler/download_media.py # tải ảnh thiếu về media/
python crawler/export_md.py      # DB -> markdown/
```
- `crawler/normalize.py`:
  - Phân loại dạng câu hỏi.
  - Đánh dấu gạch chân cho câu phát âm:
    - `underline_hint()` suy ra phần gạch chân từ lời giải, rồi `mark_underline()` bọc nó trong từng phương án.
    - Câu nào có trong `UNDERLINE_OVERRIDES` (đọc từ `crawler/underline_visual.txt`) thì ưu tiên file đó.
  - `load_supplements()` nạp `supplement/*.json`.
  - Câu gạch chân còn mơ hồ được ghi ra `underline_todo.json`. Hiện không còn câu nào, nên file này không tồn tại.
- `crawler/underline_visual.txt`: 74 câu phát âm được đọc bằng mắt từ ảnh chụp.
  - Định dạng `lesson:num | A | B | C | D`, phần gạch chân để trong `[ ]`.
  - Cả 74 dòng đã khớp với phương án trong raw.
- `crawler/export_md.py`:
  - Hiện banner "Claude soạn bù" / "bài mẫu do Claude soạn".
  - Câu `true_false` in thêm dòng `- True / False`.
- `crawler/receiver.py` + `crawler/inpage.js`: công cụ crawl lại.
  - Cần Chrome đã đăng nhập moon.vn, và **cửa sổ phải hiển thị**.
  - Trong tab moon.vn chạy `__crawl()`; bài đã có trong `raw/` sẽ được bỏ qua.
- `crawler/app_capture.py`: đọc app Android qua adb + `uiautomator dump`. Chỉ đọc, không bấm chọn đáp án.

## 6. Kiến thức kỹ thuật về moon.vn (đã tìm ra)
- Web là app Flutter.
  - Text được đọc qua cây accessibility semantics (`flt-semantics-placeholder`, `flt-semantics-host`).
  - Chuyển trang kiểu SPA bằng `history.pushState`.
- Content API được bảo vệ bằng X-Crypto-Session. **Không** đụng vào.
- `courseapi.moon.vn/api/Course/LessonDetail/{id}` (Bearer thường) trả về `fileDownloadFullUrl` (link PDF đính kèm).
- Enum dạng câu trong `main.dart.js`:

  | Mã | Dạng |
  |---|---|
  | 0 | unknown |
  | 1 | singleChoice |
  | 2 | multipleChoice |
  | 3 | fill |
  | 4 | trueFalse |
  | 5 | essay |
  | 6 | dragDrop |
  | 7 | matching |
  | 8 | errorCorrection |

  - Các khối unknown và errorCorrection hiện "Dạng câu hỏi này chưa được hỗ trợ."
- App Android `com.moon.app.prod` v1.22.7 dùng chung code Flutter với web và bị **lỗi giống web**.
  - Máy test: Sony SO-51B, màn 1096x2560.
  - Đường dẫn adb: `C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe`.
  - Mở bài bằng deep link: `adb shell am start -a android.intent.action.VIEW -d https://moon.vn/khoa-hoc/... com.moon.app.prod`.
- **Kết luận:** câu hỏi gốc của **15 bài True/False** và **12 bài kéo-thả** không lấy được từ cả web lẫn app. Vì vậy Claude đã soạn bù trong `supplement/`:
  - `tf_passages.json`: 15 bài, dùng đoạn văn gốc của Moon. Mỗi bài có 4 câu True/False + 2 câu trắc nghiệm, tổng 90 câu.
  - `writing.json`: bài mẫu cho 12 đề viết.
    - Bài 21710819: 6 email/thư. Riêng đề 6 phải tự giả định nội dung thư gốc vì thư gốc là ảnh bị thiếu.
    - Bài 21710823: 6 đoạn văn.
  - `exercises.json`: 12 bài soạn mới theo đúng yêu cầu và chủ đề của bài gốc, tổng 135 câu.
  - Nếu sau này Moon sửa lỗi: crawl lại các bài đó, rồi bỏ phần bổ sung tương ứng.
- In đậm trong đề bị mất; không ảnh hưởng đến nội dung câu hỏi.

## 7. Lịch sử các phiên (tóm tắt)
1. **Lên kế hoạch và trinh sát:**
   - Quyết định kiến trúc raw → SQLite → Markdown.
   - File cookie ban đầu rỗng, nên chuyển sang dùng Chrome đã đăng nhập của người dùng.
2. **Crawl:** đủ 489 bài qua accessibility tree. Đã sửa nhiều lỗi về cuộn trang và căn đúng phương án.
3. **Chuẩn hoá và xuất:** tạo DB, xuất Markdown, tải ảnh về.
4. **"Tải bằng mọi giá" các phần còn thiếu:**
   - Thử web, rồi thử app Android qua adb. Cả hai đều không hiển thị được các bài lỗi.
   - Lấy được PDF của 2 bài viết, nhưng chỉ là bảng tự chấm.
   - Làm xong gạch chân cho đủ 300 câu phát âm: 226 câu suy tự động, 74 câu đọc bằng mắt.
5. **Người dùng chọn "cách 2, làm toàn bộ":** Claude soạn bù toàn bộ (`supplement/`) và tích hợp vào pipeline.
6. **Dọn folder:** đã xoá file tạm, `raw_old` và các file không cần.
7. **Câu hỏi mới nhất:** "cái này đẩy lên github được không?". Claude đã trả lời:
   - Được, nhưng **chỉ nên để repo PRIVATE**, vì nội dung có bản quyền và `inpage.js` ghi lại cách lấy token.
   - Đã quét: không thấy secret hay thông tin cá nhân trong folder.
   - Máy có `git` 2.40.1 nhưng **chưa có `gh`**. Folder **chưa phải git repo**.
   - Đưa người dùng 2 lựa chọn:
     - (1) Cài `gh` bằng `winget install GitHub.cli`, người dùng tự gõ `! gh auth login`.
     - (2) Người dùng tự tạo repo private trên github.com rồi gửi URL.
   - Sẽ thêm `.gitignore` (`__pycache__/`, `app_capture/`, `*.log`, `underline_todo.json`, file tạm).
   - **Đang chờ người dùng** chọn cách và xác nhận để private. **Chưa làm gì.**

## 8. Việc cần làm tiếp
- [ ] **GitHub:** chờ người dùng trả lời (chọn cách 1 hay 2, xác nhận private). Chỉ làm khi có xác nhận rõ ràng.
- [ ] (Tương lai) **Soạn đề thi thử vào 10** từ `question_bank.db`:
  - Theo ma trận đề TP.HCM, dùng skill `de-thi-tieng-anh-vao-10`.
  - Tăng `used_count` cho các câu đã dùng.
  - Hỏi người dùng có dùng câu `source='claude'` không.
- [ ] (Tuỳ chọn) Xử lý 4 cảnh báo QA ở mục 3 và 27 câu tự luận chưa tách đáp án.

## 9. Memory liên quan
Thư mục `C:\Users\Admin\.claude\projects\C--Users-Admin-Desktop-Craw-Data\memory\`:
- `moon-crawl-goal.md`
- `moon-api-notes.md`
