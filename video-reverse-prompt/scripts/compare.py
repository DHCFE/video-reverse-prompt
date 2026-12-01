#!/usr/bin/env python3
"""验收对比：原片 vs 重建片，同一时间点逐帧对比，不做任何整体变速或平移。
用法:
  python3 compare.py <原片> <重建片> <输出目录> [--orig-tracks 原片测量目录] [--new-tracks 重建片测量目录] [--spec spec.json]
输出: report.md / report.json（逐条验收结论）、sbs_*.jpg（左原片右重建的同帧对照）、side_by_side.mp4。
测量目录是 measure.py 的输出目录（里面有 tracks.csv 和 events.json）。
"""
import argparse, csv, json, os, subprocess, sys
import numpy as np

def probe(video):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", video],
                                  capture_output=True, text=True).stdout or "{}")
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["avg_frame_rate"].split("/")
    return dict(width=int(v["width"]), height=int(v["height"]), fps=float(n) / float(d),
                duration=float(j["format"]["duration"]), audio=any(s["codec_type"] == "audio" for s in j["streams"]))

def read_frames(video, fps, w, h):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale={w}:{h}", "-pix_fmt", "rgb24",
                        "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, h, w, 3)

def load_tracks(d, fps):
    out = {}
    with open(os.path.join(d, "tracks.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.setdefault((r["object"], r["metric"]), {})[int(round(float(r["time_s"]) * fps))] = float(r["value"])
    ev = json.load(open(os.path.join(d, "events.json"), encoding="utf-8"))
    return out, {e["event"]: int(round(e["time_s"] * fps)) for e in ev["events"]}

def smooth(x, k):
    return x if k <= 1 else np.convolve(x, np.ones(k) / k, "same")

def sheets(A, B, picks, out, name, fps):
    from PIL import Image, ImageDraw
    h, w = A.shape[1:3]
    for s in range(0, len(picks), 6):
        chunk = picks[s:s + 6]
        im = Image.new("RGB", (len(chunk) * (2 * w + 12), h + 22), (30, 30, 30)); d = ImageDraw.Draw(im)
        for i, f in enumerate(chunk):
            x = i * (2 * w + 12)
            im.paste(Image.fromarray(A[f]), (x, 22)); im.paste(Image.fromarray(B[f]), (x + w + 2, 22))
            d.text((x + 4, 4), f"#{f} {f / fps:.2f}s  L=orig R=new", fill=(255, 255, 0))
        im.save(os.path.join(out, f"{name}_{s // 6 + 1:02d}.jpg"), quality=88)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orig"); ap.add_argument("new"); ap.add_argument("out")
    ap.add_argument("--orig-tracks"); ap.add_argument("--new-tracks"); ap.add_argument("--spec")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    mo, mn = probe(a.orig), probe(a.new)
    fps = mo["fps"]
    res, md = [], ["# 验收报告", ""]
    def add(cid, cls, what, ok, detail):
        res.append(dict(id=cid, cls=cls, what=what, passed=ok, detail=detail))

    # 1 规格：分辨率、帧率、时长必须一致
    add("META", "exact", "分辨率/帧率/时长一致",
        (mo["width"], mo["height"]) == (mn["width"], mn["height"]) and abs(mo["fps"] - mn["fps"]) < 0.01 and abs(mo["duration"] - mn["duration"]) <= 1.5 / fps,
        f"原片 {mo['width']}x{mo['height']} {mo['fps']:.2f}fps {mo['duration']:.3f}s; 重建 {mn['width']}x{mn['height']} {mn['fps']:.2f}fps {mn['duration']:.3f}s")

    # 2 逐帧像素差（同一帧号对同一帧号）
    w = 240; h = max(2, round(w * mo["height"] / mo["width"] / 2) * 2)
    A, B = read_frames(a.orig, fps, w, h), read_frames(a.new, fps, w, h)
    n = min(len(A), len(B))
    diff = np.array([np.abs(A[i].astype(np.int16) - B[i].astype(np.int16)).mean() for i in range(n)])
    sig = lambda X: X[:n, ::8, ::8].astype(np.float32).reshape(n, -1)
    SA, SB = sig(A), sig(B)
    shifts = {s: float(np.abs(SA[max(0, s):n + min(0, s)] - SB[max(0, -s):n - max(0, s)]).mean()) for s in range(-15, 16)}
    best = min(shifts, key=shifts.get)
    worst = [int(i) for i in np.argsort(-diff)[:200]]
    picks = []
    for i in worst:                                   # 最差的 12 帧，彼此至少隔 0.25 秒
        if all(abs(i - p) >= fps / 4 for p in picks):
            picks.append(i)
        if len(picks) == 12:
            break
    sheets(A, B, sorted(picks), a.out, "sbs_worst", fps)
    sheets(A, B, [int(i) for i in np.linspace(0, n - 1, 18)], a.out, "sbs_even", fps)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.orig, "-i", a.new, "-filter_complex",
                    f"[0:v]scale=-2:720[l];[1:v]fps={fps},scale=-2:720[r];[l][r]hstack", "-an", os.path.join(a.out, "side_by_side.mp4")])
    md += [f"- 逐帧像素差（0-255）：平均 {diff.mean():.2f}，最大 {diff.max():.2f}（#{int(diff.argmax())}）",
           "- 整体错位诊断：" + (f"**重建片整体比原片{'晚' if best < 0 else '早'}了 {abs(best)} 帧**（按这个量对齐后差异从 {shifts[0]:.2f} 降到 {shifts[best]:.2f}）。"
                                 "要回到重建代码里把时间改对，不能在对比时平移。" if best != 0 and shifts[best] < 0.9 * shifts[0] else "没有整体错位。"), ""]

    # 3 轨迹与事件（两边用同一个 measure.py 量出来的）
    spec = json.load(open(a.spec, encoding="utf-8")) if a.spec else {}
    if a.orig_tracks and a.new_tracks:
        TO, EO = load_tracks(a.orig_tracks, fps); TN, EN = load_tracks(a.new_tracks, fps)
        md += ["## 轨迹对比（全部对象与指标）", "", "| 对象 | 指标 | 原片有值帧数 | 重建缺失帧数 | 平均误差 | 最大误差 | 最大误差帧 |", "|---|---|---|---|---|---|---|"]
        for key in sorted(TO):
            o, nw = TO[key], TN.get(key, {})
            common = sorted(set(o) & set(nw))
            if common:
                e = np.array([abs(o[f] - nw[f]) for f in common])
                md.append(f"| {key[0]} | {key[1]} | {len(o)} | {len(set(o) - set(nw))} | {e.mean():.3f} | {e.max():.3f} | #{common[int(e.argmax())]} |")
            else:
                md.append(f"| {key[0]} | {key[1]} | {len(o)} | {len(o)} | 重建片里没有量到 | | |")
        md += ["", "## 事件对比", "", "| 事件 | 原片帧 | 重建帧 | 偏差 |", "|---|---|---|---|"]
        for name in sorted(EO, key=EO.get):
            md.append(f"| {name} | #{EO[name]} | {'#' + str(EN[name]) if name in EN else '缺失'} | {EN[name] - EO[name]:+d} |" if name in EN
                      else f"| {name} | #{EO[name]} | 缺失 | |")
        for name in sorted(set(EN) - set(EO)):
            md.append(f"| {name} | 原片没有 | #{EN[name]} | 多出来的 |")
        md.append("")
        for c in spec.get("acceptance", []):
            cid, cls, what = c["id"], c.get("class", ""), c.get("what", "")
            if c["check"] == "event":
                if c["event"] in EO and c["event"] in EN:
                    off = EN[c["event"]] - EO[c["event"]]
                    add(cid, cls, what, abs(off) <= c["max_frames"], f"偏差 {off:+d} 帧（允许 ±{c['max_frames']}）")
                else:
                    add(cid, cls, what, False, "事件缺失")
            elif c["check"] == "track":
                o, nw = TO.get((c["object"], c["metric"]), {}), TN.get((c["object"], c["metric"]), {})
                lo, hi = c.get("frames", [0, 10 ** 9])
                fr = [f for f in sorted(o) if lo <= f <= hi]
                miss = [f for f in fr if f not in nw]
                if not fr or len(miss) > 0.1 * len(fr):
                    add(cid, cls, what, False, f"重建片在 {len(miss)}/{len(fr)} 帧上没有量到这个对象")
                    continue
                fr = [f for f in fr if f in nw]
                k = c.get("smooth", 1)
                e = np.abs(smooth(np.array([o[f] for f in fr]), k) - smooth(np.array([nw[f] for f in fr]), k))
                v = float(e.max() if c.get("stat") == "max_abs" else e.mean())
                add(cid, cls, what, v <= c["max"], f"{c.get('stat', 'mean_abs')} = {v:.3f}（允许 ≤ {c['max']}）")
            elif c["check"] == "pixel":
                lo, hi = c.get("frames", [0, n - 1]); v = float(diff[lo:hi + 1].mean())
                add(cid, cls, what, v <= c["max"], f"平均像素差 {v:.2f}（允许 ≤ {c['max']}）")
            else:
                add(cid, cls, what, None, "需要对着 sbs_*.jpg 和 side_by_side.mp4 人工或看图判断")
    md[2:2] = ["## 验收条目", "", "| 编号 | 类别 | 内容 | 结论 | 依据 |", "|---|---|---|---|---|"] + \
              [f"| {r['id']} | {r['cls']} | {r['what']} | {'通过' if r['passed'] else '待看图判断' if r['passed'] is None else '**不通过**'} | {r['detail']} |" for r in res] + [""]
    open(os.path.join(a.out, "report.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump(dict(results=res, pixel_diff_mean=float(diff.mean()), best_global_shift_frames=best), open(os.path.join(a.out, "report.json"), "w"), ensure_ascii=False, indent=1)
    bad = [r for r in res if r["passed"] is False]
    print("\n".join(md[:14 + len(res)]))
    print(f"\n不通过 {len(bad)} 条 / 待看图 {sum(r['passed'] is None for r in res)} 条 / 共 {len(res)} 条")

if __name__ == "__main__":
    main()
