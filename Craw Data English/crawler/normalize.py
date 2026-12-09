"""raw/<course>/<lesson>.json (Flutter semantics nodes) -> question_bank.db (SQLite).

Usage: python crawler/normalize.py      # rebuilds the DB from every raw file (idempotent)
Prints a QA report: lessons/questions parsed, and any question missing answer/explanation
or any lesson where parsed answers != answer-key count.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
DB = ROOT / "question_bank.db"

SCHEMA = """
DROP TABLE IF EXISTS courses; DROP TABLE IF EXISTS groups_; DROP TABLE IF EXISTS panels;
DROP TABLE IF EXISTS lessons; DROP TABLE IF EXISTS passages; DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS vocab; DROP VIEW IF EXISTS v_questions; DROP TABLE IF EXISTS lesson_media;
CREATE TABLE courses  (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE groups_  (id INTEGER PRIMARY KEY, course_id INTEGER, name TEXT);
CREATE TABLE panels   (id INTEGER PRIMARY KEY, group_id INTEGER, name TEXT);
CREATE TABLE lessons  (
  id INTEGER PRIMARY KEY, course_id INTEGER, group_id INTEGER, panel_id INTEGER,
  name TEXT, kind TEXT, question_format TEXT, status TEXT, url TEXT, captured_at TEXT,
  n_questions INTEGER, n_key INTEGER);
CREATE TABLE passages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, lesson_id INTEGER, section TEXT, text TEXT, explanation TEXT,
  source TEXT DEFAULT 'moon');
CREATE TABLE questions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, lesson_id INTEGER, seq INTEGER, number INTEGER,
  source_qid TEXT, section TEXT, passage_id INTEGER, type TEXT, stem TEXT, options_json TEXT,
  answer TEXT, explanation TEXT, topic TEXT, tags TEXT, difficulty TEXT, media TEXT,
  used_count INTEGER DEFAULT 0,
  source TEXT DEFAULT 'moon');  -- 'moon' | 'claude' (Claude soạn bù) | 'moon+claude_answer' (đề Moon, bài mẫu Claude)
CREATE TABLE lesson_media (lesson_id INTEGER, url TEXT, visible_q TEXT);
CREATE TABLE vocab (
  id INTEGER PRIMARY KEY AUTOINCREMENT, lesson_id INTEGER, number INTEGER, word TEXT, pos TEXT,
  ipa TEXT, meaning_vi TEXT, example TEXT, word_family TEXT, collocations TEXT, syn_ant TEXT,
  topic TEXT);
CREATE INDEX idx_q_type ON questions(type);
CREATE INDEX idx_q_topic ON questions(topic);
CREATE VIEW v_questions AS
  SELECT q.*, l.name AS lesson_name, l.course_id, c.name AS course_name, g.name AS group_name,
         p.text AS passage_text, p.explanation AS passage_explanation
  FROM questions q JOIN lessons l ON l.id=q.lesson_id JOIN courses c ON c.id=l.course_id
  JOIN groups_ g ON g.id=l.group_id LEFT JOIN passages p ON p.id=q.passage_id;
