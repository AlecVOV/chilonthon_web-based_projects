# Ngân hàng câu hỏi Tiếng Anh 9 (moon.vn) — dùng cá nhân

Dữ liệu lấy từ 2 khóa đã mua trên moon.vn (chỉ để tự học, không chia sẻ lại):
- Tổng Ôn Tiếng Anh 9 Tập 2 - 2k11 (`20834107`)
- Tổng ôn Tiếng Anh 9 - Tập 1 - 2K12 (`23805920`)

## Thư mục
| Đường dẫn | Nội dung |
|---|---|
| `question_bank.db` | **SQLite – nguồn dữ liệu chính** (câu hỏi, đáp án, lời giải, từ vựng) |
| `markdown/<khóa>/<chương>/[<nhóm>/]<bài> [id].md` | Bản đọc: đề ở trên, đáp án + lời giải trong khối thu gọn |
| `media/` | Ảnh đề (biển báo, thông báo, bảng nối) |
| `raw/<course>/<lesson>.json` | Dữ liệu thô đã chụp (có thể chạy lại `normalize.py` bất cứ lúc nào) |
| `pdf/` | PDF đính kèm của 2 bài viết (bảng tự chấm điểm) |
| `normalize_report.txt` | Báo cáo QA lần chuẩn hoá gần nhất |
| `crawler/` | Code |

## Bảng chính trong `question_bank.db`
- `questions(lesson_id, number, source_qid, section, passage_id, type, stem, options_json, answer, explanation, topic, tags, media, used_count)`
  - `type`: `mcq`, `reading_mcq`, `cloze_mcq`, `cloze_sentence`, `open` (tự luận/điền), `pronunciation`, `stress`, `matching`, `arrangement`, `writing`
  - `topic` = tên chương/chuyên đề; `source_qid` = mã câu của moon.vn
  - `used_count` để đánh dấu câu đã dùng khi tạo đề
  - `source`: `moon` (câu gốc), `claude` (Claude soạn bù, từ `supplement/*.json`), `moon+claude_answer` (đề viết của Moon, bài mẫu Claude soạn). Chỉ lấy câu gốc: `WHERE source='moon'`
  - `type` thêm: `true_false` (đáp án `True`/`False`), `classification` (phân loại đếm được/không đếm được)
- `passages(id, lesson_id, section, text, explanation)` — đoạn văn dùng chung cho nhiều câu
- `vocab(word, pos, ipa, meaning_vi, example, word_family, collocations, syn_ant, topic)`
- `lessons(..., kind, status, n_questions)` — `status`: `ok`, `unsupported_on_web` (bài True/False Moon không hiển thị được, câu hỏi do Claude soạn bù), `no_text_content` (bài kéo-thả, Claude soạn bài thay thế)
- View `v_questions` = câu hỏi + tên bài/chương + đoạn văn kèm theo

Ví dụ: lấy ngẫu nhiên 5 câu phát âm và 5 câu đọc điền:
```sql
SELECT * FROM v_questions WHERE type='pronunciation' ORDER BY random() LIMIT 5;
SELECT * FROM v_questions WHERE type='cloze_mcq' ORDER BY random() LIMIT 5;
```

## Chạy lại
```
python crawler/normalize.py      # raw/ -> question_bank.db  (+ in báo cáo QA)
python crawler/download_media.py # tải ảnh còn thiếu về media/
python crawler/export_md.py      # question_bank.db -> markdown/
```
Crawl lại (cần Chrome đã đăng nhập moon.vn, **cửa sổ Chrome phải hiển thị** vì app Flutter ngừng vẽ khi bị che):
1. `python crawler/receiver.py` (nghe ở 127.0.0.1:8765, ghi vào `raw/`)
2. Trong tab moon.vn: nạp `crawler/inpage.js` rồi gọi `__crawl()` (bỏ qua bài đã có trong `raw/`).

## Gạch chân (câu phát âm)
- Phương án lưu dạng `t<u>a</u>lent` trong `options_json` (Markdown hiển thị được; khi làm đề LaTeX đổi `<u>…</u>` thành `\underline{…}`).
- 226 câu suy ra tự động từ lời giải; 74 câu mơ hồ được đọc bằng mắt từ ảnh chụp, lưu ở `crawler/underline_visual.txt` (normalize.py ưu tiên file này).

## Phần Claude soạn bù (`supplement/`)
Moon không hiển thị nội dung của một số bài, trên cả web lẫn app, vì đó là dạng câu hỏi mà phần mềm của họ không nhận ra. Phần thay thế:
- `tf_passages.json`: 15 bài Passage, mỗi bài 4 câu True/False + 2 câu trắc nghiệm (90 câu), soạn từ đoạn văn gốc của Moon.
- `writing.json`: bài mẫu cho 12 đề viết (6 email/thư, 6 đoạn văn).
- `exercises.json`: 12 bài "Lời giải Text" kéo-thả, soạn mới theo đúng yêu cầu và chủ đề bài gốc (135 câu).
Sửa hoặc thêm câu thì chỉnh các file JSON này rồi chạy lại `normalize.py` và `export_md.py`.

## Giới hạn đã biết
- Câu hỏi GỐC của 15 bài True/False và 12 bài kéo-thả không lấy được: cả web lẫn app Android (đã thử qua adb, `crawler/app_capture.py`) đều báo "chưa được hỗ trợ" hoặc để trống. Phần thay thế xem mục `supplement/` ở trên. Nếu Moon sửa lỗi, crawl lại các bài này rồi bỏ phần bổ sung tương ứng.
- Bài viết (writing): Moon chỉ có đề; file PDF đính kèm (`pdf/`) chỉ là bảng tự chấm điểm. Bài mẫu do Claude soạn. Đề 6 bài viết thư thiếu phần thư gốc (là ảnh, không hiển thị).
- In đậm trong đề bị mất (không ảnh hưởng nội dung câu hỏi).
- 27 câu tự luận chưa tách được đáp án riêng (vẫn có lời giải đầy đủ).
