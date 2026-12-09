# Kế hoạch: Đưa các project lên production + làm portfolio cá nhân

## Trạng thái hiện tại (cập nhật 2026-12-09)

**Đã làm**
- Commit `cb3a915`: push 3 folder `Craw Data English`, `Employee Grading System`, `Gym Excercise` (3945 file). Trước đó đã gỡ `.git` riêng của `Gym Excercise` (clone từ `hasaneyldrm/exercises-dataset`) để push đủ file.
- Đã khảo sát bề nổi mọi project và lập plan này. **Chưa bắt đầu task nào.**

**Đang chờ, chỉ có trên máy cũ**
- `Photography Portfolio/` đã được chuyển vào `archive_test_project/` (folder này bị gitignore). Nhưng việc xoá folder cũ chưa được commit, nên trên GitHub `Photography Portfolio/` vẫn còn → xử lý ở T03.
- Chưa có trên GitHub:
  - `My Prompt Enhance Bot/`: có API key thật, phải làm T01 trước khi push.
  - `Phurba Transaltion Realtime/`
  - `Shakya Shri Website/`
  - `IT Consultant Challenge/99_luu_tru/`
- Nằm trong .gitignore, chỉ có trên máy cũ: `archive_test_project/`, `Error_Coding_Folder/`, `Web Scrawing Python/Output/`.
- Repo GitHub đã đổi tên thành `AlecVOV/chilonthon_web-based_projects`. Remote cũ vẫn chạy nhờ redirect.

**Việc tiếp theo:** T01.

## ⚠️ Trước khi bỏ máy cũ
Những gì ở mục "Đang chờ" **chỉ có trên máy cũ**. Trước khi đổi máy:
1. Làm T01, rồi push 3 project chưa track (T03).
2. Copy thủ công `archive_test_project/`, `Error_Coding_Folder/` và `IT Consultant Challenge/99_luu_tru/` sang ổ cứng ngoài hoặc Drive, nếu còn cần.

## Bắt đầu trên máy mới
1. Cài Git, Node.js LTS, Python 3.12, Docker Desktop, Claude Code, và .NET SDK đúng phiên bản ghi trong `MyChatbot.csproj`. PHP/MySQL chạy qua Docker.
2. `git clone https://github.com/AlecVOV/chilonthon_web-based_projects.git`
3. Mở Claude Code ở thư mục gốc repo và gõ: *"làm task tiếp theo trong CLAUDE_PLAN.md"*. Claude sẽ tự đọc `CLAUDE.md`.

## Context
- Đây là monorepo khoảng 18 folder: đồ án Swinburne, bài dự thi, hackathon, project cá nhân và project làm cho khách. Hầu hết mới chạy được trên máy local, README không đồng đều và chưa có live demo.
- **Mục tiêu:** mỗi project được chọn đều có link chạy thật (HTTPS), giao diện chỉn chu và README rõ ràng. Thêm một **trang portfolio song ngữ EN/VI** để gom tất cả lại làm hồ sơ xin việc.
- Plan dựa trên khảo sát **bề nổi** (stack, file cấu hình, README), chưa đọc sâu code. **Mỗi phiên Claude làm 1 task `T..`.**
- **Đã chốt (2026-12-09):** giữ 1 monorepo. Dùng free tier (Oracle Always Free, Cloudflare, AWS). Portfolio có nút chuyển EN/VI. Craw Data English giữ nguyên và không đưa vào portfolio.

## Kiểm kê (bề nổi) và nơi deploy

Tier A = flagship (case study đầy đủ). Tier B = live demo và polish nhẹ. Tier C = trang tĩnh hoặc làm nhanh.

