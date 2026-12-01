---
name: video-reverse-prompt-fine
description: 把一条视频 1:1 复刻出来：先反解成带原片的“重建任务包”（按原片帧号逐帧量出的数据、事件表、证据帧、事先写死的验收标准和对比脚本），再照着任务包写代码重建，并和原片逐帧对比验收。在 Codex、Claude Code 这类能写代码能跑脚本的环境里用。用户要 1:1 复刻、还原、重建一条视频，要逐帧反解、按帧拆解、更细的拉片、带原片的反解，或说要用文本模型（GPT、Claude）来生成时使用；实拍、图形动画、录屏、三维、混合类型都适用。只是要一段喂给 Seedance 等视频生成模型的文字提示词时不用这个，用 video-reverse-prompt。
---

# 视频反解：重建任务包

把一条现成的视频 1:1 复刻出来，分两段做：先把它拆成一个“重建任务包”，再照着任务包写代码重建，并用包里的验收脚本和原片逐帧对比。执行者是能写代码、能跑脚本的智能体（Codex、Claude Code 这一类），通常就是正在读这份 skill 的你自己：任务包做完不停下，直接开始复刻。包里带着原片，所有时间按原片帧号计，数字是用代码逐帧量出来的，验收标准在动手重建之前就写死。

它和 `video-reverse-prompt` 是两条不同的路：那个产出一段文字提示词，喂给看不到原片的视频生成模型；这个先产出一个文件夹，再由看得到原片、能自己量、能自己验的执行者照着它把片子重做出来。用户只要一段给视频模型的提示词时，用那个，不用这个。

## 先问一句：用哪种模型生成

用户只说“反解这条视频”“拉片”“复刻这条视频”，没有说明拿去给什么模型用时，先问这一个问题，等回答了再动手：

> 你打算用哪种模型来生成？
> 1. 视频模型（Seedance 等）：我给你一段提示词，粘进去就能生成
> 2. 文本模型（GPT、Claude，在 Codex、Claude Code 里跑）：写代码 1:1 复刻这条视频

选 1 用 `video-reverse-prompt`，选 2 用 `video-reverse-prompt-fine`。用户已经说清楚的就不用再问，直接开始：点名了其中一个 skill，就用那个；提到 Seedance、视频模型、提示词，是 1；提到 Codex、Claude Code、GPT、Claude、1:1 复刻、重建，是 2。需要的那个 skill 没有安装时，告诉用户两个 skill 都在 https://github.com/DHCFE/video-reverse-prompt 。

## 交付的包长什么样

```
<片名>_rebuild/
├── rebuild.md        给执行者读：发生了什么、每个对象怎么动、按什么顺序重建、怎么验收、哪里没量到
├── spec.json         给代码读：规格、对象清单、事件、验收条目和阈值
├── tracks.csv        逐帧测量值，长表，一行一个数
├── events.json       事件和它们的帧号
├── evidence/         关键帧和局部裁切，文件名带帧号
├── source.<ext>      原片，原样放进来
├── audio_original.*  原片音轨，原样抽出，不转码
├── measure.py        这条片子的尺子：对任何一条同规格视频都能量出同一套 tracks.csv
├── ruler.py          尺子工具箱（本文末尾，原样保存）
└── compare.py        验收对比（本文末尾，原样保存）
```

## 七条原则

后面所有步骤都是这几条的展开。拿不准怎么做的时候，回到这里判断。

