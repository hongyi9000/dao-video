# AI Video Engine (AVE) — 使用说明

> 版本：V3.2 | 最后更新：2026-07-16

---

## 一、概述

AVE 是一个独立的视频渲染引擎。**文案 + 素材 → 竖版短视频**。

### 完整工作流

```
1. 选题 & 写文案        → 文案 JSON → accounts/<账号>/文案/
2. 生成配音             → Edge-TTS  → accounts/<账号>/输出/tts_samples/
3. 渲染视频             → ave_account.sh 或 CLI → accounts/<账号>/输出/videos/
```

---

## 二、素材目录

### 单账号（旧模式）

```
~/xsh-work/素材/
├── 图片/               # 背景图（9:16 竖版，≥1080×1920）
│   ├── 1.png
│   └── 2.png
├── logo/               # Logo（透明 PNG）
│   └── logo.png
└── music/              # BGM（可选）
```

### 多账号（新模式）

```
~/xsh-work/
├── accounts/
│   ├── 云隐山居/          # 山｜东方修行文化
│   │   ├── 素材/
│   │   │   ├── 图片/       # ← 必有：背景图
│   │   │   └── logo.png    # ← 必有：Logo
│   │   ├── 文案/            # 变量 JSON 文件
│   │   └── 输出/
│   │       ├── tts_samples/ # 配音
│   │       ├── subtitles/   # 字幕 ASS
│   │       └── videos/      # 成品 MP4
│   ├── 天地方圆/          # 命｜东方命理文化
│   └── 东方观境/          # 相｜东方环境美学
│
├── 共享/                # 通用素材池（各账号可引用）
│   ├── 图片/
│   ├── 字体/
│   └── BGM/
│
├── 账号信息.md          # 账号人设/视觉风格/内容方向
└── ave_account.sh       # 一键出片脚本
```

### 素材要求

| 素材 | 必要 | 规格 |
|------|------|------|
| **背景图** | ✅ | 9:16 竖版，≥1080×1920，深色/道家风 |
| **Logo** | ✅ | PNG 透明底，正方形 |
| **文案** | ✅ | 口播文本，6-12 句，每句 ≤16 字 |
| **配音 MP3** | ✅ | Edge-TTS 云健男声, rate=-20% |
| **BGM** | ❌ | mp3，音量自动 0.15 |

---

## 三、使用方式

### 方式 A：一键脚本（推荐，多账号）

```bash
bash ~/xsh-work/ave_account.sh <账号名> <文案名>
```

示例：
```bash
bash ~/xsh-work/ave_account.sh 云隐山居 为什么现代人越来越累
bash ~/xsh-work/ave_account.sh 天地方圆 为什么越努力越焦虑
```

脚本自动：
1. 找到 `accounts/<账号>/文案/<文案名>.json`
2. 找到 `accounts/<账号>/输出/tts_samples/<文案名>.mp3`
3. 渲染到 `accounts/<账号>/输出/videos/<文案名>.mp4`

### 方式 B：CLI（单文件）

```bash
cd ~/.openclaw/workspace/main/dao-video

python3 cli.py render \
  -t dao_default \
  -v <变量文件.json> \
  --voice <配音.mp3> \
  --resource-dir <素材目录> \
  --output-dir <输出目录> \
  -o <输出文件名.mp4>
```

### 方式 C：Python API

```python
from pipeline import Pipeline

result = Pipeline().run(
    template="dao_default",
    variables="variables/my_content.json",
    voice="配音.mp3",
    output="输出.mp4",
)
```

---

## 四、文案变量文件

格式（放在 `accounts/<账号>/文案/<主题名>.json`）：

```json
{
  "title": "视频标题",
  "subtitle": [
    "第一句文案。",
    "第二句文案。",
    "每句建议 ≤16 字。",
    "6-12 句为宜，对应 20-50 秒视频。"
  ],
  "background": "图片/1.png",
  "logo": "logo.png"
}
```

> **注意**：`background` 和 `logo` 的路径相对于 `--resource-dir`（即账号的 `素材/` 目录）。

### 文案写作建议

- 开头一句抛钩子（疑问/共鸣/反常识）
- 中间引用经典 + 解析
- 结尾一段金句/行动建议
- 全文无标点（引擎会自动去标点、≤8 字短句分段）

### 配音生成

```bash
/Users/hongyi/Library/Python/3.9/bin/edge-tts \
  --voice=zh-CN-YunjianNeural \
  --rate=-20% \
  --text="文案全文（去掉引号，去掉换行）" \
  --write-media=<账号>/输出/tts_samples/<主题名>.mp3
```

---

## 五、模板参数

### dao_default 模板