| # | Folder hiện tại → tên mới | Stack (bề nổi) | Deploy | Tier |
|---|---|---|---|---|
| 1 | `IT Consultant Challenge` → `sitedesk` | Next.js + FastAPI + Postgres/pgvector + mock-pos, có sẵn docker-compose | Oracle VM (Coolify) | A |
| 2 | `Software Vulnerability Detection (Reconnaise.ai)` → `reconnaise-ai` | React/Vite + Python API (ML model) + compose | FE: Cloudflare Pages · API: Oracle VM | A |
| 3 | `Phurba Transaltion Realtime` → `phurba-live-translation` | React/Vite + AWS Amplify Gen2 + Gemini, có chế độ `npm run demo` | AWS Amplify (bản thật) + Pages (bản demo) | A |
| 4 | `Shakya Shri Website` → `shakya-shri-website` | Next.js + Payload CMS 3 + Postgres (1 container), đang làm dở | Oracle VM + R2 (media) | A |
| 5 | `Pharmacy Website` → `pharmacy-website` | Nuxt + Prisma | Oracle VM | B |
| 6 | `ITea Lab Fund Management` → `itea-lab-fund-manager` | Nuxt + Prisma | Oracle VM | B |
| 7 | `Fit Club Management` → `fitclub-management` | Vue 3 + Vite + Tailwind (kèm folder draft) | Cloudflare Pages | B |
| 8 | `Recruitment Website For HR` → `hr-recruitment-website` | PHP + MySQL | Oracle VM (php-apache + MariaDB) | B |
| 9 | `My Prompt Enhance Bot` → `prompt-enhance-bot` | ASP.NET Core MVC + Gemini | Oracle VM (Docker arm64) | B |
| 10 | `Employee Grading System` → `employee-grading-system` | NestJS + Next.js (mới là bộ khung starter) + pitch hackathon | Cần build MVP trước | B (concept) |
| 11 | `Ice Cream Website` → `ice-cream-website` | HTML/CSS tĩnh | Cloudflare Pages | C |
| 12 | `Trung Nguyên Web for PRM30001` → `trung-nguyen-coffee` | HTML/JS tĩnh (trước đây deploy lên Azure SWA) | Cloudflare Pages | C |
| 13 | `Snake Game Project` → `snake-game` | Python (game desktop) | pygbag → WebAssembly → Pages | C |
| 14 | `Web Scrawing Python` → `wikipedia-scraper` | Script Python | Chỉ làm README + output mẫu | C |
| — | `Gym Excercise` | Clone từ repo của người khác (`hasaneyldrm/exercises-dataset`, MIT; ảnh thuộc © Gym visual) | Không đưa vào portfolio | — |
| — | `Craw Data English` | Crawler cá nhân + nội dung khoá học trả phí | **Giữ nguyên, không động vào** | — |
| — | `archive_test_project/` (Photography Portfolio), `Error_Coding_Folder/` | Đã nằm trong .gitignore | Bỏ qua | — |

## Kiến trúc hosting (miễn phí, chỉ tốn tiền domain)

```
Cloudflare: DNS + proxy + SSL. Domain mua qua Cloudflare Registrar, khoảng $10/năm (khoản tiền duy nhất)
├─ <domain>                     → Cloudflare Pages: portfolio (Astro, EN/VI)
├─ icecream. trungnguyen. fitclub. snake. reconnaise.  → Cloudflare Pages
├─ sitedesk. shakya. pharmacy. itea. hr. promptbot. api-reconnaise. → Oracle VM
│     Oracle Always Free Ampere A1 (4 OCPU / 24GB RAM, Ubuntu, Docker + Coolify)
│     ├─ Postgres 16 + pgvector (mỗi app 1 database/user riêng) · MariaDB (cho HR)
│     └─ backup hằng ngày → Cloudflare R2
├─ R2: ảnh/video demo, media của Payload (free 10GB, không tính phí egress)
└─ phurba.<domain>              → AWS Amplify Hosting (backend Gen2)
```

Deploy monorepo:
- **Cloudflare Pages:** mỗi project là 1 Pages project, đặt *Root directory* và *Build watch paths*.
- **Coolify:** đặt *Base directory* và *Watch paths* cho từng app.
- **Amplify:** khai báo `appRoot` trong `amplify.yml`.

## Phase và task (S ≈ 1 phiên, M ≈ 2–3 phiên, L = nhiều phiên)

**Nếu ít thời gian, ưu tiên theo thứ tự:** P0 → T13 → P3 → T24 → T19 → T26.

### P0 — Bảo mật và dọn dẹp (làm trước tiên)
- [ ] **T01 (S)** `My Prompt Enhance Bot/appsettings.json` đang chứa **Gemini API key thật** (chưa commit).
  - Revoke/rotate key trên Google AI Studio.
  - Chuyển key sang `dotnet user-secrets` hoặc biến môi trường `Gemini__ApiKey`; trong file chỉ để placeholder.
  - Đảm bảo `.gitignore` đã bỏ qua `bin/` và `obj/`.
  - *Xong khi:* `git grep -n "AIza"` không ra kết quả.
- [ ] **T02 (S)** Chạy `gitleaks detect` trên toàn repo, tính cả lịch sử commit; rotate mọi key bị lộ. Với HR Recruitment: lấy thông tin đăng nhập DB qua `getenv()`.
- [ ] **T03 (S)** Dọn git:
  - Commit việc xoá `Photography Portfolio/` (đã chuyển vào `archive_test_project/`) và gỡ nó khỏi README root.
  - Thêm `IT Consultant Challenge/99_luu_tru/` vào ignore.
  - `git remote set-url` sang tên repo mới.
  - Add 3 folder chưa track (Phurba, Shakya Shri, Prompt Bot) **sau khi** xong T01–T02.