"""

END_BUTTONS = {"Save", "Bình luận", "Video lời giải"}
NOISE = {"Báo lỗi nội dung", "Đề thi", "Giáo viên đã xác minh", "Bài liên quan", "Quay lại", "Tra ID",
         "Lưu bài", "Lưu từ", "PDF"}
RE_QSTART = re.compile(r"^(\d{1,3})\.(?:\s+|$)(.*)", re.S)
RE_ANSWER = re.compile(r"^Đáp án\s*:?\s*(.*)$", re.S)
RE_ID = re.compile(r"^ID \[(\d*)\]$")
RE_KEY = re.compile(r"^(\d+)\.\s*([A-H])$")
RE_SECTION = re.compile(r"^(?:[IVX]+\.|PART\s+\d+|Part\s+\d+)\s*\S", re.S)
RE_PART = re.compile(r"^Phần \d+$")
RE_PASSAGE_EXPL = re.compile(r"^(Ta có đoạn văn|Đoạn văn hoàn chỉnh|=> Tạm dịch|Tạm dịch|Dịch bài|Dịch đoạn)", re.I)
FORMAT_HINT = re.compile(r"(Trắc nghiệm|Tự luận|nhiều lựa chọn|Điền|Sắp xếp)", re.I)


def parse_options(text):
    opts, key = {}, None
    for line in text.split("\n"):
        m = re.match(r"^([A-H])\.\s*(.*)$", line.strip())
        if m:
            key = m[1]; opts[key] = m[2].strip()
        elif key:
            opts[key] = (opts[key] + " " + line.strip()).strip()
    return opts


def clean_nodes(data):
    """Drop sidebar + UI noise; turn end-of-question buttons into END markers."""
    lesson, course = data.get("lesson_name"), data.get("course_name")
    nodes, key = [], {}
    skip_next_short = False
    for n in data["nodes"]:
        t, r = n["t"].strip(), n.get("r")
        if skip_next_short:
            skip_next_short = False
            if len(t) < 40 and not RE_QSTART.match(t):
                continue
        if r == "button" and RE_KEY.match(t):
            m = RE_KEY.match(t); key[int(m[1])] = m[2]; continue
        if r == "button" and t == course:
            skip_next_short = True; continue  # next node = teacher name
        if course and t.startswith(course) and len(t) <= 2 * len(course) + 2:
            continue  # header button "<course> <course>" in the reloaded layout
        if t == lesson or t in NOISE or RE_PART.match(t):
            continue
        if r == "button" and t in END_BUTTONS:
            if nodes and nodes[-1] != "END":
                nodes.append("END")
            continue
        if r == "button" and not t:
            continue
        nodes.append({"t": t, "r": r})
    return nodes, key


RE_MATCH_ROW = re.compile(r"^(\d+)\s*-\s*\.\.\.")
RE_MATCH_ANS = re.compile(r"^(\d+)\s*[-–]\s*([A-H])\b")


def parse_matching(nodes):
    """'Which notice (A–H) says this (1-5)?' lessons: prompts are images; each '1 - ... 5 - ...'
    row starts one matching set; answers come from 'Đáp án: 1-E, ...' or 'N – X' lines."""
    texts = [n["t"] for n in nodes if n != "END"]
    starts = [i for i, t in enumerate(texts) if RE_MATCH_ROW.match(t)]
    questions = []
    for k, s in enumerate(starts):
        block = texts[s + 1: starts[k + 1] if k + 1 < len(starts) else len(texts)]
        nums = [int(x) for x in re.findall(r"(\d+)\s*-\s*\.\.\.", texts[s])]
        pairs = {}
        for t in block:
            m = re.match(r"^Đáp án\s*:?\s*(.*)$", t)
            if m:
                pairs.update({int(a): b for a, b in re.findall(r"(\d+)\s*[-–]\s*([A-H])", m[1])})
            m = RE_MATCH_ANS.match(t)
            if m:
                pairs.setdefault(int(m[1]), m[2])
        answer = ", ".join(f"{n}-{pairs.get(n, '?')}" for n in nums)
        expl = [t for t in block if not t.startswith("Đáp án")]
        questions.append({"number": k + 1, "qid": None, "section": f"Câu {nums[0]}–{nums[-1]}" if nums else None,
                          "passage_idx": None, "type": "matching", "stem": texts[s], "options": {},
                          "answer": answer, "expl": "\n".join(expl), "media": []})
    return questions


RE_POS = re.compile(r"Vị trí\s*\(?(\d+)\)?\s*:?\s*[Cc]họn\s*:?\s*([A-H])\b")


def parse_shared_options(nodes):
    """'Sentences have been removed from the text' lessons: one passage with blanks (1)..(n),
    shared options A..H at its end, explanation says 'Vị trí (n): chọn X'."""
    texts = [n["t"] for n in nodes if n != "END"]
    expl_i = next((i for i, t in enumerate(texts) if RE_POS.search(t)), None)
    if expl_i is None:
        return None
    psg_i = next((i for i in range(expl_i - 1, -1, -1) if re.search(r"\(\d+\)\s*_{3,}", texts[i])), None)
    if psg_i is None:
        return None
    psg = texts[psg_i]
    m = re.search(r"\s([A-H])\.\s", psg)
    opt_start = None
    for mm in re.finditer(r"(?:^|\s)A\.\s", psg):
        opt_start = mm.start()  # last "A. " in the passage = start of the shared option list
    body, opts_txt = (psg[:opt_start].strip(), psg[opt_start:]) if opt_start else (psg, "")
    options = {k: v.strip() for k, v in re.findall(r"([A-H])\.\s(.*?)(?=\s[A-H]\.\s|$)", opts_txt, re.S)}
    expl = " ".join(texts[expl_i:])
    instr = " ".join(texts[:psg_i]) or None
    pos = list(RE_POS.finditer(expl))
    questions = []
    for k, p in enumerate(pos):
        seg = expl[p.start(): pos[k + 1].start() if k + 1 < len(pos) else len(expl)].strip()
        questions.append({"number": int(p[1]), "qid": None, "section": instr, "passage_idx": 0,
                          "type": "cloze_sentence", "stem": None, "options": options, "answer": p[2],
                          "expl": seg, "media": []})
    head = expl[:pos[0].start()].strip() if pos else ""
    return {"question_format": "Điền câu vào đoạn văn", "key": {},
            "passages": [{"section": instr, "text": body, "explanation": head}],
            "questions": questions, "leftover_images": []}


RE_WRITING_PROMPT = re.compile(r"^Đề\s*(\d+)\s*[.:]\s*(.+)", re.S)


def parse_special(data, nodes):
    """Lessons the web app can't show as normal questions. Returns (status, parsed) or None."""
    texts = [n["t"] for n in nodes if n != "END"]
    joined = "\n".join(texts)
    if "Dạng câu hỏi này chưa được hỗ trợ" in joined:
        body = [t for t in texts if "chưa được hỗ trợ" not in t]
        return "unsupported_on_web", {"question_format": "True/False + trắc nghiệm (Moon không hiển thị được câu hỏi trên cả web lẫn app)", "key": {},
                                      "passages": [{"section": body[0] if body else None,
                                                    "text": "\n\n".join(body[1:]), "explanation": ""}] if body else [],
                                      "questions": [], "leftover_images": []}
    prompts = [RE_WRITING_PROMPT.match(t) for t in texts]
    prompts = [m for m in prompts if m]
    if prompts:
        qs = [{"number": int(m[1]), "qid": None, "section": None, "passage_idx": None, "type": "writing",
               "stem": m[2].strip(), "options": {}, "answer": None, "expl": None, "media": []} for m in prompts]
        return "ok", {"question_format": "Viết (writing) – Moon chỉ có đề + bảng tự chấm (PDF); bài mẫu do Claude soạn", "key": {},
                      "passages": [], "questions": qs, "leftover_images": []}
    return None