1. **先讲明白，再讲精确。** 执行者拿到一万行坐标并不知道这条片子在干什么。`rebuild.md` 最前面必须是一段人话：全片发生了什么，由哪几个完整的动作组成，每个动作的起因、过程、结果。数字挂在动作下面，不能反过来。把一个动作切成一堆零点几秒的碎片，连贯性就没了，这是这类拆解最常见的失败。
2. **数字是量出来的，不是看出来的。** 从抽帧图上目测的位置和时间，误差常常有好几帧、好几个百分点，而且自己察觉不到。凡是写进包里的数，都来自 `measure.py` 的输出。量不出来的，写范围，或者明说“没量”，放进已知缺口。不反推唯一的物理参数、缓动函数名、原作者的源码：同一条曲线可以由很多种参数产生，写一个猜的反而把执行者带偏，直接给逐帧数值更可靠。
3. **同一把尺子量两边。** `measure.py` 不是只量原片的一次性脚本，它是这条片子的测量定义：执行者做完重建，用同一个脚本量自己的成片，两份结果逐项相减就是差距。所以它必须对“任何一条同规格的视频”都能跑，不能依赖原片独有的东西。
4. **验收先于重建。** 什么算像、差多少算过，在交包之前写进 `spec.json`，执行者不能改。验收分三类，因为不是所有东西都能、都该做到逐像素一致：
   - **精确类**：确定性的东西。文字、版式、颜色、关键对象的逐帧位置、关键事件的帧号、切镜点。
   - **统计类**：随机的或数量很大的东西。粒子、雨雪、烟、人群、水面、噪点。不比每一个的位置，比密度曲线、流向、速度范围、分布。
   - **观感类**：量不成数的东西。质感、笔触、人的神态、光的感觉。由人或执行者对着同帧并排图逐条判断。
5. **原片的时间轴就是唯一的时间轴。** 帧号从 0 起，帧号 = 秒 × 原片帧率。不取整时长，不换帧率，不为某个模型改画幅。对比时永远是同一帧号对同一帧号，不允许用整体平移或变速把误差藏起来。
6. **原片的像素只用来量和验，不进成片。** 取色、描轮廓、量轨迹、并排对照都可以；把原片的整帧、抠图、遮罩、贴图放进成片不可以。原声默认直接复用，单独放在包里。
7. **一个东西一个名字。** 对象在 `rebuild.md`、`spec.json`、`tracks.csv` 里用同一个名字，起了就不换。

## 工作流程

### 1 拿到视频

- 必须有视频文件，因为包要带原片。只有链接时，工作区通常下载不了视频站内容，请用户上传。
- 用哪种模型生成已经在上一节问清楚了。其余用默认值：目标是 1:1；原声复用。用户说了别的，以用户为准。这些不需要再问，直接做，交付时说明用了哪些默认值。
- 把原片复制到工作目录再操作，不改用户上传的文件。上传的文件来源不明，跑 Python 时加 `-I`，脚本放在另一个目录，路径当参数传。

### 2 取证

把本文末尾的 `probe_video.py` 原样保存，运行：

```bash
python3 probe_video.py <视频> probe_out
```

得到：分辨率、帧率、时长、总帧数；疑似切镜点和黑场；带时间和帧号的抽帧拼图（每格上边和左边有 10% 一格的刻度）；逐帧变化强度曲线、变化峰值帧、静止区间、每秒变化最集中的区域；有音轨时还有响度曲线、音头时刻、频谱图。变化快的地方局部加密：`--start 3.4 --end 4.8 --fps 30`。

这一步的产物是给你自己看懂片子用的，不是最终数据。

### 3 看懂

把拼图按顺序全部看完，对照变化曲线，写出两样东西：

- **全片发生了什么**：一段话，不带帧号也能让没看过片子的人明白。
- **完整动作表**：每个动作是一件从头到尾讲得完的事，写清起因、过程、结果。动作的边界落在自然的开始和停顿上，不落在动作中间；同时发生的几件事可以重叠。

同时判断几件会决定后面怎么量的事：有没有镜头运动（背景整体在动），还是固定画布；有几个镜头，切在哪；哪些东西是确定性的，哪些是随机的。

关于声音要诚实：你听不到。你只有响度、音头、频谱这些间接证据，能说“这一帧附近有一个突发的音头”，说不了“这是水滴声”。声源、台词、歌词、音乐是什么，只能来自用户或转写工具。

### 4 给每个对象定路线