### P1 — Chuẩn hoá monorepo
- [ ] **T04 (S)** Đổi tên folder theo bảng trên bằng `git mv`, đặt phẳng ở root, thêm `portfolio/` và `infra/`.
  - Lý do: dấu cách, dấu tiếng Việt và dấu ngoặc làm hỏng path filter của CI, Docker build context và base directory của Coolify.
  - Không đổi tên `Craw Data English/` và `Gym Excercise/`.
  - Cập nhật tên folder mới trong `CLAUDE.md` và file này.
- [ ] **T05 (S)** Chuẩn hoá từng project:
  - Thêm `.env.example`.
  - Chỉ giữ **1 lockfile**: Employee frontend hiện có cả `bun.lock`, `yarn.lock` và `package-lock.json`.
  - Pin phiên bản runtime (`engines`/`.nvmrc`, `.python-version`).
  - Lấy API URL từ env, không hardcode `localhost`.
- [ ] **T06 (S)** Viết README template (mẫu ở dưới). Biến README root thành bảng index: Project | Mô tả | Stack | Live | Code.
- [ ] **T07 (S)** Tạo GitHub Actions `ci.yml`, mỗi project có filter `paths:` riêng: install → lint → build. Thêm `lychee` để kiểm tra link chết.

### P2 — Hạ tầng
- [ ] **T08 (S)** Mua domain trên Cloudflare. Nếu chưa mua: dùng `*.pages.dev` cho các site trên Pages và `sslip.io` cho VM.
- [ ] **T09 (M)** Oracle Cloud:
  - Chọn home region có máy A1 (Singapore hoặc Tokyo). Home region **không đổi được** về sau.
  - Tạo VM A1 4 OCPU / 24GB, Ubuntu 24.04.
  - **Nâng tài khoản lên Pay-As-You-Go.** Vẫn miễn phí trong hạn mức Always Free, nhưng tránh bị thu hồi VM khi máy ít hoạt động. Đặt budget alert.
  - Mở port 80/443 ở **cả** Security List **lẫn iptables trong VM** (image của Oracle chặn sẵn).
  - Cài Docker và Coolify. Chỉ cho đăng nhập SSH bằng key; bật fail2ban.
- [ ] **T10 (S)** Trên Coolify: tạo Postgres 16 + pgvector và MariaDB; lên lịch backup sang R2.
- [ ] **T11 (S)** Cloudflare: nối repo vào Pages, tạo bucket R2 `media`, bật Web Analytics, lấy key Turnstile.
- [ ] **T12 (S)** Giám sát: UptimeRobot (bản free) cho mọi URL, budget alert $1 trên AWS, Coolify gửi thông báo.

### P3 — Portfolio hub và quick wins (để sớm có thứ show)
- [ ] **T13 (M)** `portfolio/`:
  - Astro + Tailwind, i18n `/en` và `/vi` có nút chuyển.
  - Content collection `projects/*.md` gồm: title, summary EN+VI, stack, vai trò, tier, link live/code, screenshot.
  - Các trang: Home (hero + project nổi bật), Projects (lọc theo stack), Case study (Tier A), About + CV PDF, Contact (Pages Function + Turnstile).
  - Có OG image, sitemap, dark mode. Deploy lên domain gốc.
  - Project chưa deploy thì gắn badge "Coming soon".
- [ ] **T14 (S)** Ice Cream: làm responsive, thêm meta tag, deploy lên Pages.
- [ ] **T15 (S)** Trung Nguyên: thêm disclaimer *"student project, not affiliated with Trung Nguyên"*. Sửa mã môn cho thống nhất (tên folder ghi PRM30001, README ghi SWE40006). Deploy.
- [ ] **T16 (S)** Fit Club: thay README mặc định của template Vite, cất folder `vọc bằng agent (draft)`, deploy lên Pages. Nếu cần backend thì dùng mock hoặc localStorage.
- [ ] **T17 (M)** Snake: port sang pygbag (vòng lặp game chạy async) để chơi được trên web.
- [ ] **T18 (S)** Wikipedia scraper: viết README, thêm output mẫu và ảnh. Chỉ liệt kê ở mục "Other".

### P4 — Các project có backend (chạy trên Oracle VM)
- [ ] **T19 (M)** Reconnaise.ai: viết Dockerfile arm64 cho API (kiểm tra model khoảng 100MB load được trên ARM). FE deploy lên Pages với `VITE_API_URL`. Cấu hình CORS và rate limit.
- [ ] **T20 (M)** HR Recruitment:
  - Dockerfile `php:apache` + MariaDB.
  - Seed sẵn job mẫu, tạo tài khoản demo.
  - Rà SQL injection (dùng prepared statements) và XSS.
- [ ] **T21 (M)** Pharmacy:
  - Xem provider trong `prisma/schema.prisma`; nếu là SQLite thì chuyển sang Postgres.
  - Nuxt preset `node-server`, viết Dockerfile.
  - Chạy `prisma migrate deploy` + seed, tạo tài khoản demo.