def parse_matching_by_pairs(data, nodes):
    """Matching lessons whose '1 - ...' prompt rows aren't exposed as text: rebuild sets of 5 from the
    'N – X' pairs in the answer/explanation lines; prompt images are attached to sets in order."""
    texts = [n["t"] for n in nodes if n != "END"]
    if not any(re.match(r"^Đáp án\s*:\s*\d+\s*[-–]\s*[A-H]", t) for t in texts):
        return None
    sets, cur_set, pairs = {}, None, {}
    for t in texts:
        for a, b in re.findall(r"(\d+)\s*[-–]\s*([A-H])\b", t) if t.startswith("Đáp án") else []:
            pairs[int(a)] = b
        m = RE_MATCH_ANS.match(t)
        if m:
            pairs.setdefault(int(m[1]), m[2])
            cur_set = (int(m[1]) - 1) // 5
        if cur_set is not None and not t.startswith("Đáp án"):
            sets.setdefault(cur_set, []).append(t)
    imgs = [i["url"] for i in data.get("images") or []]
    questions = []
    for s in sorted(sets):
        nums = range(s * 5 + 1, s * 5 + 6)
        questions.append({"number": s + 1, "qid": None, "section": f"Câu {nums[0]}–{nums[-1]}", "passage_idx": None,
                          "type": "matching", "stem": f"Nối các câu {nums[0]}–{nums[-1]} với thông báo A–H phù hợp (xem ảnh).",
                          "options": {}, "answer": ", ".join(f"{n}-{pairs.get(n, '?')}" for n in nums),
                          "expl": "\n".join(sets[s]), "media": [imgs[s]] if s < len(imgs) else []})
    return {"question_format": "Nối (matching)", "passages": [], "questions": questions, "key": {},
            "leftover_images": [{"url": u, "visibleQ": None} for u in imgs[len(questions):]]}


