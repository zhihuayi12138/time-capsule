# -*- coding: utf-8 -*-
"""Record a ~60s demo of the TimeCapsule main flow on the HarmonyOS emulator.

The emulator image ships no screenrecord binary, so frames are captured with
snapshot_display in a device-side loop while this script drives the UI. UI
elements are located with uitest dumpLayout instead of hard-coded coordinates,
because blind taps silently miss and leave the run in a broken state.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

HDC = r"D:\DevEco Studio\sdk\default\openharmony\toolchains\hdc.exe"
FFMPEG = r"C:\Users\13090\.dsh-wallpaper-engine\ffmpeg\ffmpeg.exe"
TMP = r"D:\time-capsule\build_tmp\vid2"
OUT_DIR = r"D:\time-capsule\deliver\04_验证与过程材料"
OUT_MP4 = os.path.join(OUT_DIR, "核心流程演示_备用录屏.mp4")
PKG = "com.timecapsule.app"

CAP_W, CAP_H = 540, 1195
LOG = []


def log(msg):
    LOG.append(msg)
    print(msg, flush=True)


def sh(cmd, timeout=60):
    p = subprocess.run([HDC, "shell", cmd], capture_output=True, timeout=timeout)
    return (p.stdout or b"").decode("utf-8", "replace")


def tap(x, y, ms=100):
    sh("uinput -T -m %d %d %d %d %d" % (x, y, x, y, ms))


def swipe(x1, y1, x2, y2, ms=400):
    sh("uinput -T -m %d %d %d %d %d" % (x1, y1, x2, y2, ms))


def type_text(text, x=640, y=478):
    # No shell quoting: hdc shell runs the string through /bin/sh, and Windows
    # argv quoting mangles embedded double quotes before it ever reaches the
    # device. The payload has no ASCII spaces or shell metacharacters.
    sh("uitest uiInput inputText %d %d %s" % (x, y, text))


def type_and_wait(text, expect, x, y, timeout=25.0):
    """Type at the given point and block until the characters land.

    uitest inputText targets the component under the coordinates it is given,
    not whatever happens to hold focus, so x/y must be the intended widget's
    centre. It also returns as soon as the command is accepted while the
    characters keep arriving afterwards, hence the wait.
    """
    type_text(text, x, y)
    end = time.time() + timeout
    while time.time() < end:
        r = dump()
        if r is not None and find(r, expect, contains=True):
            time.sleep(0.6)
            return True
        time.sleep(0.5)
    return False


def hide_keyboard():
    sh("uitest uiInput keyEvent Back")
    time.sleep(0.6)


def dump():
    """Dump the live view tree, never a cached copy.

    file recv can fail silently, and then we would keep parsing the previous
    dump: a stale tree makes wait_for() report success for text that is not on
    screen yet, and the next input lands in the wrong field.
    """
    local = os.path.join(TMP, "dl.json")
    for _ in range(3):
        if os.path.exists(local):
            os.remove(local)
        sh("uitest dumpLayout -p /data/local/tmp/dl.json")
        p = subprocess.run([HDC, "file", "recv", "/data/local/tmp/dl.json", local],
                           capture_output=True, timeout=60)
        if not os.path.exists(local) or os.path.getsize(local) < 64:
            time.sleep(0.5)
            continue
        try:
            with open(local, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            time.sleep(0.5)
    return None


def walk(node):
    yield node
    for c in node.get("children") or []:
        yield from walk(c)


BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def find(root, text, contains=False, nth=0):
    """Return (cx, cy, bounds) of the nth element whose text matches."""
    hits = []
    for n in walk(root):
        t = (n.get("attributes") or {}).get("text") or ""
        ok = (text in t) if contains else (t.strip() == text.strip())
        if not ok:
            continue
        m = BOUNDS.search((n.get("attributes") or {}).get("bounds") or "")
        if not m:
            continue
        x0, y0, x1, y1 = (int(g) for g in m.groups())
        if x1 <= x0 or y1 <= y0:
            continue
        hits.append(((x0 + x1) // 2, (y0 + y1) // 2, (x0, y0, x1, y1)))
    if nth < len(hits):
        return hits[nth]
    return None


def find_by_type(root, widget_type, nth=0):
    """Locate a widget by its ArkUI type (TextInput/TextArea/Button...).

    Placeholders are unreliable targets: ArkUI exposes an empty input's hint
    through a different node, and a filled one has no hint at all.
    """
    hits = []
    for n in walk(root):
        a = n.get("attributes") or {}
        if (a.get("type") or "") != widget_type:
            continue
        m = BOUNDS.search(a.get("bounds") or "")
        if not m:
            continue
        x0, y0, x1, y1 = (int(g) for g in m.groups())
        if x1 <= x0 or y1 <= y0:
            continue
        hits.append(((x0 + x1) // 2, (y0 + y1) // 2, (x0, y0, x1, y1)))
    if nth < len(hits):
        return hits[nth]
    return None


def wait_for_type(root_fn, widget_type, timeout=8.0, nth=0):
    end = time.time() + timeout
    while time.time() < end:
        r = root_fn()
        if r is not None:
            hit = find_by_type(r, widget_type, nth)
            if hit:
                return hit
        time.sleep(0.4)
    return None


def wait_for(root_fn, text, timeout=8.0, contains=False):
    end = time.time() + timeout
    while time.time() < end:
        r = root_fn()
        if r is not None:
            hit = find(r, text, contains=contains)
            if hit:
                return hit
        time.sleep(0.4)
    return None


# ---------------------------------------------------------------- capture ---
class Capture:
    LOOP = (
        'i=1; while [ -f /data/local/tmp/RUN ]; do '
        'snapshot_display -f /data/local/tmp/v2/$i.jpeg -w %d -h %d >/dev/null 2>&1; '
        'sleep 0.02; i=$((i+1)); done; echo LOOPDONE'
    ) % (CAP_W, CAP_H)

    def __init__(self):
        self.proc = None
        self.t0 = None

    def start(self):
        sh("rm -rf /data/local/tmp/v2; mkdir -p /data/local/tmp/v2; touch /data/local/tmp/RUN")
        self.proc = subprocess.Popen([HDC, "shell", self.LOOP],
                                     stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        self.t0 = time.time()
        time.sleep(0.8)

    def stop(self):
        sh("rm -f /data/local/tmp/RUN")
        try:
            self.proc.wait(timeout=60)
        except Exception:
            self.proc.kill()
        return time.time() - self.t0

    def pull(self):
        sh("cd /data/local/tmp && rm -f v2.tar && tar -cf v2.tar v2")
        local = os.path.join(TMP, "v2.tar")
        subprocess.run([HDC, "file", "recv", "/data/local/tmp/v2.tar", local],
                       capture_output=True, timeout=300)
        dest = os.path.join(TMP, "frames")
        shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(dest, exist_ok=True)
        subprocess.run(["tar", "-xf", local, "-C", dest], capture_output=True, timeout=300)
        return os.path.join(dest, "v2")


def main():
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    # --- reset -------------------------------------------------------------
    sh("bm clean -n %s -d" % PKG)
    sh("aa force-stop %s" % PKG)
    sh('power-shell wakeup')
    swipe(640, 2200, 640, 700, 400)
    time.sleep(1.0)
    sh("aa start -a EntryAbility -b %s" % PKG)
    time.sleep(3.5)

    root = dump()
    if not root or not find(root, "我的胶囊"):
        log("FAIL: home page did not come up")
        return 1
    log("home ok")

    # --- pre-grant microphone so no dialog interrupts recording -------------
    btn = find(root, "与时间的第一个约定", contains=True)
    tap(btn[0], btn[1]); time.sleep(1.6)
    voice = wait_for(dump, "+ 语音", contains=True, timeout=6)
    if not voice:
        log("FAIL: editor did not open")
        return 1
    tap(voice[0], voice[1]); time.sleep(1.8)
    sheet_btn = wait_for(dump, "点下面的按钮开始", contains=True, timeout=6)
    if not sheet_btn:
        log("WARN: record sheet not found for pre-grant")
    else:
        tap(640, 2126); time.sleep(2.5)
        r = dump()
        allow = find(r, "允许") if r else None
        if allow:
            log("granting microphone at %d,%d" % (allow[0], allow[1]))
            tap(allow[0], allow[1]); time.sleep(2.2)
        tap(640, 2126); time.sleep(1.2)          # stop the throwaway clip
        cancel = wait_for(dump, "取消", timeout=6)
        if cancel:
            tap(cancel[0], cancel[1]); time.sleep(1.4)
    back = wait_for(dump, "取消", timeout=5)
    if back:
        tap(back[0], back[1]); time.sleep(1.5)

    # --- capture -----------------------------------------------------------
    cap = Capture()
    cap.start()

    # 1. home, empty state
    time.sleep(2.4)

    # 2. open the editor and name the capsule
    root = dump()
    btn = find(root, "与时间的第一个约定", contains=True)
    tap(btn[0], btn[1]); time.sleep(1.8)
    # ArkUI reports an empty TextInput's hint in a separate attribute, so the
    # placeholder text is not a reliable target: locate the widget by type.
    ti = wait_for_type(dump, "TextInput", timeout=6)
    if ti:
        tap(ti[0], ti[1])
    else:
        log("WARN: title field not found by type")
        tap(640, 448)
    time.sleep(0.9)
    ok = type_and_wait("写给一年后的自己", "写给一年后的自己", ti[0] if ti else 640, ti[1] if ti else 448)
    log("title typed: %s" % ("yes" if ok else "NO"))
    hide_keyboard()
    time.sleep(0.8)

    # 3. text block
    tb = wait_for(dump, "+ 文字", contains=True, timeout=6)
    tap(tb[0], tb[1]); time.sleep(1.5)
    ta = wait_for_type(dump, "TextArea", timeout=6)
    if ta:
        tap(ta[0], ta[1])
    else:
        log("WARN: body field not found by type")
        tap(400, 1160)
    time.sleep(0.9)
    ok = type_and_wait("一年后希望你还记得这个冬天，记得每天练习的那一点点。", "记得每天练习", ta[0] if ta else 400, ta[1] if ta else 1160)
    log("body typed: %s" % ("yes" if ok else "NO"))
    hide_keyboard()
    time.sleep(0.9)

    # 4. voice block: sheet -> record -> stop -> keep
    vb = wait_for(dump, "+ 语音", contains=True, timeout=6)
    tap(vb[0], vb[1]); time.sleep(1.8)
    wait_for(dump, "点下面的按钮开始", contains=True, timeout=6)
    tap(640, 2126); time.sleep(7.0)
    tap(640, 2126); time.sleep(1.8)
    keep = wait_for(dump, "用这一段", contains=True, timeout=6)
    if keep:
        tap(keep[0], keep[1]); time.sleep(2.0)
    else:
        log("WARN: keep button missing")

    # 5. seal
    seal = wait_for(dump, "封存胶囊", contains=True, timeout=8)
    if seal:
        tap(seal[0], seal[1]); time.sleep(2.4)
        confirm = wait_for(dump, "确认封存", contains=True, timeout=8)
        if confirm:
            tap(confirm[0], confirm[1]); time.sleep(3.4)
        else:
            log("WARN: confirm sheet missing")
    else:
        log("WARN: seal button missing")

    # 6. detail of the sealed capsule
    card = wait_for(dump, "写给一年后的自己", contains=True, timeout=8)
    if card:
        tap(card[0], card[1]); time.sleep(3.0)
        back_hit = wait_for(dump, "返回", contains=True, timeout=8)
        if back_hit:
            tap(back_hit[0], back_hit[1]); time.sleep(1.6)
    else:
        log("WARN: capsule card missing")

    # 7. mine -> backup page
    mine = wait_for(dump, "我的", timeout=6)
    if mine:
        tap(mine[0], mine[1]); time.sleep(2.2)
        row = wait_for(dump, "备份与导出", contains=True, timeout=6)
        if row:
            tap(row[0], row[1]); time.sleep(2.8)
            back2 = wait_for(dump, "返回", contains=True, timeout=6)
            if back2:
                tap(back2[0], back2[1]); time.sleep(1.4)

    secs = cap.stop()
    log("captured %.1fs" % secs)

    frames = cap.pull()
    files = sorted(f for f in os.listdir(frames) if f.endswith(".jpeg"))
    n = len(files)
    log("frames: %d  (%.2f fps)" % (n, n / secs if secs else 0))
    if n < 50:
        log("FAIL: too few frames")
        return 1

    fps = round(n / secs, 3)
    cmd = [
        FFMPEG, "-y", "-framerate", str(fps), "-start_number", "1",
        "-i", os.path.join(frames, "%d.jpeg"),
        "-vf", "scale=%d:%d:flags=lanczos,format=yuv420p" % (CAP_W, CAP_H + 1),
        "-c:v", "libx264", "-preset", "medium", "-crf", "24",
        "-movflags", "+faststart", OUT_MP4,
    ]
    p = subprocess.run(cmd, capture_output=True, timeout=900)
    if p.returncode != 0:
        log("FAIL ffmpeg: " + p.stderr.decode("utf-8", "replace")[-500:])
        return 1
    log("mp4: %d bytes" % os.path.getsize(OUT_MP4))
    return 0


if __name__ == "__main__":
    sys.exit(main())