- [ ] **T22 (M)** ITea Lab: làm như T21, thay README của Nuxt starter.
- [ ] **T23 (M)** Prompt Bot: dùng image `mcr.microsoft.com/dotnet/aspnet` (multi-arch), key truyền qua env, rate limit theo IP để giữ quota Gemini.

### P5 — Các project flagship
- [ ] **T24 (L)** SiteDesk:
  - Chạy `05_source_code/docker-compose.yml` trên Coolify, dùng chung Postgres pgvector.
  - Seed catalog demo. Bật chế độ chỉ dùng rules (rules-only fallback) khi hết quota AI.
  - Video demo đưa lên R2/YouTube, **không commit vào git**.
  - Thêm sơ đồ kiến trúc vào README.
- [ ] **T25 (L)** Shakya Shri:
  - Tiếp tục theo `docs/06-ke-hoach.md`.
  - Deploy container + Postgres; media của Payload lưu lên R2 qua S3 adapter.
  - Dùng domain của đạo tràng. **Xin phép** trước khi đưa lên portfolio.
- [ ] **T26 (M)** Phurba:
  - Deploy lên Amplify, cấu hình `appRoot` cho monorepo.
  - **Bản demo công khai** = build `npm run demo` lên Pages (không tốn chi phí AWS/Gemini).
  - Bản thật bắt buộc đăng nhập.
- [ ] **T27 (L, tuỳ chọn)** Employee Grading: build MVP theo `Idea_Log.md`, hoặc trình bày dạng "Hackathon concept" (pitch PDF/PNG).

### P6 — Hoàn thiện hồ sơ
- [ ] **T28 (M)** Mỗi project Tier A/B:
  - 3–5 screenshot (desktop + mobile) và 1 GIF/video 30–60 giây.
  - Cập nhật nội dung trên portfolio, gỡ badge "Coming soon".
- [ ] **T29 (S)** Viết GitHub profile README (repo `AlecVOV/AlecVOV`), pin monorepo, gắn link portfolio vào CV và LinkedIn.

## Definition of Done cho mỗi project
- [ ] Clone sạch về → làm theo README → chạy được (đã tự thử)
- [ ] Không có secret trong repo; `.env.example` liệt kê đủ biến
- [ ] CI xanh; có HTTPS và subdomain riêng; favicon, title, OG image đúng
- [ ] Responsive từ 375px đến 1440px; có trạng thái loading, empty, error
- [ ] Lighthouse ≥ 90 với site tĩnh, ≥ 80 với app
- [ ] Ghi tài khoản demo hoặc có seed data ngay trên trang; dữ liệu demo tự reset định kỳ
- [ ] Form công khai và endpoint gọi AI có rate limit + Turnstile
- [ ] Đã thêm vào UptimeRobot

**README template:** Tên + 1 câu mô tả (EN/VI) → Live demo + ảnh → Bài toán và tính năng → Stack + sơ đồ kiến trúc → Vai trò của mình → Chạy local → Credits/License.

## Verification
- Mỗi task có tiêu chí "Xong khi" riêng. Xong thì tick `[x]` và ghi vào Nhật ký.
- Kiểm tra toàn cục:
  - `gitleaks detect` không ra gì.
  - CI xanh với mọi path.
  - `lychee` không báo link chết trong README và portfolio.
  - UptimeRobot xanh liên tục 7 ngày.
- Thử tay: mở portfolio trên điện thoại, chuyển EN/VI, bấm hết các link Live/Code. Thử clone sạch mỗi tier 1 project trên GitHub Codespaces.

## Rủi ro và ghi chú
- **Oracle A1:** khi tạo VM hay báo "Out of host capacity", cứ thử lại hoặc đổi availability domain. Mọi Docker image phải có bản arm64.
- **RAM:** 24GB đủ cho khoảng 8 app + DB. Nên đặt giới hạn memory cho từng container, nhất là phần ML và embeddings.
- **AWS free tier** tuỳ tuổi tài khoản: tài khoản tạo từ 7/2025 trở đi dùng credit. Luôn đặt budget alert.
- **Craw Data English:** giữ nguyên theo quyết định. Lưu ý: nếu repo để public thì ai có link cũng tải được. Muốn ẩn về sau thì dùng `git filter-repo`. Exam generator chạy local sẽ là một plan riêng.
- **Gym Excercise:** nếu sau này làm app riêng dựa trên dataset này thì phải giữ attribution © Gym visual và giới hạn ảnh 180×180.

## Nhật ký
| Ngày | Việc | Commit |
|---|---|---|
| 2026-12-09 | Push 3 folder Craw Data English, Employee Grading System, Gym Excercise | `cb3a915` |
| 2026-12-09 | Thêm `CLAUDE_PLAN.md` và `CLAUDE.md` ở root | commit thêm 2 file này |