def parse_test(data):
    nodes, key = clean_nodes(data)
    if not any(n != "END" and n["r"] == "radiogroup" for n in nodes) and \
            not any(n != "END" and RE_MATCH_ROW.match(n["t"]) for n in nodes):
        mp = parse_matching_by_pairs(data, nodes)
        if mp:
            return mp
    special = parse_special(data, nodes)
    if special:
        data["_status_override"] = special[0]
        return special[1]
    if not any(n != "END" and n["r"] == "radiogroup" for n in nodes):
        shared = parse_shared_options(nodes)
        if shared:
            return shared
    if sum(1 for n in nodes if n != "END" and RE_MATCH_ROW.match(n["t"])) >= 1 and \
            not any(n != "END" and n["r"] == "radiogroup" for n in nodes):
        qs = parse_matching(nodes)
        return {"question_format": "Nối (matching)", "passages": [], "questions": qs, "key": key,
                "leftover_images": data.get("images") or []}
    is_node = lambda x: x != "END"
    # anchors: "Đáp án ..." nodes (dedupe consecutive repeats that scrolling can produce)
    # A real answer line is "Đáp án X" followed (within 2 nodes) by the "ID [..]" line; "Đáp án: ..."
    # lines inside explanations are not anchors.
    def is_anchor(i):
        n = nodes[i]
        if not (is_node(n) and RE_ANSWER.match(n["t"])):
            return False
        return any(is_node(nodes[j]) and RE_ID.match(nodes[j]["t"]) for j in range(i + 1, min(i + 3, len(nodes))))
    anchors = [i for i in range(len(nodes)) if is_anchor(i)]
    if not anchors:
        anchors = [i for i, n in enumerate(nodes) if is_node(n) and re.match(r"^Đáp án\s+[^:\s]", n["t"])]
    # Multi-blank fill-in questions have no "Đáp án" line: the "ID [..]" line itself is the anchor.
    covered = {j for a in anchors for j in range(a, a + 3)}
    id_only = [i for i, n in enumerate(nodes) if is_node(n) and RE_ID.match(n["t"]) and i not in covered]
    anchors = sorted(anchors + id_only)

    questions, passages = [], []
    section, passage_idx = None, None
    question_format = None
    prev_end = 0  # index after previous question's explanation END
    seen_qids = set()

    for a in anchors:
        # find radiogroup right before anchor (optional)
        rg = a - 1 if a - 1 >= 0 and is_node(nodes[a - 1]) and nodes[a - 1]["r"] == "radiogroup" else None
        stem_end = rg if rg is not None else a
        # walk back to the question-number node, not crossing prev_end
        start = None
        for j in range(stem_end - 1, prev_end - 1, -1):
            if is_node(nodes[j]) and RE_QSTART.match(nodes[j]["t"]) and nodes[j]["r"] != "radiogroup":
                start = j; break
        if start is None:
            start = stem_end  # unnumbered question: stem is empty

        # pre-region (between previous question and this one): format / sections / passages
        pre = [n for n in nodes[prev_end:start] if is_node(n)]
        p_text, p_expl = [], []
        for n in pre:
            t = n["t"]
            if question_format is None and not questions and FORMAT_HINT.search(t) and len(t) < 60:
                question_format = t; continue
            if RE_SECTION.match(t) and len(t) < 150:
                section = t; passage_idx = None; continue
            if RE_PASSAGE_EXPL.match(t) or p_expl:
                p_expl.append(t)
            else:
                p_text.append(t)
        if p_text or p_expl:
            if p_text:
                passages.append({"section": section, "text": "\n\n".join(p_text), "explanation": "\n".join(p_expl)})
                passage_idx = len(passages) - 1
            elif passage_idx is not None:  # explanation-only block belongs to current passage
                passages[passage_idx]["explanation"] = "\n".join(filter(None, [passages[passage_idx]["explanation"], *p_expl]))

        m = RE_QSTART.match(nodes[start]["t"]) if start < stem_end else None
        number = int(m[1]) if m else None
        stem_parts = ([m[2].strip()] if m and m[2].strip() else []) + \
                     [n["t"] for n in nodes[start + 1:stem_end] if is_node(n) and not re.match(r"^\(\d+\)$", n["t"])]
        options = parse_options(nodes[rg]["t"]) if rg is not None else {}

        if RE_ID.match(nodes[a]["t"]):  # ID-only anchor (multi-blank fill-in)
            ans_txt, k = "", a
        else:
            ans_txt = RE_ANSWER.match(nodes[a]["t"])[1].strip()
            k = a + 1
        if not ans_txt and k < len(nodes) and is_node(nodes[k]) and not RE_ID.match(nodes[k]["t"]):
            ans_txt = nodes[k]["t"]; k += 1
        qid = None
        if k < len(nodes) and is_node(nodes[k]) and RE_ID.match(nodes[k]["t"]):
            qid = RE_ID.match(nodes[k]["t"])[1] or None; k += 1
        expl = []
        while k < len(nodes) and nodes[k] != "END" and k not in anchors:
            if is_node(nodes[k]) and not RE_ID.match(nodes[k]["t"]):
                expl.append(nodes[k]["t"])
            k += 1
        prev_end = k + 1 if k < len(nodes) and nodes[k] == "END" else k

        # Open (typed-answer) questions: the app echoes the correct answer in the input box
        # right before "Đáp án ...", so drop it from the stem.
        if not options and stem_parts and ans_txt and stem_parts[-1].strip() == ans_txt.strip():
            stem_parts = stem_parts[:-1]
        if qid and qid != "0" and qid in seen_qids:
            continue  # duplicate from scroll overlap
        if qid:
            seen_qids.add(qid)
        letter = re.match(r"^([A-H])\b", ans_txt)
        answer = letter[1] if (options and letter) else ans_txt
        if not answer and expl:
            # full answer sentence = the English sentence right before "Giải thích" in the explanation
            em = re.search(r"([A-Z][^À-ỹ]*?[.?!])\s*(?:Giải thích|Dịch|Tạm dịch|=>)", " ".join(expl))
            answer = em[1].strip() if em else None
        if options:
            qtype = "mcq"
            if section and re.search(r"arrang|sắp xếp", section, re.I):
                qtype = "arrangement"
            elif not stem_parts and passage_idx is not None:
                qtype = "cloze_mcq"
            elif passage_idx is not None:
                qtype = "reading_mcq"
        else:
            qtype = "open"
        questions.append({"number": number, "qid": qid, "section": section, "passage_idx": passage_idx,
                          "type": qtype, "stem": "\n".join(stem_parts), "options": options,
                          "answer": answer, "expl": "\n".join(expl)})

    for i, q in enumerate(questions, 1):
        if q["number"] is None:
            q["number"] = i
        if not q["answer"] and key.get(q["number"]):
            q["answer"] = key[q["number"]]
        q["media"] = []

    # Images: logged in load order with the question numbers visible at that moment.
    # Give each one to the first visible question that has no stem text and no image yet;
    # anything that doesn't fit stays at lesson level (lesson_media).
    leftovers = []
    for img in data.get("images") or []:
        vq = img.get("visibleQ")
        cands = [q for q in questions if not q["media"] and not q["stem"]
                 and (vq is None or vq[0] - 1 <= q["number"] <= vq[1] + 1)]
        if cands:
            cands[0]["media"].append(img["url"])
        else:
            leftovers.append(img)
    return {"question_format": question_format, "passages": passages, "questions": questions, "key": key,
            "leftover_images": leftovers}


