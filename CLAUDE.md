# Hướng dẫn cho Claude: monorepo các project cá nhân

Repo này gom các project cá nhân, đồ án Swinburne, bài dự thi và hackathon.
Mục tiêu hiện tại: đưa các project lên production và làm trang portfolio song ngữ EN/VI để làm hồ sơ.

## Đọc trước khi làm
1. `CLAUDE_PLAN.md`: kế hoạch tổng, trạng thái hiện tại, task nào đã xong, task nào làm tiếp.
2. Nếu task nằm trong project có `CLAUDE.md` riêng (IT Consultant Challenge, Shakya Shri Website, Phurba Transaltion Realtime) thì đọc thêm file đó.

## Cách làm việc
- Mỗi phiên làm MỘT task `T..` trong `CLAUDE_PLAN.md`. Ưu tiên task người dùng chỉ định; nếu không có thì làm task chưa xong đầu tiên theo thứ tự ưu tiên ghi trong plan.
- Chỉ khảo sát đủ cho task đang làm, không đọc sâu cả repo.
- Xong task thì đánh dấu `[x]`, thêm 1 dòng vào "Nhật ký", cập nhật "Trạng thái hiện tại", rồi commit cùng code của task.
- Trao đổi với người dùng bằng tiếng Việt.

## Không được làm
- Không sửa, đổi tên hay xoá `Craw Data English/`: dữ liệu cá nhân, người dùng tự quản lý. Không đưa folder này lên portfolio.
- Không đưa `Gym Excercise/` lên portfolio như project của mình: đây là bản clone từ repo của người khác.
- Không commit secret (API key, mật khẩu, `.env`). Kiểm tra trước mỗi commit, ví dụ `git grep -n "AIza"` hoặc `gitleaks detect`.
- Không push và không deploy khi người dùng chưa yêu cầu.
