# AVE（AI Video Engine）产品说明文档

> 版本：V3.2 | 2026-07-16 | 用途：研发开发参考

---

## 1. 产品概述

### 1.1 产品定义

AVE 是一个**竖版短视频自动生成引擎**。输入文案和素材，输出可直接发布的视频。

### 1.2 核心场景

运营多个东方文化类小红书账号，每天需要产出大量短视频内容。AVE 把「写文案→配音→做视频」这个流程自动化。

### 1.3 当前能力

| 功能 | 说明 |
|------|------|
| 视频渲染 | 1080×1920 竖版 MP4，H.264，24fps |
| 字幕系统 | ASS 格式，支持卡拉 OK 逐字高亮 |
| 口播优化 | LLM 驱动：长句拆短、口语化、情绪标记 |
| 配音导演 | 自动匹配声线、环境声、呼吸方案 |
| 多账号 | 三账号独立素材/文案/输出，共享池复用 |

---

## 2. 系统架构

### 2.1 三层流水线

```
第一层：文案预处理
  原始文案 → 口播优化 Agent → segments JSON（emotion/pause/speed/stress）
           → Voice Director → 配音方案（声线/呼吸/环境声/BGM）

第二层：音频生产
  segments + 配音方案 → TTS Provider → 音频
                       → Audio Post Processor → 逐句拼接 + 呼吸 + 环境声

第三层：视频合成
  Template + Variables → Layout Engine → RenderPlan
                       → Subtitle Engine → ASS 字幕
                       → FFmpeg Renderer → MP4
```

### 2.2 模块清单

| 模块 | 文件 | 职责 |
|------|------|------|
| Pipeline | `pipeline.py` | 渲染唯一入口 |
| CLI | `cli.py` | 命令行接口 |
| Template Loader | `engine/template_loader.py` | JSON → Template 对象 |
| Variable Loader | `engine/variable_loader.py` | JSON → Variables 对象 |
| Validator | `engine/validator.py` | 5 项渲染前校验 |
| Layout Engine | `engine/layout_engine.py` | Template+Variables → RenderPlan |
| Subtitle Engine | `engine/subtitle_engine.py` | 文案 → ASS 字幕 |
| Oral Optimizer | `engine/oral_optimizer.py` | 文案 → 口语化 segments |
| Voice Director | `engine/voice_director.py` | segments → 配音方案 |
| TTS Provider | `engine/tts_provider.py` | TTS 引擎抽象层 |
| Audio Post | `engine/audio_post.py` | 逐句拼接 + 呼吸 + 环境声 |
| Audio Pipeline | `engine/audio_pipeline.py` | 全流程配音管线 |
| FFmpeg Renderer | `renderer/ffmpeg_renderer.py` | RenderPlan → MP4 |

### 2.3 数据模型（`domain/`）

| 模型 | 文件 | 说明 |
|------|------|------|
| Canvas | `canvas.py` | 画布（1080×1920, 24fps, 背景色） |
| Layer | `layer.py` | 图层（类型/锚点/位置/大小/文字/字体/动画） |
| Animation | `animation.py` | 动画（ken_burns/fade_in/typewriter） |
| Resource | `resource.py` | 资源引用（图片/视频/音频） |
| RenderPlan | `renderplan.py` | 渲染计划（全绝对坐标，Renderer 直接执行） |
| RenderRequest | `render_request.py` | 渲染请求（CLI/API 共用） |
| RenderResult | `render_result.py` | 渲染结果（成功/失败/日志/路径） |
| RenderContext | `render_context.py` | 贯穿上下文 |
| Timeline | `timeline.py` | 时间轴 |

---

## 3. 接口规范

### 3.1 CLI

```bash
# 渲染
python3 cli.py render \
  -t <template>      # 模板名（不含 .json）
  -v <variables>     # 变量文件路径 或 JSON 字符串
  --voice <path>     # 配音 MP3 路径
  --music <path>     # BGM 路径（可选）
  -o <output>        # 输出文件名
  --resource-dir <dir>   # 素材目录（默认 ~/xsh-work/素材）
  --output-dir <dir>     # 输出目录（默认 ~/xsh-work/短视频）
  --renderer <name>      # 渲染器（默认 ffmpeg）

# 口播优化（生成 prompt）
python3 cli.py optimize \
  -v <variables>          # 变量文件
  --prompt-only           # 只输出 prompt（不调 API）
  -o <output>             # 优化结果保存路径

# 列出
python3 cli.py list templates
python3 cli.py list renderers
```

### 3.2 Python API

```python
from pipeline import Pipeline

result = Pipeline().run(
    template="dao_default",
    variables={"subtitle": ["文案内容。"], "background": "图片/1.png", "logo": "logo.png"},
    voice="配音.mp3",
    music="bgm.mp3",       # 可选
    output="输出.mp4",
)

# result.success  → bool
# result.video_path → str
# result.duration   → float (秒)
# result.errors     → list[str]
```

