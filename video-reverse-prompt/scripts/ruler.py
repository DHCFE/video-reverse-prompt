#!/usr/bin/env python3
"""尺子工具箱。每条片子的 measure.py 从这里取零件，自己只写“这条片子量什么”。
约定：帧号从 0 起，按视频自身帧率计；位置一律换算成画面百分比（x 占宽、y 占高，原点左上）再写出。
"""
import csv, json, os, subprocess
import numpy as np

def info(video):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", video],
                                  capture_output=True, text=True).stdout or "{}")
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["avg_frame_rate"].split("/")
    return dict(width=int(v["width"]), height=int(v["height"]), fps=float(n) / float(d),
                duration=float(j["format"]["duration"]), audio=any(s["codec_type"] == "audio" for s in j["streams"]))

def frames(video, w, h, pix="rgb24", first=0, last=None):
    """逐帧解码成 numpy 数组，产出 (帧号, 数组)。pix 用 "rgb24" 或 "gray"。细线、小字、小物体要用原分辨率量。"""
    c = 1 if pix == "gray" else 3
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-vf", f"scale={w}:{h}", "-pix_fmt", pix, "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    f = 0
    while True:
        buf = p.stdout.read(w * h * c)
        if len(buf) < w * h * c or (last is not None and f > last):
            break
        if f >= first:
            yield f, np.frombuffer(buf, np.uint8).reshape((h, w) if c == 1 else (h, w, c))
        f += 1
    p.kill()

class Tracks:
    """收集测量结果，写出 tracks.csv（长表：一行一个数）和 events.json。"""
    def __init__(self, fps):
        self.fps, self.rows, self.events = fps, [], []
    def put(self, frame, obj, metric, value, unit="pct"):
        self.rows.append((int(frame), f"{frame / self.fps:.4f}", obj, metric, f"{float(value):.3f}", unit))
    def event(self, name, frame):
        self.events.append(dict(event=name, frame=int(frame), time_s=round(frame / self.fps, 4)))
    def save(self, out, summary=None):
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "tracks.csv"), "w", newline="", encoding="utf-8") as fh:
            wr = csv.writer(fh); wr.writerow(["frame", "time_s", "object", "metric", "value", "unit"]); wr.writerows(self.rows)
        self.events.sort(key=lambda e: e["frame"])
        json.dump(dict(fps=self.fps, events=self.events, summary=summary or {}),
                  open(os.path.join(out, "events.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{len(self.rows)} 行测量, {len(self.events)} 个事件")
        for e in self.events:
            print(f"  #{e['frame']:<5d} {e['time_s']:7.3f}s  {e['event']}")

def blobs(mask, min_area):
    """布尔遮罩里的连通块：[{x, y, area, w, h}]，单位像素。用颜色、亮度或帧差先把对象分离成遮罩再调用。"""
    from scipy import ndimage as ndi
    lab, n = ndi.label(mask)
    if not n:
        return []
    idx = np.arange(1, n + 1); area = ndi.sum(mask, lab, idx); big = idx[area >= min_area]
    if not len(big):
        return []
    com, sl = ndi.center_of_mass(mask, lab, big), ndi.find_objects(lab)
    return [dict(x=c[1], y=c[0], area=float(area[b - 1]), w=sl[b - 1][1].stop - sl[b - 1][1].start, h=sl[b - 1][0].stop - sl[b - 1][0].start)
            for c, b in zip(com, big)]

def link(blobs_by_frame, max_dist, max_gap=3):
    """把逐帧的连通块按最近距离连成轨迹：[[(帧号, 块), ...], ...]。max_dist 取“对象一帧最多走多远”的两三倍。"""
    tracks, live = [], []
    for f, cur in enumerate(blobs_by_frame):
        used = set()
        for tr in live:
            last = tr[-1]
            cand = [(np.hypot(b["x"] - last[1]["x"], b["y"] - last[1]["y"]), i) for i, b in enumerate(cur) if i not in used]
            if cand and min(cand)[0] < max_dist and f - last[0] <= max_gap:
                i = min(cand)[1]; used.add(i); tr.append((f, cur[i]))
        live = [tr for tr in live if f - tr[-1][0] <= max_gap]
        for i, b in enumerate(cur):
            if i not in used:
                tr = [(f, b)]; tracks.append(tr); live.append(tr)
    return tracks

def camera_motion(prev_gray, gray, mask=None):
    """相邻两帧之间画面的整体运动（镜头运动）：返回 (画面中心的 dx 像素, dy 像素, 缩放倍数, 旋转度, 内点比例)。
    mask 是 uint8 图，主体所在处填 0，免得把主体的运动算成镜头的。内点比例低于 0.5 说明没有统一的整体运动，这一帧不可信。"""
    import cv2
    h, w = gray.shape
    p0 = cv2.goodFeaturesToTrack(prev_gray, 400, 0.01, 8, mask=mask)
    if p0 is None or len(p0) < 12:
        return 0.0, 0.0, 1.0, 0.0, 0.0
    p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None, winSize=(21, 21), maxLevel=3)
    a, b = p0[st[:, 0] == 1], p1[st[:, 0] == 1]
    if len(a) < 12:
        return 0.0, 0.0, 1.0, 0.0, 0.0
    M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if M is None:
        return 0.0, 0.0, 1.0, 0.0, 0.0
    c = M @ np.array([w / 2, h / 2, 1.0])
    return (float(c[0] - w / 2), float(c[1] - h / 2), float(np.hypot(M[0, 0], M[1, 0])),
            float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), float(inl.mean()))