列出片子里所有要管的对象，每个对象定三件事：怎么量、归哪一类验收、建议怎么重建。先把确定性的东西交给代码，只有几何和代码确实做不出来的部分才留给生成。

| 成分 | 怎么量 | 验收 | 重建 |
|---|---|---|---|
| 纯色或渐变背景、几何图形、界面元素 | 按颜色或亮度分离成遮罩，连通块，逐帧追踪位置、大小、角度 | 精确 | 代码 |
| 文字、字幕、排版 | 文字框、行高、字符位宽度、颜色、出现和消失帧；逐字动画就逐字追踪 | 精确 | 代码。字体认不出就写风格和度量，并列入缺口 |
| 镜头运动 | 相邻帧特征点匹配，估计平移、缩放、旋转，按镜头累加；主体区域要遮掉 | 统计（运动曲线）＋精确（起止和转向帧） | 三维或生成，由曲线驱动 |
| 切镜、转场、闪白、黑场 | 逐帧变化量的尖峰、整体亮度曲线 | 精确 | 代码（剪辑） |
| 刚体、产品、道具 | 遮罩或手工标注关键帧的包围框、朝向、尺寸 | 精确或统计，看能分离得多干净 | 三维、合成或生成 |
| 人物、动物 | 姿态关键点轨迹（工具可用且核对通过时）；否则在关键帧上手工标注；再加动作的节拍帧：起、转向、接触、停 | 节拍帧精确（放宽到 ±2–3 帧），姿态统计，长相和神态观感 | 生成或重拍，带原片做参考 |
| 随机群体：粒子、雨雪、烟、人群、水面 | 数量或面积曲线、分区域的密度、遮罩内光流的中位数（流向和速度） | 统计 | 粒子系统或生成 |
| 光和色：曝光变化、闪烁、调色 | 整体和九宫格的亮度、颜色均值曲线 | 统计 | 代码（调色）或生成 |
| 后期效果：抖动、模糊、色散、扭曲 | 抖动看整体位移的高频部分；其余量“哪里、多强、何时” | 事件精确＋观感 | 代码 |
| 声音 | 原声复用；响度曲线、音头；音头与画面事件相差几帧 | 统计 | 复用 |

对实拍和真人要把话说在前面：代码画不出一个真人，最后一步总要靠生成模型或重拍。这个包对实拍能保证的是时间、构图、镜头运动、动作节拍、光色变化这些对得上并且验得出；保证不了长相和质感逐像素一致。这一点写进 `rebuild.md` 的已知缺口，不要含糊。

人物只按看得见的外观描述，不写姓名、不推断身份。重建的目标是动作、构图、节奏一致，不是复制某个真人的脸。

原片上的作者署名、平台水印、账号名、商标：记录它的位置、大小和占位（比如“占 21 个字符位”），内容不默认照抄。用户说明这是自己的作品，再照原样填；否则留给用户填自己的。

### 5 写这条片子的尺子

把本文末尾的 `ruler.py` 原样保存，然后为这条片子写一个 `measure.py`。写法见后面的「measure.py 怎么写」。要点：

- 先调 `baseline()`。它不需要任何定制就能给出整体和九宫格的亮度、颜色、变化量，镜头运动，切镜，响度。哪怕对象级的测量一个都没写，光这些也能验出时间错位、构图跑偏、曝光不对。
- 再为第 4 步列出的每个对象加测量。每加一个，就把结果画回画面上看一眼（在几帧上把量到的位置打个框存成图），确认量的真是那个东西。没核对过的测量不写进包。
- 小字、细线、小物体在原分辨率上量；大块的东西缩小了量，快得多。
- 事件由规则从轨迹里推出来（见下一步），规则写在 `measure.py` 里。

### 6 定事件

事件是执行者对齐时间的锚点：出现、消失、起动、转向、接触、合并、停住、切镜、音头。尽量用规则从轨迹里推，这样重建片也能用同一条规则推出同名事件来比：