### 3.3 口播优化 API

```python
from engine.oral_optimizer import OralOptimizer

optimizer = OralOptimizer()

# 仅生成 prompt（发给外部 LLM）
prompt = optimizer.build_prompt(["原始文案。"])

# 直调 LLM 优化（需 OPENAI_API_KEY + OPENAI_API_BASE）
result = optimizer.optimize_to_variables(
    raw_text=["原始文案。"],
    title="视频标题"
)
# → {"subtitle": [...], "segments": [{text, emotion, pause, speed, stress}]}
```

### 3.4 Voice Director API

```python
from engine.voice_director import direct_voice

plan = direct_voice(variables)  # 一行生成完整配音方案
# → {
#     "voice":   { provider, voice_id, speed, pitch, fallback },
#     "breath":  { enabled, plan: [{after_segment, breath_file}], volume },
#     "ambient": { enabled, track, volume },
#     "bgm":     { enabled, track },
#     "session": { emotion_arc, temperature }
#   }
```

### 3.5 音频后制 API

```python
from engine.audio_post import AudioPostProducer

producer = AudioPostProducer(shared_audio_dir="~/xsh-work/共享/audio")
output = producer.produce(
    sentence_wavs=["001.wav", "002.wav", ...],  # 逐句 WAV
    segments=segments,                            # 优化版 segments
    voice_plan=voice_plan,                        # Voice Director 输出
    output_path="final.wav",
)
# → 自动拼接 + 呼吸插入 + 环境声混音
```

---

## 4. 数据格式

### 4.1 Variables（内容变量）

```json
{
  "title": "视频标题",
  "subtitle": [
    "第一句文案。",
    "第二句文案。"
  ],
  "subtitle_raw": ["纯文本", "无情绪标签"],
  "segments": [
    {
      "text": "你有没有发现",
      "emotion": "疑问",
      "pause": 400,
      "speed": 0.95,
      "stress": "发现"
    }
  ],
  "background": "图片/1.png",
  "logo": "logo.png"
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| title | string | 否 | 视频标题（用于文件命名） |
| subtitle | string[] | 是 | 文案句子数组 |
| subtitle_raw | string[] | 否 | 优化版纯文本（无情绪标签，用于 TTS） |
| segments | object[] | 否 | 口播优化后的逐句结构化数据 |
| background | string | 是 | 背景图路径（相对于 resource-dir） |
| logo | string | 是 | Logo 路径（相对于 resource-dir） |

segments 元素：

| 字段 | 类型 | 说明 |
|------|------|------|
| text | string | 口语化短句（4-8 字） |
| emotion | string | 情绪标签：疑问/平静/温柔/坚定/感叹/轻松/沉稳/共鸣/反问/劝慰 |
| pause | int | 句末停顿毫秒数 |
| speed | float | 语速系数（0.78-1.10） |
| stress | string | 重读词（可选） |

### 4.2 Template（布局模板）

```json
{
  "version": "3.1",
  "canvas": {
    "width": 1080,
    "height": 1920,
    "fps": 24,
    "bg_color": "#0d0d14"
  },
  "resources": {
    "background": { "type": "image", "path": "图片/1.png" },
    "logo": { "type": "image", "path": "logo/logo.png" }
  },
  "layers": [
    {
      "id": "layer_id",
      "type": "image|text|video",
      "resource": "background",
      "anchor": "top_left|top_center|center_center|bottom_center",
      "position": { "x": "50% 或 40", "y": "50% 或 232" },
      "size": { "width": 240, "height": "auto 或 px" },
      "text": "静态文字",
      "text_source": "subtitle",
      "font": "MaShanZheng",
      "font_size": 72,
      "color": "#FFF8EB",
      "stroke_color": "#000000",
      "stroke_width": 3,
      "opacity": 0.9,
      "z_index": 10,
      "animations": [
        { "type": "ken_burns", "params": { "zoom_min": 1.0, "zoom_max": 1.08 } }
      ]
    }
  ],
  "subtitle": {
    "karaoke": true,
    "max_chars": 8
  },
  "audio": {
    "voice": { "volume": 1.0 },
    "music": { "volume": 0.15 }
  },
  "export": {
    "format": "mp4",
    "codec": "libx264",
    "crf": 18
  }
}
```

Layer 类型说明：

| type | 渲染方式 | 关键字段 |
|------|---------|---------|
| image | FFmpeg overlay | resource, position, size, opacity |
| text | FFmpeg drawtext | text / text_source, font, font_size, color |
| video | FFmpeg overlay (loop) | resource, position, size |

锚点说明：

| anchor | 含义 |
|--------|------|
| top_left | 左上角对齐 position |
| top_center | 顶部中点对齐 position |
| center_center | 中心对齐 position |
| bottom_center | 底部中点对齐 position |

坐标格式：
- 像素值：`40`、`232`
- 百分比：`"50%"`、`"30%"`（相对于画布）
- `"center"`：画布居中

### 4.3 RenderPlan（渲染计划）

Layout Engine 编译后的中间产物，所有坐标为绝对像素，Renderer 直接执行不需要计算。

```python
@dataclass
class RenderPlan:
    canvas: Canvas
    layers: list[RenderedLayer]   # 按 z_index 排序
    audio_voice: AudioTrack
    audio_music: AudioTrack
    subtitle_path: str            # ASS 字幕文件路径
    output_path: str