def parse_vocab(data):
    words = []
    for n in data["nodes"]:
        m = re.match(r"^(\d+)\.\s+(.+)$", n["t"], re.S)
        if not m or "\n" not in n["t"]:
            continue
        lines = [x.strip() for x in m[2].split("\n")]
        word = lines[0]
        rest = lines[1:]
        ipa = pos = meaning = None
        if rest:
            im = re.search(r"/[^/]+/", rest[0])
            if im:
                ipa = im[0]
                pos = (rest[0][:im.start()] + rest[0][im.end():]).strip() or None
                rest = rest[1:]
        if rest and not rest[0].endswith(":"):
            meaning = rest[0]; rest = rest[1:]
        fields, cur = {}, None
        for ln in rest:
            if ln.endswith(":") and len(ln) < 40:
                cur = ln[:-1].strip(); fields[cur] = []
            elif cur:
                fields[cur].append(ln)
        g = lambda *names: next(("\n".join(fields[x]) for x in names if x in fields), None)
        words.append({"number": int(m[1]), "word": word, "pos": pos, "ipa": ipa, "meaning": meaning,
                      "example": g("Ví dụ"), "family": g("Họ từ"), "colloc": g("Cụm từ liên quan"),
                      "synant": g("Đồng nghĩa / Trái nghĩa", "Đồng nghĩa/Trái nghĩa")})
    if not words:
        # list layout: buttons "word\n/ipa/\nmeaning" or "phrase\nmeaning" (no numbering)
        ui = {"Bài liên quan", "Quay lại", "Lưu bài", "Tra ID", "Lưu từ"}
        k = 0
        for n in data["nodes"]:
            t = n["t"]
            if n.get("r") != "button" or t in ui or "\n" not in t or t.startswith(data.get("course_name", "\0")):
                continue
            lines = [x.strip() for x in t.split("\n") if x.strip()]
            ipa = lines[1] if len(lines) > 2 and re.match(r"^/.+/$", lines[1]) else None
            meaning = lines[2] if ipa else (lines[1] if len(lines) > 1 else None)
            k += 1
            words.append({"number": k, "word": lines[0], "pos": None, "ipa": ipa, "meaning": meaning,
                          "example": None, "family": None, "colloc": None, "synant": None})
        return words
    uniq = {}
    for w in words:
        uniq.setdefault(w["number"], w)
    return [uniq[k] for k in sorted(uniq)]


