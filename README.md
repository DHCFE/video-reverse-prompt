# video-reverse-prompt

把一条现成的视频“反解”出来，让 AI 能照着重做。里面有两个 skill，按你的目的选一个。

## 怎么用

**第一步**，把这句话发给你的 agent（Claude Code、Codex 等）：

> 安装这个仓库里的 skill：https://github.com/DHCFE/video-reverse-prompt

**第二步**，把视频发给它，说：

> 反解这条视频

它会先问你一句：打算用**视频模型**（Seedance 等）生成，还是用**文本模型**（GPT、Claude）生成。选一个就行：

- 选视频模型：得到一段提示词，粘进 Seedance 这类模型就能生成相似的视频。
- 选文本模型：它会先把视频拆成一个任务包，然后直接开始写代码 1:1 复刻，做完自动和原片逐帧对比。

想跳过这一问，直接说“用 video-reverse-prompt-fine 反解这条视频”（文本模型）或“用 video-reverse-prompt 反解这条视频”（视频模型）。

## 两个 skill 的区别

| | video-reverse-prompt | video-reverse-prompt-fine |
|---|---|---|
| 给谁用 | 视频生成模型（Seedance 等） | 能写代码的 AI（Claude Code、Codex 等） |
| 得到什么 | 一段结构化的中文提示词 | 复刻出来的视频、验收报告，以及任务包（说明、逐帧数据、截图、原片、验收脚本） |
| 带不带原片 | 不带 | 带 |
| 适合 | 想生成一条风格、动作、节奏相近的新视频 | 想把原片尽量一模一样地重做出来 |

实拍、动画、录屏、三维都可以用。

## 说明

- 真人实拍的视频，1:1 复刻能保证的是时间、构图、镜头运动、动作节奏对得上；长相和质感做不到一模一样。
- 需要电脑上有 ffmpeg 和 Python，没有的话 agent 会自己装。

## 给 agent 的安装说明

本仓库有两个 skill，各是一个文件夹，里面只有一个 `SKILL.md`：`video-reverse-prompt/` 和 `video-reverse-prompt-fine/`。把这两个文件夹复制到你的 skills 目录下（Claude Code 是 `~/.claude/skills/`，其他 agent 按各自的约定）。运行时需要 `ffmpeg`、`python3`，以及 Python 包 `pillow`、`numpy`、`scipy`、`opencv-python`（后两个只有 fine 版用到）。