@dataclass
class RenderedLayer:
    id: str
    type: str                     # "image" | "text" | "video"
    x: int                        # 绝对像素
    y: int
    width: int
    height: int
    resource_path: str            # 文件绝对路径
    text: str                     # 已解析的文本
    font_path: str                # 字体绝对路径
    font_size: int
    color: str                    # 色值
    stroke_color: str
    stroke_width: int
    opacity: float
    z_index: int
    flags: RenderedLayerFlags     # from_subtitle 等标记
    animation_type: str           # "ken_burns" | "typewriter" | "fade_in"
    animation_params: dict
```

### 4.4 配音方案

```json
{
  "voice": {
    "provider": "cosyvoice",
    "voice_id": "male_35_friend",
    "fallback": "edge-tts:zh-CN-YunjianNeural:rate=-20%",
    "speed": 0.92,
    "pitch": 0
  },
  "breath": {
    "enabled": true,
    "pool": ["breath01.wav", "breath02.wav", "breath03.wav"],
    "plan": [{"after_segment": 1, "breath_file": "breath01.wav"}],
    "volume": 0.15
  },
  "ambient": {
    "enabled": true,
    "track": "gentle_rain.wav",
    "volume": 0.03
  },
  "bgm": {
    "enabled": false,
    "track": ""
  },
  "session": {
    "emotion_arc": ["疑问", "平静", "温柔"],
    "temperature": 0.7
  }
}
```

---

## 5. 多账号系统

### 5.1 目录结构

```
~/xsh-work/
├── accounts/
│   ├── <账号名>/
│   │   ├── 素材/
│   │   │   ├── 图片/       # 背景图（9:16，≥1080×1920）
│   │   │   └── logo.png    # 透明 PNG
│   │   ├── 文案/            # Variables JSON
│   │   └── 输出/
│   │       ├── tts_samples/ # 配音 MP3
│   │       ├── subtitles/   # 字幕 ASS
│   │       └── videos/      # 成品 MP4
│   ├── 云隐山居/    # 山｜修行文化
│   ├── 天地方圆/    # 命｜命理文化
│   └── 东方观境/    # 相｜环境美学
│
├── 共享/
│   ├── 图片/        # 通用背景图
│   ├── 字体/        # MaShanZheng.ttf 等
│   ├── audio/
│   │   ├── breath/  # 呼吸音效
│   │   ├── ambient/ # 环境声
│   │   └── bgm/     # 背景音乐
│   └── BGM/
│
└── ave_account.sh   # 一键出片
```

### 5.2 一键出片脚本

```bash
bash ~/xsh-work/ave_account.sh <账号名> <文案名>
```

自动：
1. 读 `accounts/<账号>/文案/<文案名>.json`
2. 读 `accounts/<账号>/输出/tts_samples/<文案名>.mp3`
3. 渲染到 `accounts/<账号>/输出/videos/<文案名>.mp4`

### 5.3 当前账号配置

| 账号 | 主题 | 对象 | 声线 | 环境声 |
|------|------|------|------|--------|
| 云隐山居 | 修行文化 | 人 | male_35_friend / male_55_wisdom | bamboo_wind |
| 天地方圆 | 命理文化 | 时间 | male_40_calm | incense |
| 东方观境 | 环境美学 | 空间 | male_40_calm | tea_room |

详见 `~/xsh-work/账号信息.md`

---

## 6. 配音系统

### 6.1 声线库

| voice_id | 性别 | 年龄感 | 风格 | speed | 适用 |
|----------|------|--------|------|-------|------|
| male_55_wisdom | 男 | 55+ | 沉稳厚重 | 0.82 | 道德经/经典 |
| male_40_story | 男 | 40 | 有故事感 | 0.90 | 庄子/逍遥 |
| male_40_calm | 男 | 40 | 温柔沉稳 | 0.88 | 修身/日常 |
| male_35_friend | 男 | 35 | 朋友聊天 | 0.92 | 现代焦虑 |
| male_35_soft | 男 | 35 | 轻柔慢语 | 0.78 | 晚安/冥想 |
| female_30_gentle | 女 | 30 | 温柔知性 | 0.90 | 女性视角 |

### 6.2 环境声库

| 文件 | 氛围 | 匹配关键词 |
|------|------|-----------|
| bamboo_wind.wav | 竹林风 | 山/云/竹/修行 |
| river_flow.wav | 溪流 | 水/溪/上善 |
| tea_room.wav | 茶室 | 茶/席/慢 |
| gentle_rain.wav | 细雨 | 雨/静/夜 |
| incense.wav | 焚香 | 香/焚/古 |
| forest_birds.wav | 林间鸟鸣 | 鸟/晨/林 |
| wooden_fish.wav | 木鱼 | 禅/木鱼 |
| guqin.wav | 古琴 | 琴/古 |

### 6.3 TTS 引擎

当前：Edge-TTS（zh-CN-YunjianNeural，rate=-20%）

未来：CosyVoice（逐句生成，支持 emotion/speed/pitch 独立控制）

---

## 7. 渲染流水线

### 7.1 渲染流程

```
Pipeline.run(request)
  │
  ├─ 1. 加载模板 → template dict
  ├─ 2. 加载变量 → variables dict
  ├─ 3. 创建 Provider（资源文件访问）
  ├─ 4. Validator 校验（5 项）
  │     ├─ 模板 JSON 结构合法
  │     ├─ 必需字段齐全
  │     ├─ 资源文件存在
  │     ├─ 图层不越界
  │     └─ 时间轴不冲突
  ├─ 5. 音频时长探测
  ├─ 6. 字幕生成（subtitle_engine → ASS）
  ├─ 7. 布局计算（layout_engine → RenderPlan）
  ├─ 8. 字幕路径注入
  └─ 9. FFmpeg 渲染 → MP4