- 出现、消失：轨迹的第一帧、最后一帧，或某个量第一次越过阈值。
- 转向：速度变号的那一帧。到达最远：位置的极值帧。
- 接触、合并：两个对象的距离降到零，或两条轨迹并成一条。
- 停住：速度降到阈值以下并保持若干帧。

推出来的帧号要回到逐帧图上核对。规则有口径（比如“面积首次超过阈值”不等于“肉眼最早看见”），口径写进 `rebuild.md`，两边用同一口径就不影响对比。实在只能靠眼睛标的事件，在 `spec.json` 里标明是看图标注的，容差放宽，归到观感类去核对。

记录每个事件和每条轨道时用同一个格式，执行者一眼能看全：

```
对象｜起止帧｜关键值或轨迹｜与谁联动｜什么不能变｜证据位置
```

### 7 写验收并校准阈值

验收条目写进 `spec.json` 的 `acceptance`，`compare.py` 会逐条判。四种写法：

```json
{"id": "E-01", "class": "exact", "what": "标题停住的帧", "check": "event", "event": "title_settled", "max_frames": 1}
{"id": "E-02", "class": "exact", "what": "标题的横向位置轨迹", "check": "track", "object": "title", "metric": "x", "frames": [12, 90], "stat": "mean_abs", "max": 0.5}
{"id": "S-01", "class": "statistical", "what": "雨点密度曲线", "check": "track", "object": "rain", "metric": "density", "frames": [0, 300], "smooth": 15, "stat": "mean_abs", "max": 0.8}
{"id": "E-03", "class": "exact", "what": "片头静帧与原片重合", "check": "pixel", "frames": [0, 5], "max": 3}
{"id": "P-01", "class": "perceptual", "what": "人物回头时的神态", "check": "manual"}
```

`stat` 用 `mean_abs`（平均误差）或 `max_abs`（最大误差）；`smooth` 是先做多少帧的滑动平均再比，统计类用它来只比曲线形状。

阈值不能拍脑袋。定完以后必须做三次校准，这是这一步的核心：

```bash
# 一 原片对自己：所有误差必须是 0。不是 0 说明尺子本身不稳定（有随机性或依赖运行顺序）
# 二 原片对一份单纯重新压缩的拷贝：必须全部通过。不通过说明阈值比压缩噪声还严，放宽它
ffmpeg -i source.mp4 -c:v libx264 -crf 23 -pix_fmt yuv420p -c:a aac reenc.mp4
# 三 原片对一份故意做坏的拷贝（整体晚 3 帧）：必须有成批的条目不通过。全通过说明阈值太松，等于没验
ffmpeg -i source.mp4 -vf "tpad=start=3:start_mode=clone,trim=end_frame=<总帧数>" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy late3.mp4
```

每份拷贝都用 `measure.py` 量一遍，再跑 `compare.py`。阈值落在“压缩噪声的几倍以上、3 帧错位造成的误差以下”才有意义。校准结果用一句话写进 `rebuild.md`，让执行者知道通过不是白给的。

### 8 组包

按开头的目录组装。音轨原样抽出：`ffmpeg -i source.mp4 -vn -c:a copy audio_original.m4a`（扩展名随原片的音频编码）。证据帧从原片按帧号导出：`ffmpeg -i source.mp4 -vf "select='eq(n\,120)'" -frames:v 1 evidence/frame_0120.jpg`，局部加 `crop=宽:高:x:y`。每个对象至少一张看得清它长什么样的裁切，每个关键事件至少一张当帧画面。

`rebuild.md` 里的表格从 `tracks.csv` 用代码摘出来，不要手抄数字。

### 9 自检