UNDERLINE_FILE = ROOT / "crawler" / "underline_visual.txt"


def load_underline_overrides():
    """lesson:num | A | B | C | D  with the underlined part in [ ]  ->  {key: {"A": "t<u>a</u>lent", ..., "_part": "a"}}"""
    out = {}
    if not UNDERLINE_FILE.exists():
        return out
    for line in UNDERLINE_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, *opts = [x.strip() for x in line.split("|")]
        d = {k: re.sub(r"\[([^\]]+)\]", r"<u>\1</u>", o) for k, o in zip("ABCDEFGH", opts)}
        parts = {m.lower() for o in opts for m in re.findall(r"\[([^\]]+)\]", o)}
        d["_part"] = "/".join(sorted(parts))
        out[key] = d
    return out


UNDERLINE_OVERRIDES = load_underline_overrides()
underline_todo = []
_Q = r'["“”\'‘’]'
RE_UL = [re.compile(p, re.I) for p in (
    rf'phần gạch chân\s*(?:là\s*)?{_Q}([^"“”\']+?){_Q}',
    rf'(?:có|âm|đuôi|chữ|cụm)\s*{_Q}([^"“”\']+?){_Q}\s*(?:đều\s*)?(?:được\s*)?(?:phát âm|là âm|đọc)',
    rf'(?:âm|đuôi|chữ cái|chữ|cụm)\s*{_Q}([^"“”\']+?){_Q}',
    rf'{_Q}([a-z]{{1,5}}){_Q}\s*(?:đều\s*)?(?:được\s*)?(?:phát âm|đọc)',
)]


def underline_hint(expl):
    """The underlined letters of a pronunciation question, as named in its explanation."""
    if not expl:
        return None
    tail = expl.split("=>", 1)[1] if "=>" in expl else ""
    for text in (tail, expl):
        for rx in RE_UL:
            m = rx.search(text)
            if m and re.fullmatch(r"-?[A-Za-z]{1,6}", m[1].strip()):
                return m[1].strip().lstrip("-").lower()
    return None


def mark_underline(options, part):
    """Wrap the underlined part of each option in <u>…</u>; report whether any option was ambiguous."""
    out, ambiguous = {}, False
    for k, w in options.items():
        hits = [m.start() for m in re.finditer(re.escape(part), w, re.I)]
        if len(hits) > 1 and part in ("ed", "d", "s", "es"):
            hits = hits[-1:]
        if len(hits) == 1:
            i = hits[0]
            out[k] = f"{w[:i]}<u>{w[i:i + len(part)]}</u>{w[i + len(part):]}"
        else:
            out[k] = w
            ambiguous = True
    return out, ambiguous


SUPPLEMENT = ROOT / "supplement"


