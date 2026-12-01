#!/usr/bin/env python3
"""视频取证：元数据 / 切镜 / 黑场 / 带时间码与帧号的抽帧拼图 / 逐帧画面变化曲线 / 音频响度、音头与频谱图。
全片:     python3 probe_video.py <视频> <输出目录> [--fps N]
局部逐帧: python3 probe_video.py <视频> <输出目录> --start 3.4 --end 4.8 [--fps 30]
局部频谱: python3 probe_video.py <视频> <输出目录> --spec 6.8 10.4
帧号默认按原片帧率计 (帧号 = 秒 × 原片帧率); 需要换算到别的帧率时加 --base-fps N
"""
import argparse, array, glob, json, math, os, re, subprocess, sys, wave

CELLS = ["左上", "上中", "右上", "左中", "中央", "右中", "左下", "下中", "右下"]

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace")

def spans(idx, step, min_len=1):
    out, i = [], 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        if j - i + 1 >= min_len:
            out.append(f"{idx[i] * step:.2f}-{(idx[j] + 1) * step:.2f}s")
        i = j + 1
    return ", ".join(out) or "无"

def sheets(video, out, start, end, fps, w, h, prefix, base):
    from PIL import Image, ImageDraw, ImageFont
    fdir = os.path.join(out, prefix + "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.jpg")):
        os.remove(f)
    landscape = w >= h
    tw = 512 if landscape else max(2, round(512 * w / h / 2) * 2)
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end), "-i", video,
         "-vf", f"fps={fps},scale={tw}:-2", "-q:v", "3", os.path.join(fdir, "f_%05d.jpg")])
    files = sorted(glob.glob(os.path.join(fdir, "*.jpg")))
    if not files:
        return []
    th = Image.open(files[0]).size[1]
    cols = 3 if landscape else 5
    rows = max(1, 1536 // th)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
    made, per = [], cols * rows
    for s in range(0, len(files), per):
        chunk = files[s:s + per]
        r = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tw, r * th), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(chunk):
            x, y = (i % cols) * tw, (i // cols) * th
            sheet.paste(Image.open(f), (x, y))
            for k in range(1, 10):  # 每 10% 一个刻度，50% 处加长，用来读位置
                n = 14 if k == 5 else 7
                d.line([x + tw * k // 10, y, x + tw * k // 10, y + n], fill=(255, 255, 0), width=2)
                d.line([x, y + th * k // 10, x + n, y + th * k // 10], fill=(255, 255, 0), width=2)
            t = start + (s + i) / fps
            d.rectangle([x, y, x + 150, y + 26], fill=(0, 0, 0))
            d.text((x + 4, y + 2), f"{t:.2f}s #{round(t * base)}", fill=(255, 255, 0), font=font)
        t0, t1 = start + s / fps, start + (s + len(chunk) - 1) / fps
        name = os.path.join(out, f"{prefix}sheet_{s // per + 1:02d}_{t0:.2f}-{t1:.2f}s.jpg")
        sheet.save(name, quality=88)
        made.append(name)
    return made

def motion(video, lines, base, src_fps):
    n, fs = 48, 48 * 48
    step = max(1, math.ceil(base / 30))  # 高帧率原片每 step 帧取一帧来算, 帧号仍按原片帧号标
    rate = base / step
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-an", "-vf",
                          f"fps={rate},scale={n}:{n},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    frames = [raw[i:i + fs] for i in range(0, len(raw) - fs + 1, fs)]
    if len(frames) < 3:
        return
    cell_idx = [[y * n + x for y in range(cy * 16, cy * 16 + 16) for x in range(cx * 16, cx * 16 + 16)]
                for cy in range(3) for cx in range(3)]
    diffs, cells = [0.0], [[0] * 9]
    for a, b in zip(frames, frames[1:]):
        dd = [abs(p - q) for p, q in zip(a, b)]
        diffs.append(sum(dd) / fs)
        cells.append([sum(dd[i] for i in idx) for idx in cell_idx])
    ratio = src_fps / rate if rate else 1
    if ratio > 1 and abs(ratio - round(ratio)) > 0.01:  # 帧率不成整数倍时相邻帧步长不均, 两两平均去掉锯齿
        diffs = [diffs[0]] + [(diffs[i] + diffs[i - 1]) / 2 for i in range(1, len(diffs))]
    mx = max(diffs) or 1.0
    med = sorted(diffs)[len(diffs) // 2]
    per = max(1, round(rate))
    lines.append(f"画面变化强度(每行一秒, 每个数对应相邻的 {step} 帧, 行首 # 为该行第一格的帧号, 0-99 归一化; "
                 f"数值骤升=动作/事件开始, 骤降=停住):")
    for s in range(0, len(diffs), per):
        row = diffs[s:s + per]
        lines.append(f"  {s // per:3d}s #{s * step:<5d}| " + " ".join(f"{round(99 * v / mx):02d}" for v in row))
    peaks = [i for i in range(1, len(diffs) - 1)
             if diffs[i] > max(2.5 * med, 0.12 * mx) and diffs[i] == max(diffs[max(0, i - 4):i + 5])]
    lines.append("变化峰值帧(候选的动作/事件时刻): " +
                 (", ".join(f"#{i * step}({i / rate:.2f}s)" for i in peaks[:60]) or "无明显峰值"))
    still = [i for i, v in enumerate(diffs) if i and v < max(0.02 * mx, 0.05)]
    lines.append("画面近乎静止的区间(不短于 0.25s): " + spans(still, 1 / rate, max(1, per // 4)))
    lines.append("每秒变化最集中的画面区域(九宫格):")
    for s in range(0, len(cells), per):
        tot = [sum(c[k] for c in cells[s:s + per]) for k in range(9)]
        allsum = sum(tot) or 1
        top = sorted(range(9), key=lambda k: -tot[k])[:3]
        lines.append(f"  {s // per:3d}s | " + ", ".join(f"{CELLS[k]} {100 * tot[k] // allsum}%" for k in top))

def audio(video, out, lines):
    wav = os.path.join(out, "audio.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000",
         "-c:a", "pcm_s16le", wav])
    if not os.path.exists(wav):
        lines.append("音频: 解码失败")
        return
    with wave.open(wav) as wf:
        sr, data = wf.getframerate(), array.array("h", wf.readframes(wf.getnframes()))
    if not data:
        lines.append("音频: 音轨为空")
        return
    win = sr // 10
    db = []
    for i in range(0, len(data), win):
        seg = data[i:i + win]
        rms = math.sqrt(sum(v * v for v in seg) / len(seg)) / 32768
        db.append(20 * math.log10(rms) if rms > 0 else -120.0)
    mean = sum(db) / len(db)
    peak = 20 * math.log10(max(1, max(abs(v) for v in data)) / 32768)
    lines.append(f"音频: 平均响度 {mean:.1f} dBFS, 峰值 {peak:.1f} dBFS (参考: 低于 -60 近似静音, "
                 f"-60~-40 很轻的环境底噪, -40~-20 清晰可闻, 高于 -20 响亮)")
    lines.append("近似静音的区间: " + spans([i for i, v in enumerate(db) if v < -60], 0.1, 2))
    lines.append("响度曲线(每 0.1s 一个值, 每行一秒, dBFS):")
    for i in range(0, len(db), 10):
        lines.append(f"  {i // 10:3d}s | " + " ".join(f"{v:5.0f}" for v in db[i:i + 10]))
    try:
        import numpy as np
        x = np.array(data, dtype=float) / 32768
        nf, hop = 1024, 160
        fr = np.array([x[i:i + nf] * np.hanning(nf) for i in range(0, len(x) - nf, hop)])
        S = np.abs(np.fft.rfft(fr, axis=1))
        freq = np.fft.rfftfreq(nf, 1 / sr)
        flux = np.maximum(S[1:] - S[:-1], 0).sum(axis=1)
        flux = np.convolve(flux, np.ones(3) / 3, "same")
        thr = np.median(flux) + 1.5 * flux.std()
        on = [round((i + 1) * hop / sr, 2) for i in range(5, len(flux) - 5)
              if flux[i] > thr and flux[i] == flux[i - 5:i + 6].max()]
        lines.append("音头时刻(新的音/声响出现, 秒): " + (", ".join(f"{t:.2f}" for t in on[:120]) or "未检出"))
        gaps = sorted(round(b - a, 2) for a, b in zip(on, on[1:]) if b - a < 2)
        if len(gaps) >= 4:
            lines.append(f"音头间隔中位数: {gaps[len(gaps) // 2]:.2f}s (只说明节拍密度, 不代表乐曲速度一定如此)")
        hi = 20 * np.log10(S[:, (freq > 3000) & (freq < 7500)].mean(axis=1) + 1e-9)
        lines.append("3-7.5kHz 高频层电平(每 0.5s, 相对值; 整段抬高=持续的噪声型声层, 骤降=该声层消失): " +
                     " ".join(f"{hi[i:i + 50].mean():.0f}" for i in range(0, len(hi), 50)))
    except ImportError:
        lines.append("音头分析: 需要 numpy (pip install numpy --break-system-packages), 已跳过")
    spec = os.path.join(out, "spectrogram.png")
    run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-lavfi",
         "showspectrumpic=s=1536x512:legend=1", spec])
    lines.append(f"频谱图: {spec} (横轴时间, 纵轴频率)")
    lines.append(f"音频文件: {wav} (16k 单声道, 可交给转写工具)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--fps", type=float); ap.add_argument("--base-fps", type=float)
    ap.add_argument("--start", type=float); ap.add_argument("--end", type=float)
    ap.add_argument("--spec", type=float, nargs=2, metavar=("START", "END"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.spec:
        png = os.path.join(a.out, f"spec_{a.spec[0]:.1f}-{a.spec[1]:.1f}.png")
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(a.spec[0]), "-to", str(a.spec[1]), "-i", a.video,
             "-vn", "-ac", "1", "-ar", "16000", "-lavfi", "showspectrumpic=s=1536x512:legend=1", png])
        print(f"局部频谱图: {png} (横轴从 0 起算, 实际时间 = 读数 + {a.spec[0]:g}s)")
        return
    info = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                           "-show_streams", a.video]).stdout or "{}")
    vs = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vs:
        sys.exit("没有找到视频流，请确认文件是可解码的视频")
    aud = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    w, h = int(vs["width"]), int(vs["height"])
    rot = 0
    for sd in vs.get("side_data_list", []):
        rot = int(sd.get("rotation", rot))
    rot = int(vs.get("tags", {}).get("rotate", rot))
    if abs(rot) % 180 == 90:
        w, h = h, w
    dur = float(info["format"].get("duration") or vs.get("duration") or 0)
    n, d = (vs.get("avg_frame_rate") or "0/1").split("/")
    src_fps = float(n) / float(d) if float(d) else 0
    base = a.base_fps or round(src_fps, 3) or 24

    if a.start is not None or a.end is not None:
        s, e = a.start or 0.0, a.end if a.end is not None else dur
        made = sheets(a.video, a.out, s, e, a.fps or min(base, 30), w, h, f"zoom_{s:.2f}-{e:.2f}_", base)
        print("局部逐帧拼图:\n" + "\n".join("  " + m for m in made))
        return

    g = math.gcd(w, h)
    lines = [f"文件: {a.video}",
             f"画面: {w}x{h} (比例 {w // g}:{h // g}, {'横' if w > h else '竖' if h > w else '方'}画幅), "
             f"原片帧率 {src_fps:.2f} fps, 时长 {dur:.2f} 秒",
             f"帧号基准: {base:g} 帧/秒 (帧号 = 秒 × {base:g}, 四舍五入), 全片约 {round(dur * base)} 帧",
             f"音轨: {'有' if aud else '无'}"]
    r = run(["ffmpeg", "-v", "info", "-i", a.video, "-an", "-vf",
             "blackdetect=d=0.03:pix_th=0.10,select='gt(scene,0.30)',metadata=print:file=-",
             "-f", "null", "-"])
    cuts = [(float(t), float(sc)) for t, sc in
            re.findall(r"pts_time:([\d.]+)\s*\n\s*lavfi\.scene_score=([\d.]+)", r.stdout)]
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    lines.append("疑似切镜点(画面突变, 需对照拼图确认; 快速运动会误报, 叠化/淡入淡出会漏报): " +
                 (", ".join(f"{t:.2f}s(#{round(t * base)}, 强度{sc:.2f})" for t, sc in cuts) or "未检出"))
    lines.append("黑场区间: " + (", ".join(f"{float(s):.2f}-{float(e):.2f}s" for s, e in blacks) or "未检出"))
    fps = a.fps or (12 if dur <= 20 else 8 if dur <= 30 else 6 if dur <= 60 else 3)
    made = sheets(a.video, a.out, 0, dur, fps, w, h, "", base)
    lines.append(f"抽帧拼图(每秒 {fps:g} 帧; 左上角黄字 = 原片时间 + #帧号; 每格上边和左边的黄色刻度每格 10%, "
                 f"长刻度为 50%, 用来读位置):")
    lines += ["  " + m for m in made]
    first, last = os.path.join(a.out, "first_frame.jpg"), os.path.join(a.out, "last_frame.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-frames:v", "1", "-q:v", "2", first])
    run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.2", "-i", a.video, "-update", "1", "-q:v", "2", last])
    lines.append(f"原尺寸首帧/末帧: {first} / {last}")
    motion(a.video, lines, base, src_fps)
    if aud:
        audio(a.video, a.out, lines)
    text = "\n".join(lines)
    with open(os.path.join(a.out, "report.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)

if __name__ == "__main__":
    main()