- 包里的 `measure.py` 在包目录里对 `source` 重新跑一遍，结果和包里的 `tracks.csv` 一致。
- 三次校准都做了，结论和预期一致。
- `rebuild.md` 第一屏是“发生了什么”，不是参数表。
- `rebuild.md` 里每个数字都能在 `tracks.csv` 或 `events.json` 里找到出处；没量的东西都在已知缺口里。
- 对象名在三个文件里一致。
- 没有任何地方把目测的数当成量出来的数。
- 人物没有写姓名身份；署名水印按占位处理。

### 10 直接开始复刻

包组好、自检通过以后，不要停下来等用户，接着往下做重建。只有两种情况停在任务包：用户明确说只要任务包；当前环境不能跑代码或不能渲染视频。

- **换一个身份做。** 从这一步起把自己当成刚拿到这个包的执行者：只按 `rebuild.md`、`spec.json`、`tracks.csv`、`evidence/` 来做，不靠分析时留在脑子里的印象去补。做着做着发现缺了什么，说明包不完整：先把它量出来、补进包里，再继续。这样交出去的包对别的执行者也够用。
- **按 `rebuild.md` 第 6 节的顺序做。** 能用代码确定地画出来的先做（逐帧渲染成图再用 ffmpeg 编码，或任何顺手的渲染方式），对象的位置和大小直接读 `tracks.csv` 逐帧驱动。每做完一步就跑一次验收，看这一步对应的条目过了没有，过了再做下一步。
- **合上原声**，按原片的分辨率、帧率、总帧数导出成片。
- **跑完整验收**（见「验收怎么跑」）。精确类和统计类不通过的，回到对应步骤改，再验，直到通过；观感类对着 `sbs_*.jpg` 逐条写结论。改了几轮仍然过不了的，如实列出来，写明差多少、卡在哪。
- **不许为了通过去动尺子和阈值。** `measure.py` 和 `acceptance` 在这一步是只读的。确实发现尺子量错了，那是包的缺陷：修尺子、重量原片、重做三次校准，并在交付时说明改了什么。
- **代码做不出来的部分**（真人、实拍质感、复杂的三维）需要生成模型或拍摄。手上有可用的生成工具就用它，并用同一套验收去验；没有就把能做的做完，把剩下的明确标成未完成，写清需要什么工具或素材。

### 11 交付

交给用户：重建出来的视频、能重新跑出它的源代码、验收报告（`report.md`）和几张最能说明问题的同帧对照图、整个任务包的 zip。说明里用几句话讲：验收一共多少条、通过多少、哪些没过差多少、观感类的结论、已知缺口、需要用户确认的事（署名怎么填、声音是什么）。停在任务包没有重建时，说明原因。

## rebuild.md 怎么写

固定这八节，顺序不变。写给一个聪明但没看过这条片子的执行者。

```
# 重建任务包｜<文件名>（<宽>×<高>，<帧率> 帧/秒，<总帧数> 帧，<时长> 秒）

## 1 任务
要交什么（成片、能重跑的源代码、验收报告），什么叫做完（验收全部通过）。

## 2 规格与素材规则
分辨率、帧率、总帧数、帧号怎么算；原片能用来干什么、不能干什么；原声怎么处理；署名和水印怎么处理。

## 3 全片发生了什么
一段人话。再加一句整体判断：固定画布还是有镜头运动，几个镜头。

## 4 完整动作
表格：编号｜帧范围｜动作｜起因 → 过程 → 结果。

## 5 对象与轨道
每个对象一小节：它是什么、长什么样（指向证据图）、什么不变、怎么动（从 tracks.csv 摘的关键帧表）、
对应 tracks.csv 里的哪些 object / metric。随机元素明说“只验统计”。最后是全片的关键事件表。

## 6 重建顺序
先做确定性的、能立刻验收的（画布、背景、文字），再做由逐帧数据直接驱动的对象，再做效果，
最后做随机元素和需要生成的部分。每一步写明做完应该通过哪几条验收。强调：逐帧数据直接读，不要另拟合一条“差不多”的曲线；
不通过就回到对应步骤改，不许整体平移或变速去凑。

## 7 验收
两条命令（量重建片、跑对比）；三类验收各包含什么；校准结论。

## 8 已知缺口
没量的、量得不准的（写出精度）、口径上要注意的、靠眼睛判断的。
```

