"""Capture the lesson currently open in the moon.vn Android app (via adb + uiautomator).

Reads the accessibility text of the screen, scrolls down, repeats until nothing new appears,
and saves the merged text nodes (+ screenshots) to app_capture/<name>.json.
Read-only: it only swipes; it never taps answers or submit buttons.

    python crawler/app_capture.py dump            # print current screen's text nodes
    python crawler/app_capture.py capture <name>  # scroll through the whole lesson and save
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ADB = r"C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
OUT = Path(__file__).resolve().parent.parent / "app_capture"
sys.stdout.reconfigure(encoding="utf-8")


def adb(*args, binary=False):
    r = subprocess.run([ADB, *args], capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def screen_nodes():
    """[(text, (x1,y1,x2,y2))] of the current screen, top to bottom."""
    for _ in range(3):
        adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        x = adb("shell", "cat", "/sdcard/ui.xml")
        if "<hierarchy" in x:
            break
        time.sleep(1)
    nodes = []
    for m in re.finditer(r'<node [^>]*?>', x):
        tag = m[0]
        t = re.search(r' text="([^"]*)"', tag)[1] or re.search(r' content-desc="([^"]*)"', tag)[1]
        if not t:
            continue
        b = tuple(map(int, re.findall(r"\d+", re.search(r'bounds="([^"]+)"', tag)[1])))
        t = (t.replace("&#10;", "\n").replace("&quot;", '"').replace("&apos;", "'")
              .replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
        nodes.append((t, b))
    return nodes


CHROME = {"Quay lại", "Chia sẻ", "Bảng đáp án"}


def merge(acc, new):
    """Append the part of `new` that is not already at the end of `acc` (overlap-based)."""
    best = 0
    for k in range(min(len(acc), len(new)), 0, -1):
        if acc[-k:] == new[:k]:
            best = k
            break
    if best == 0:  # no exact overlap: skip items already seen recently
        recent = set(acc[-40:])
        return acc + [t for t in new if t not in recent]
    return acc + new[best:]


def capture(name, max_steps=60):
    OUT.mkdir(exist_ok=True)
    shots = OUT / name
    shots.mkdir(exist_ok=True)
    size = re.search(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    w, h = int(size[1]), int(size[2])
    acc, same = [], 0
    title = None
    for step in range(max_steps):
        nodes = screen_nodes()
        texts = []
        for t, b in nodes:
            if t in CHROME:
                continue
            if b[1] < 200 and title is None:  # header title
                title = t
                continue
            if b[1] < 200:
                continue
            texts.append(t)
        (shots / f"{step:02d}.png").write_bytes(adb("exec-out", "screencap", "-p", binary=True))
        before = len(acc)
        acc = merge(acc, texts)
        same = same + 1 if len(acc) == before else 0
        if same >= 2:
            break
        adb("shell", "input", "swipe", str(w // 2), str(int(h * 0.78)), str(w // 2), str(int(h * 0.30)), "700")
        time.sleep(1.5)
    data = {"name": name, "title": title, "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "nodes": [{"t": t} for t in acc]}
    (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{name}: {len(acc)} đoạn chữ, {step + 1} màn hình -> app_capture/{name}.json")
    return data


if __name__ == "__main__":
    if sys.argv[1] == "dump":
        for t, b in screen_nodes():
            print(b, t[:150].replace("\n", " | "))
    elif sys.argv[1] == "capture":
        capture(sys.argv[2])