```

### 7.2 FFmpeg 滤镜链

```
[背景图] → zoompan (Ken Burns)
         → overlay (Logo)
         → drawtext (tagline 底标)
         → ass (Karaoke 字幕)
         → [vout]

[配音]   → volume
[BGM]    → volume → amix → [aout]
```

### 7.3 依赖

| 工具 | 路径 | 版本 |
|------|------|------|
| ffmpeg-full | `/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg` | 8.1.2 |
| Edge-TTS | `~/Library/Python/3.9/bin/edge-tts` | latest |
| Python | `/opt/homebrew/bin/python3.11` | 3.11+ |

ffmpeg-full 需包含：libfreetype（drawtext）、libass（ass）、zoompan 滤镜。

---

## 8. 开发路线

| 版本 | 功能 | 状态 |
|------|------|------|
| V3.1 | 核心架构：Domain/Engine/Renderer/Providers 四层分离 | ✅ |
| V3.2 | ASS Karaoke + MaShanZheng 字体 + 多账号 + 口播优化 Agent | ✅ |
| V3.2.1 | Voice Director + TTS 抽象层 + 音频后制引擎 | ✅ |
| V3.2.2 | 音频素材入库 + 逐句拼接 + 环境声/呼吸实测 | 🔜 |
| V3.3 | 动态图层：人物/商品/GIF/二维码叠加 | 📅 |
| V3.4 | CosyVoice 逐句 TTS + 多声线 + 情绪控制 | 📅 |
| V3.5 | 多 Renderer：剪映模板 / HTML Preview | 📅 |
| V3.6 | OpenClaw REST API（POST /render） | 📅 |

---

## 9. 已知问题

1. **Edge-TTS 不支持逐句参数控制**：speed/pitch/emotion 无法逐句变化，短期用优化版文案的短句断句 + pause 间距改善节奏感，等 CosyVoice 安装后彻底解决
2. **音频素材为合成占位**：呼吸/环境声已用 ffmpeg 生成合成音效，可跑通流程，但需替换为真实录音以获得专业效果
3. ~~**输出路径 bug**~~ ✅ 已修复：`-o` 相对路径自动拼到 `output-dir/videos/`
4. ~~**Python 3.9 类型限制**~~ ✅ 已修复：全部迁移到 Python 3.11，使用原生 `X \| Y` / `list[X]` / `dict[X, Y]` 语法
5. **生图 API 不可用**：国内网络 OpenAI 直连超时，短期用本地素材图，后续可考虑国内图生 API

---

## 10. Agent Prompt 模板

### 10.1 口播优化 Agent

文件：`agents/oral_optimizer.md`

输入原始文案 → 输出口语化 segments JSON，每条标注 emotion/pause/speed/stress。

### 10.2 Voice Director Agent

文件：`agents/voice_director.md`

输入 segments JSON → 输出完整配音方案（声线/呼吸/环境声/BGM）。

两个 Agent 均可独立调用，也可通过引擎模块自动串联。