## spec.json 的结构

```json
{
  "meta": {"source": "source.mp4", "width": 1920, "height": 1080, "fps": 30, "frames": 450, "duration_s": 15.0,
           "cuts": [132, 301], "camera": "有镜头运动 / 固定画布",
           "audio": {"file": "audio_original.m4a", "offset_s": 0, "policy": "原样复用"}},
  "units": "x 为画面宽度百分比，y 为画面高度百分比，原点左上",
  "palette": {"background": [18, 18, 20]},
  "objects": [{"id": "title", "kind": "确定性", "rebuild": "代码", "accept": "精确"}],
  "tracks_index": ["对象｜起止帧｜关键值或轨迹｜与谁联动｜什么不能变｜证据位置"],
  "events": [{"event": "title_settled", "frame": 48, "time_s": 1.6}],
  "acceptance": [],
  "forbidden": ["原片像素出现在成片里", "整体变速或平移时间轴", "修改 acceptance 里的阈值"]
}
```

`tracks.csv` 的列固定为 `frame,time_s,object,metric,value,unit`。位置类的值一律是画面百分比，这样换分辨率量也能比。

## measure.py 怎么写

骨架如下。参数集中放在文件开头，并写明每个数是怎么定的；主体是一次逐帧循环，循环里每个对象一小段；循环之后把逐帧结果连成轨迹、推出事件。

```python
#!/usr/bin/env python3
"""<片名> 专用的尺子。用法: python3 measure.py <视频> <输出目录>   （ruler.py 放在同一目录）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ruler import info, frames, Tracks, baseline, blobs, link

W, H = 640, 360                      # 测量分辨率：能分辨最小的被测对象就够
MIN_AREA = 80                        # 小于这个面积的连通块当噪声（像素，按测量分辨率）

def main(video, out):
    fps = info(video)["fps"]
    T = Tracks(fps)
    baseline(video, T, camera=True)  # 底座：亮度、颜色、变化量、镜头、切镜、响度。固定画布的片子传 camera=False
    per_frame = []
    for f, a in frames(video, W, H):
        mask = (a[..., 0] > 200) & (a[..., 1] < 80)        # 例：把某个颜色的对象分离出来。分离条件按这条片子来定
        per_frame.append(blobs(mask, MIN_AREA))
    tracks = [tr for tr in link(per_frame, max_dist=0.04 * W) if len(tr) >= 0.3 * fps]
    for i, tr in enumerate(sorted(tracks, key=lambda t: t[0][0]), 1):
        for f, b in tr:
            T.put(f, f"obj_{i}", "x", b["x"] / W * 100); T.put(f, f"obj_{i}", "y", b["y"] / H * 100)
            T.put(f, f"obj_{i}", "w", b["w"] / W * 100); T.put(f, f"obj_{i}", "h", b["h"] / H * 100)
        T.event(f"obj_{i}_appears", tr[0][0])
        if tr[-1][0] < len(per_frame) - 2:
            T.event(f"obj_{i}_disappears", tr[-1][0] + 1)
    T.save(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
```

工具箱里有什么、什么时候用：

- `baseline(video, T, camera)`：任何片子的第一步。
- `frames(video, w, h, pix, first, last)`：逐帧取图。只量某一段时用 `first`、`last`。
- `blobs(mask, min_area)` 和 `link(blobs_by_frame, max_dist)`：能用颜色、亮度、帧差分离出来的对象，量位置和大小并连成轨迹。对象给的是连通块的质心和包围框。
- `camera_motion(prev_gray, gray, mask)`：镜头的逐帧运动。主体占画面很大时，用 `mask` 把主体遮掉，否则主体的动会被算成镜头的动。返回的内点比例低于 0.5 时这一帧不可信。画面里没有静止背景（满屏都是在动的东西）时不要用它。
- `flow_median(prev_gray, gray, mask)`：一群随机小东西的整体流向和速度。光流在整幅画面上算，用 `mask` 圈区域，不要先裁成窄条。
- `radial_peaks(gray, cx, cy, r_min, r_max)`：以某点为圆心的细圆环半径，在原分辨率上用。
- `loudness(video)`：响度曲线。
- 同名对象不好用颜色分离时，换思路：和背景帧相减、和上一帧相减、在固定区域里统计、用 `cv2.matchTemplate` 拿一小块图样去跟踪。