def flow_median(prev_gray, gray, mask):
    """遮罩内像素的光流中位数 (dx, dy)，单位像素。用于量一群随机小东西（粒子、雨雪、人群、烟）的整体流向和速度。
    传整幅画面进来、用 mask 圈出要看的区域；不要先把画面裁成窄条再算，窄条里光流算不准。"""
    import cv2
    if not mask.any():
        return None
    fl = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 21, 3, 5, 1.1, 0)[mask]
    return float(np.median(fl[:, 0])), float(np.median(fl[:, 1]))

def radial_peaks(gray, cx, cy, r_min, r_max, line_px=7):
    """以 (cx, cy) 为圆心的细圆环的半径（像素）。先用顶帽滤波只留细线，再做径向平均找尖峰。要在原分辨率上用。"""
    from scipy import ndimage as ndi
    h, w = gray.shape
    g = gray.astype(np.float32)
    th = g - ndi.grey_opening(g, size=(line_px, line_px))
    ang = np.linspace(0, 2 * np.pi, 720, endpoint=False); rr = np.arange(int(r_min), int(r_max))
    xs = (cx + rr[:, None] * np.cos(ang)).round().astype(int); ys = (cy + rr[:, None] * np.sin(ang)).round().astype(int)
    ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    v = np.where(ok, th[ys.clip(0, h - 1), xs.clip(0, w - 1)], np.nan)
    with np.errstate(all="ignore"):
        prof = np.where(ok.mean(1) > 0.35, np.nanmean(v, axis=1), 0)
    hp = prof - ndi.median_filter(prof, size=41, mode="nearest")
    thr = max(3.0, 4.5 * float(np.std(hp)))
    return [float(rr[i]) for i in range(3, len(hp) - 3) if hp[i] >= thr and hp[i] == hp[i - 3:i + 4].max()]

