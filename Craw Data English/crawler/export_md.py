"""question_bank.db -> markdown/<course>/<group>/[<panel>/]<lesson>.md

Usage: python crawler/export_md.py
Images: uses media/<file> if download_media.py fetched it, otherwise the original URL.
"""
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "question_bank.db"
OUT = ROOT / "markdown"
MEDIA = ROOT / "media"


def slug(s, n=80):
    s = re.sub(r'[<>:"/\\|?*\n\r\t]', "", s or "").strip().rstrip(".")
    return re.sub(r"\s+", " ", s)[:n].strip() or "_"


def img_ref(url, md_dir):
    local = MEDIA / url.rsplit("/", 1)[-1]
    if local.exists():
        return Path(os.path.relpath(local, md_dir)).as_posix()
    return url


def hard_breaks(text):
    return "  \n".join(ln.strip() for ln in (text or "").split("\n") if ln.strip())


def test_md(con, L, md_dir):
    lid = L["id"]
    out = [f"# {L['name']}", "", f"- Nguồn: <{L['url']}>"]
    if L["question_format"]:
        out.append(f"- Dạng: {L['question_format']}")
    out.append("")
    passages = {p["id"]: p for p in con.execute("SELECT * FROM passages WHERE lesson_id=?", (lid,))}
    qs = con.execute("SELECT * FROM questions WHERE lesson_id=? ORDER BY seq", (lid,)).fetchall()
    sources = {q["source"] for q in qs}
    if "claude" in sources:
        out += ["> ⚠️ **Câu hỏi trong bài này do Claude soạn bù.** Nội dung gốc của Moon không hiển thị trên web/app "
                "nên không lấy được" + ("; đoạn văn là của Moon." if L["status"] == "unsupported_on_web"
                                        else "; bài được soạn mới theo đúng yêu cầu và chủ đề của bài gốc."), ""]
    elif "moon+claude_answer" in sources:
        out += ["> ✍️ Đề bài của Moon; **bài mẫu do Claude soạn** (Moon không cung cấp bài mẫu).", ""]
    if L["status"] != "ok" and not qs:
        out += [f"> Bài không mở được (trạng thái: {L['status']}).", ""]
        return "\n".join(out)

    cur_section, shown_passages = None, set()
    for q in qs:
        if q["section"] and q["section"] != cur_section:
            cur_section = q["section"]
            out += [f"## {cur_section}", ""]
        pid = q["passage_id"]
        if pid and pid not in shown_passages:
            shown_passages.add(pid)
            psec = passages[pid]["section"]
            if psec and psec != cur_section and not q["section"]:
                out += [f"## {psec}", ""]
            out += [hard_breaks(passages[pid]["text"]), ""]
        out += [f"**Câu {q['number']}.** " + hard_breaks(q["stem"] or ""), ""]
        for u in json.loads(q["media"] or "[]"):
            out += [f"![câu {q['number']}]({img_ref(u, md_dir)})", ""]
        if q["type"] == "true_false":
            out.append("- True / False")
        for k, v in json.loads(q["options_json"] or "{}").items():
            out.append(f"- {k}. {v}")
        out.append("")

    extra = con.execute("SELECT url FROM lesson_media WHERE lesson_id=?", (lid,)).fetchall()
    if extra:
        out += ["## Hình ảnh khác trong bài", ""] + [f"![]({img_ref(r['url'], md_dir)})" for r in extra] + [""]

    out += ["---", "", "<details>", "<summary><b>Đáp án & lời giải</b> (bấm để mở)</summary>", ""]
    out += ["**Đáp án:** " + " · ".join(f"{q['number']}.{q['answer'] or '?'}" for q in qs
                                        if q["answer"] and len(q["answer"]) <= 16), ""]
    for p in passages.values():
        if p["explanation"]:
            out += ["### Đoạn văn hoàn chỉnh / dịch", "", hard_breaks(p["explanation"]), ""]
    for q in qs:
        ans = q["answer"] or "?"
        out += [f"### Câu {q['number']} — {ans if len(ans) <= 16 else ''}".rstrip(" —"), ""]
        if len(ans) > 16:
            label = "Bài mẫu (Claude soạn)" if q["source"] == "moon+claude_answer" else "Đáp án"
            out += [f"**{label}:**", "", hard_breaks(ans), ""]
        out += [hard_breaks(q["explanation"]), ""]
    out += ["</details>", ""]
    return "\n".join(out)


def vocab_md(con, L):
    words = con.execute("SELECT * FROM vocab WHERE lesson_id=? ORDER BY number", (L["id"],)).fetchall()
    out = [f"# {L['name']}", "", f"- Nguồn: <{L['url']}>", f"- Số từ: {len(words)}", "",
           "| # | Từ | Loại | Phiên âm | Nghĩa |", "|---|---|---|---|---|"]
    esc = lambda s: (s or "").replace("|", "\\|").replace("\n", " ")
    for w in words:
        out.append(f"| {w['number']} | **{esc(w['word'])}** | {esc(w['pos'])} | {esc(w['ipa'])} | {esc(w['meaning_vi'])} |")
    out.append("")
    detail = [w for w in words if w["example"] or w["word_family"] or w["collocations"] or w["syn_ant"]]
    if detail:
        out += ["## Chi tiết", ""]
        for w in detail:
            out += [f"### {w['word']}", ""]
            for label, col in (("Ví dụ", "example"), ("Họ từ", "word_family"),
                               ("Cụm từ liên quan", "collocations"), ("Đồng nghĩa / Trái nghĩa", "syn_ant")):
                if w[col]:
                    out.append(f"- **{label}:** {esc(w[col])}")
            out.append("")
    return "\n".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT l.*, c.name AS course_name, g.name AS group_name, p.name AS panel_name
        FROM lessons l JOIN courses c ON c.id=l.course_id
        JOIN groups_ g ON g.id=l.group_id LEFT JOIN panels p ON p.id=l.panel_id""").fetchall()
    n = 0
    for r in rows:
        d = OUT / slug(r["course_name"]) / slug(r["group_name"])
        if r["panel_name"]:
            d = d / slug(r["panel_name"])
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{slug(r['name'])} [{r['id']}].md"
        f.write_text(vocab_md(con, r) if r["kind"] == "vocab" else test_md(con, r, d), encoding="utf-8")
        n += 1
    print(f"Đã xuất {n} file Markdown vào {OUT.name}/")


if __name__ == "__main__":
    main()