量人的姿态可以用 mediapipe，但有两个前提：环境里装得上并且能拿到模型文件（`pose_landmarker_lite.task`，需要联网下载一次）；跑出来的骨架要在十来帧上画回画面核对。任何一个不满足，就退回到在关键帧上手工标注头、肩、手、脚的位置，并在缺口里写明精度低。

```python
def pose_tracks(video, T, model, w=480, obj="person", first=0, last=None):
    import mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    m = info(video); h = max(2, round(w * m["height"] / m["width"] / 2) * 2)
    opts = vision.PoseLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=model),
                                        running_mode=vision.RunningMode.VIDEO, num_poses=1)
    hit = 0
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        for f, a in frames(video, w, h, "rgb24", first, last):
            res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(a)), int(f / m["fps"] * 1000))
            if res.pose_landmarks:
                hit += 1
                for i, p in enumerate(res.pose_landmarks[0]):       # 33 个关键点，只记可见的
                    if p.visibility > 0.5:
                        T.put(f, obj, f"lm{i:02d}_x", p.x * 100); T.put(f, obj, f"lm{i:02d}_y", p.y * 100)
    return hit                                                       # 检出姿态的帧数；远少于总帧数时不要用这份结果
```

写尺子时最容易犯的错：

- 量的时候用了只有原片才有的信息（比如写死“第 240 帧开始找”）。重建片晚了几帧就量不到了。范围放宽，让规则自己找。
- 结果有随机性或依赖上一次运行。原片对自己不是 0 就是这个问题。
- 换了量法没有重新校准。尺子一改，原片的 `tracks.csv` 必须重量，阈值必须重校。
- 阈值类的口径没写出来。

## 验收怎么跑

```bash
python3 measure.py rebuild.mp4 m_new
python3 compare.py source.mp4 rebuild.mp4 report --orig-tracks . --new-tracks m_new --spec spec.json
```

`compare.py` 做四件事：核对规格；同帧号逐帧算像素差，挑出最差的帧，拼成左原片右重建的对照图 `sbs_worst_*.jpg` 和均匀取样的 `sbs_even_*.jpg`，另出一条并排视频；诊断有没有整体错位（只诊断，不替你对齐）；把两份轨迹和事件逐项相减，按 `acceptance` 逐条给出通过或不通过。结果在 `report/report.md`。

## 怎么知道这个包够不够好

真正的检验是把包交给一个没看过原片分析过程的执行者，看它能不能只凭这个包做出通过验收的成片。有条件时这样比：同一个执行者、同样的工具和预算，一次只给原片加一段文字描述，一次给这个包，各做一遍，再由第三方拿两个成片分别和原片对比。包的价值就是这两次结果的差。

## 脚本

三个脚本都原样保存，不要改写。

### probe_video.py

```python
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
```

### ruler.py

```python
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
    """任何片子都能直接用的底座测量：整体与九宫格的亮度、颜色、变化量，镜头运动，切镜，响度。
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
        for r in range(3):
            for c in range(3):
                cell = (slice(r * h // 3, (r + 1) * h // 3), slice(c * w // 3, (c + 1) * w // 3))
                T.put(f, f"grid_{r}{c}", "luma", g[cell].mean(), "level")
                T.put(f, f"grid_{r}{c}", "change", d[cell].mean(), "level")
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
```

### compare.py

```python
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
```