def loudness(video, win=0.1):
    """每 win 秒一个响度值（dBFS）。没有音轨时返回空表。"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16).astype(float) / 32768
    n = int(16000 * win)
    out = []
    for i in range(0, len(x) - n + 1, n):
        rms = float(np.sqrt((x[i:i + n] ** 2).mean()))
        out.append(20 * np.log10(rms) if rms > 0 else -120.0)
    return out

def baseline(video, T, camera=True, w=320):
    """任何片子都能直接用的底座测量：整体与九宫格的亮度、颜色、变化量、细节强度，镜头运动，切镜，响度。
    对象级的测量（谁在哪、多大、何时碰到谁）由各片的 measure.py 另写。画面里没有镜头（平面图形动画、录屏）时传 camera=False。"""
    m = info(video)
    h = max(2, round(w * m["height"] / m["width"] / 2) * 2)
    prev, diffs, steps = None, [], []
    for f, a in frames(video, w, h):
        g = (a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32))
        T.put(f, "frame", "luma", g.mean(), "level")
        for k, ch in enumerate("rgb"):
            T.put(f, "frame", f"mean_{ch}", a[..., k].mean(), "level")
        d = np.abs(g - prev) if prev is not None else np.zeros_like(g)
        diffs.append(float(d.mean()))
        T.put(f, "frame", "change", d.mean(), "level")
        det = np.zeros_like(g)                               # 细节强度：相邻像素的亮度差，越大说明纹理越多、越锐
        det[:-1, :-1] = np.abs(g[1:, :-1] - g[:-1, :-1]) + np.abs(g[:-1, 1:] - g[:-1, :-1])
        T.put(f, "frame", "detail", det.mean(), "level")
        for r in range(3):
            for c in range(3):
                cell = (slice(r * h // 3, (r + 1) * h // 3), slice(c * w // 3, (c + 1) * w // 3))
                T.put(f, f"grid_{r}{c}", "luma", g[cell].mean(), "level")
                T.put(f, f"grid_{r}{c}", "change", d[cell].mean(), "level")
                T.put(f, f"grid_{r}{c}", "detail", det[cell].mean(), "level")
                for k, ch in enumerate("rgb"):
                    T.put(f, f"grid_{r}{c}", f"mean_{ch}", a[cell][..., k].mean(), "level")
        if camera:
            steps.append(camera_motion(prev.astype(np.uint8), g.astype(np.uint8)) if prev is not None else (0.0, 0.0, 1.0, 0.0, 1.0))
        prev = g
    cuts = set()
    for f in range(1, len(diffs)):                           # 切镜：这一帧的变化量远高于前后
        near = diffs[max(1, f - 6):f] + diffs[f + 1:f + 7]
        if diffs[f] > 18 and near and diffs[f] > 4 * (np.median(near) + 0.5):
            cuts.add(f); T.event(f"cut_{len(cuts)}", f)
    cum = [0.0, 0.0, 1.0, 0.0]
    for f, (dx, dy, sc, rot, inl) in enumerate(steps):       # 镜头运动逐帧累加，每个镜头从零重新起算；不可信的帧不累加
        if f in cuts:
            cum = [0.0, 0.0, 1.0, 0.0]
        elif inl >= 0.5:
            cum = [cum[0] + dx / w * 100, cum[1] + dy / h * 100, cum[2] * sc, cum[3] + rot]
        for name, val, unit in (("pan_x", cum[0], "pct"), ("pan_y", cum[1], "pct"), ("zoom", cum[2], "x"), ("roll", cum[3], "deg"), ("inlier", inl, "ratio")):
            T.put(f, "camera", name, val, unit)
    for i, v in enumerate(loudness(video)):
        T.put(round(i * 0.1 * m["fps"]), "audio", "loudness_db", v, "dBFS")
    return m

def edge_profile(mask, step=8):
    """遮罩的上下边界线：每隔 step 像素取一列，返回 [(x, 顶边 y, 底边 y), ...]，单位像素；这一列没有遮罩像素就跳过。
    把遮罩转置（mask.T）再调就是左右边界。水线、浪峰、地平线、烟的边缘都这样量，逐帧写出就是一条逐帧的轮廓线。"""
    out = []
    for x in range(0, mask.shape[1], step):
        ys = np.flatnonzero(mask[:, x])
        if len(ys):
            out.append((x, int(ys[0]), int(ys[-1])))
    return out

def flow_grid(prev_gray, gray, rows=6, cols=6):
    """把画面分成 rows×cols 格，返回每格的光流中位数 [[(dx, dy), ...], ...]，单位像素。
    用来量一片流体或一群东西在各处往哪流、流多快；重建时可以用这张流场带着纹理和粒子走。"""
    import cv2
    fl = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 21, 3, 5, 1.1, 0)
    h, w = gray.shape
    cell = lambda r, c, k: fl[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols, k]
    return [[(float(np.median(cell(r, c, 0))), float(np.median(cell(r, c, 1)))) for c in range(cols)] for r in range(rows)]