| 参数 | 值 |
|------|-----|
| 画布 | 1080×1920, 24fps, 深色底 #0d0d14 |
| 背景动画 | Ken Burns 缩放 1.0→1.08 |
| Logo | 左上角 (40, 232), 宽 240px |
| 字幕 | 顶部居中, ASS Karaoke 逐字高亮 |
| 字体 | Ma Shan Zheng（马善政毛笔粗体, 100px） |
| 高亮 | 待播字暖白 → 已播字金色 |
| 底标 | "道法自然", y=1830, 半透明 |
| 配音音量 | 1.0 |
| BGM 音量 | 0.15 |

### 字幕模式

模板 `subtitle` 字段控制：

```json
"subtitle": {
  "karaoke": true,     // true=逐字高亮, false=整段显示
  "max_chars": 8       // 每段最大字数
}
```

### 模板图层一览

| 图层 ID | 类型 | Z | 说明 |
|---------|------|---|------|
| bg_image | 图片 | 0 | 背景 + Ken Burns |
| logo | 图片 | 10 | Logo 左上角 |
| main_title | 文本 | 20 | 字幕区（被 ASS 替代，实际不渲染） |
| tagline | 文本 | 30 | 底标"道法自然" |

---

## 六、常见问题

### 字体不生效

症状：改了字体名但视频没变化。

原因和修复：
1. **ASS 字幕**：字体名必须用 fontconfig 族名（如 `"Ma Shan Zheng"`），不是文件名 `"MaShanZheng"`。用 `fc-match "字体名"` 确认。
2. **drawtext 图层**：`_resolve_font()` 用文件名查找 `.ttf`，不用族名，两者独立。
3. **ass 滤镜**：需加 `fontsdir` 参数，`ffmpeg_renderer.py` 已自动添加 `~/Library/Fonts/`。

### 字幕显示 \\k 转义字符

症状：画面上看到 `\k40` 字样。

修复：ASS karaoke 必须用花括号 `{\\k40}字` 格式，裸 `\\k` 会被当成文字。

### 资源不存在

症状：Validator 报 `资源 'background' 不存在`。

修复：每个账号的 `素材/图片/` 必须自己放背景图。不会自动从共享池读取。

### 账号工具

| 操作 | 命令 |
|------|------|
| 新建账号 | `mkdir -p accounts/<新账号>/{素材/图片,文案,输出/{tts_samples,subtitles,videos}}` |
| 复制素材 | `cp 共享/图片/*.png accounts/<账号>/素材/图片/` |
| 查看账号信息 | `cat ~/xsh-work/账号信息.md` |

---

## 七、项目结构

```
dao-video/
├── pipeline.py              # 唯一入口
├── cli.py                   # 命令行
├── SKILL.md                 # 本文档
├── README.md
│
├── templates/               # 模板（定布局）
│   └── dao_default.json
├── variables/               # 变量示例
│   ├── demo.json
│   └── shangshan.json
│
├── domain/                  # 数据模型
│   ├── canvas.py, layer.py, animation.py
│   ├── renderplan.py, render_request.py
│   ├── render_result.py, render_context.py
│   ├── resource.py, timeline.py
│
├── engine/                  # 引擎
│   ├── template_loader.py   # JSON → Template
│   ├── variable_loader.py   # JSON → Variables
│   ├── validator.py         # 前置校验
│   ├── layout_engine.py     # Template+Variables → RenderPlan
│   └── subtitle_engine.py   # 文案 → ASS 字幕（含 karaoke）
│
├── renderer/
│   ├── registry.py
│   └── ffmpeg_renderer.py  # RenderPlan → MP4
│
└── providers/
    ├── base.py
    └── local.py
```

---

## 八、依赖

| 工具 | 路径/命令 | 用途 |
|------|---------|------|
| ffmpeg-full | `/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg` | drawtext+ass+zoompan |
| Edge-TTS | `~/Library/Python/3.9/bin/edge-tts` | 云健配音 |
| MaShanZheng | `~/Library/Fonts/MaShanZheng.ttf` | 毛笔粗体 |
| fc-match | `/opt/homebrew/bin/fc-match` | 查字体族名 |

---

## 九、路线图

| 版本 | 功能 | 状态 |
|------|------|------|
| V3.1 | 核心架构：Domain+Engine+Renderer+Providers | ✅ |
| V3.2 | ASS Karaoke 逐字高亮 + MaShanZheng 字体 + 多账号架构 | ✅ |
| V3.3 | 动态图层（人物/商品/GIF/二维码） | 🔜 |
| V3.4 | 多 Renderer（剪映/HTML Preview） | 📅 |
| V3.5 | OpenClaw API（POST /render） | 📅 |