def load_supplements(con, problems):
    """Claude-written material for lessons whose content moon.vn does not display (source='claude').

    supplement/*.json = {"items": [ {
        "lesson_id": int,
        "passage": {"section": str, "text": str} | null,   # new passage; omit to reuse the lesson's own passage
        "questions": [ {"number", "type", "stem", "options": {}, "answer", "explanation", "section"?} ],
        "writing_answers": [ {"number", "answer", "explanation"} ]   # model answers for Moon's writing prompts
    } ] }
    """
    n = 0
    for f in sorted(SUPPLEMENT.glob("*.json")):
        for it in json.loads(f.read_text(encoding="utf-8"))["items"]:
            lid = it["lesson_id"]
            L = con.execute("SELECT group_id FROM lessons WHERE id=?", (lid,)).fetchone()
            if not L:
                problems.append(f"{f.name}: không có bài {lid}")
                continue
            topic = con.execute("SELECT name FROM groups_ WHERE id=?", (L[0],)).fetchone()[0]
            pid = None
            if it.get("passage"):
                pid = con.execute("INSERT INTO passages (lesson_id,section,text,explanation,source) VALUES (?,?,?,?,'claude')",
                                  (lid, it["passage"].get("section"), it["passage"]["text"], it["passage"].get("explanation", ""))).lastrowid
            elif it.get("questions"):
                r = con.execute("SELECT id, section, text FROM passages WHERE lesson_id=? ORDER BY id LIMIT 1", (lid,)).fetchone()
                pid = r[0] if r else None
                if r and len(r[1] or "") > 300 and len(r[2] or "") < 200:
                    # parser put the whole passage into `section` (no instruction line was rendered): swap back
                    sec, txt = r[1], r[2] or ""
                    head = re.match(r"^(Decide whether.*?question 5 and 6\.)\s*(.*)$", sec, re.S)
                    instr = head[1] if head else it.get("instruction", "Decide whether the statements from 1 to 4 are True or False and choose the correct answer (A, B, C or D) for question 5 and 6.")
                    body = head[2] if head else sec
                    con.execute("UPDATE passages SET section=?, text=? WHERE id=?", (instr, (body + "\n\n" + txt).strip(), pid))
            seq0 = con.execute("SELECT COALESCE(MAX(seq),0) FROM questions WHERE lesson_id=?", (lid,)).fetchone()[0]
            for i, q in enumerate(it.get("questions", []), 1):
                con.execute("INSERT INTO questions (lesson_id,seq,number,section,passage_id,type,stem,options_json,answer,"
                            "explanation,topic,tags,source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'claude')",
                            (lid, seq0 + i, q["number"], q.get("section"), pid if q.get("use_passage", True) else None,
                             q["type"], q["stem"], json.dumps(q.get("options", {}), ensure_ascii=False), q["answer"],
                             q["explanation"], topic, json.dumps(["Claude soạn"], ensure_ascii=False)))
                n += 1
            for w in it.get("writing_answers", []):
                cur = con.execute("UPDATE questions SET answer=?, explanation=?, source='moon+claude_answer' "
                                  "WHERE lesson_id=? AND number=? AND type='writing'",
                                  (w["answer"], w["explanation"], lid, w["number"]))
                if not cur.rowcount:
                    problems.append(f"{f.name}: bài {lid} không có đề viết số {w['number']}")
                n += 1
            cnt = con.execute("SELECT COUNT(*) FROM questions WHERE lesson_id=?", (lid,)).fetchone()[0]
            con.execute("UPDATE lessons SET n_questions=? WHERE id=?", (cnt, lid))
    return n


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    n_l = n_q = n_v = 0
    problems = []
    for f in sorted(RAW.glob("*/*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        lid = d["lesson_id"]
        tag = f"{f.parent.name}/{f.name} «{d['lesson_name'][:50]}»"
        con.execute("INSERT OR REPLACE INTO courses VALUES (?,?)", (d["course_id"], d["course_name"]))
        con.execute("INSERT OR REPLACE INTO groups_ VALUES (?,?,?)", (d["group_id"], d["course_id"], d["group_name"]))
        if d.get("panel_id"):
            con.execute("INSERT OR REPLACE INTO panels VALUES (?,?,?)", (d["panel_id"], d["group_id"], d["panel_name"]))
        status = d.get("status", "ok")
        is_vocab = d.get("lesson_view") == "vocabulary"
        n_items = n_key = 0
        fmt = None
        if status == "ok" and is_vocab:
            words = parse_vocab(d)
            n_items, n_key = len(words), d.get("keyCount") or 0
            for w in words:
                con.execute("INSERT INTO vocab (lesson_id,number,word,pos,ipa,meaning_vi,example,word_family,collocations,syn_ant,topic)"
                            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (lid, w["number"], w["word"], w["pos"], w["ipa"], w["meaning"], w["example"],
                             w["family"], w["colloc"], w["synant"], d["group_name"]))
            n_v += len(words)
            if n_key and n_items < n_key:
                problems.append(f"{tag}: {n_items}/{n_key} từ")
        elif status == "ok":
            p = parse_test(d)
            # Pronunciation / stress: underline formatting is lost, recover the underlined part from the
            # explanation ('... có "a" được phát âm là ...') and give a standard instruction as stem.
            lname = d["lesson_name"]
            for q in p["questions"]:
                if q["type"] not in ("mcq", "reading_mcq"):
                    continue
                if (re.search(r"phiên âm|phát âm|pronunciation", lname, re.I)
                        or re.search(r"pronounced differently|phát âm khác", q["stem"] or "", re.I)):
                    q["type"] = "pronunciation"
                    part = underline_hint(q["expl"])
                    key = f'{lid}:{q["number"]}'
                    if key in UNDERLINE_OVERRIDES:  # read visually from screenshots
                        ov = UNDERLINE_OVERRIDES[key]
                        q["options"] = {k: ov.get(k, v) for k, v in q["options"].items()}
                        part = ov.get("_part") or part
                    elif part:
                        marked, ambiguous = mark_underline(q["options"], part)
                        q["options"] = marked
                        if ambiguous:
                            underline_todo.append((key, part, q["options"]))
                    else:
                        underline_todo.append((key, None, q["options"]))
                    hint = f' (phần gạch chân: "{part}")' if part else ""
                    if not q["stem"] or q["stem"].startswith("Mark the letter") or q["stem"].startswith("Chọn từ có phần gạch chân"):
                        q["stem"] = "Chọn từ có phần gạch chân được phát âm khác với các từ còn lại" + hint + "."
                elif (re.search(r"trọng âm|stress", lname, re.I)
                      or re.search(r"(primary|main) stress|trọng âm", q["stem"] or "", re.I)):
                    q["type"] = "stress"
                    if not q["stem"] or q["stem"].startswith("Mark the letter"):
                        q["stem"] = "Chọn từ có trọng âm chính rơi vào vị trí khác với các từ còn lại."
            fmt = p["question_format"]
            pid_map = {}
            for i, ps in enumerate(p["passages"]):
                pid_map[i] = con.execute("INSERT INTO passages (lesson_id,section,text,explanation) VALUES (?,?,?,?)",
                                         (lid, ps["section"], ps["text"], ps["explanation"])).lastrowid
            for seq, q in enumerate(p["questions"], 1):
                tags = [x for x in (d.get("panel_name"), q["section"]) if x]
                con.execute("INSERT INTO questions (lesson_id,seq,number,source_qid,section,passage_id,type,stem,options_json,"
                            "answer,explanation,topic,tags,media) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (lid, seq, q["number"], q["qid"], q["section"], pid_map.get(q["passage_idx"]), q["type"],
                             q["stem"] or None, json.dumps(q["options"], ensure_ascii=False), q["answer"] or None,
                             q["expl"] or None, d["group_name"], json.dumps(tags, ensure_ascii=False),
                             json.dumps(q["media"]) if q["media"] else None))
            for img in p["leftover_images"]:
                con.execute("INSERT INTO lesson_media VALUES (?,?,?)", (lid, img["url"], json.dumps(img.get("visibleQ"))))
            no_stem = [q for q in p["questions"] if not q["stem"] and not q["media"] and q["type"] == "mcq"]
            if no_stem:
                problems.append(f"{tag}: {len(no_stem)} câu trắc nghiệm không có đề chữ lẫn ảnh")
            for q in p["questions"]:
                if q["type"] in ("writing", "open"):
                    continue
                if not q["answer"]:
                    problems.append(f"{tag} câu {q['number']}: thiếu đáp án")
                if not q["expl"]:
                    problems.append(f"{tag} câu {q['number']}: thiếu lời giải")
            n_items, n_key = len(p["questions"]), len(p["key"])
            n_q += n_items
            if d.get("_status_override"):
                status = d["_status_override"]
            elif not n_items and not p["passages"]:
                status = "no_text_content"  # e.g. drag-and-drop exercises: only the instruction is text
            # sidebar key is itself lazily rendered, so it is only a lower bound
            if n_key and n_items < n_key:
                problems.append(f"{tag}: đọc được {n_items} câu, bảng đáp án có ít nhất {n_key}")
            nums = sorted(q["number"] for q in p["questions"])
            if nums and nums[-1] > len(set(nums)):
                missing = sorted(set(range(1, nums[-1] + 1)) - set(nums))
                problems.append(f"{tag}: thiếu câu số {missing[:15]}{'…' if len(missing) > 15 else ''}")
            if not n_items and status == "ok":
                problems.append(f"{tag}: không có câu hỏi nào")
        else:
            problems.append(f"{tag}: trạng thái {status}")
        con.execute("INSERT OR REPLACE INTO lessons VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (lid, d["course_id"], d["group_id"], d.get("panel_id"), d["lesson_name"],
                     "vocab" if is_vocab else "test", fmt, status, d["url"], d["captured_at"], n_items, n_key))
        n_l += 1
    n_sup = load_supplements(con, problems)
    con.commit()
    print(f"Bổ sung (Claude soạn): {n_sup} mục từ {SUPPLEMENT.name}/")
    print(f"{n_l} bài | {n_q} câu hỏi | {n_v} từ vựng -> {DB.name}")
    todo_file = ROOT / "underline_todo.json"
    if underline_todo:
        todo_file.write_text(json.dumps({k: {"part": p, "options": o} for k, p, o in underline_todo},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(underline_todo)} câu phát âm cần xem ảnh để xác định phần gạch chân -> {todo_file.name}")
    elif todo_file.exists():
        todo_file.unlink()
    if problems:
        print(f"{len(problems)} cảnh báo:")
        for p in problems:
            print("  !", p)


if __name__ == "__main__":
    main()
