# AI Video Engine (AVE) — 实现方案

> 版本：V3.2 | 2026-07-16 | 架构：三层流水线

---

## 一、设计目标

把**一段口播文案**自动变成**竖版东方文化短视频**。

核心原则：

```
不是: 文案 → ffmpeg → 视频
而是: Template（定布局）+ Variables（定内容）
        → Layout Engine（编译为绝对坐标 RenderPlan）
        → Renderer（执行，不思考）
        → MP4
```

---

## 二、整体架构

### 三层流水线

```
┌─────────────────────────────────────────────┐
│  第一层：文案预处理                          │
│                                             │
│  原始文案                                    │
│    ↓ 口播优化 Agent (oral_optimizer.md)       │
│  口语化短句 + emotion/pause/speed/stress      │
│    ↓ Voice Director (voice_director.py)      │
│  配音方案 (声线/呼吸/环境声/BGM)              │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  第二层：配音引擎                            │
│                                             │
│  TTS Provider (tts_provider.py)              │
│    ├─ Edge-TTS: 一次性生成（当前）            │
│    └─ CosyVoice: 逐句生成（未来）             │
│  Audio Post (audio_post.py)                  │
│    ├─ 逐句 WAV 拼接                          │
│    ├─ 呼吸插入 (breath01-03.wav)             │
│    ├─ 环境声混音 (-30dB)                      │
│    └─ BGM 叠加                               │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  第三层：视频渲染                            │
│                                             │
│  Template 加载 → Variables 注入              │
│    ↓ Layout Engine (layout_engine.py)        │
│  RenderPlan (全绝对坐标)                      │
│    ↓ Subtitle Engine (subtitle_engine.py)    │
│  ASS Karaoke 字幕                            │
│    ↓ FFmpeg Renderer (ffmpeg_renderer.py)    │
│  MP4 成品                                    │
└─────────────────────────────────────────────┘
```

### 数据流

```
选题 → 账号信息.md
  ↓
原始文案 → variables JSON
  ↓
口播优化 Agent → segments JSON
  [
    {"text":"短句","emotion":"平静","pause":600,"speed":0.90,"stress":"重读词"}
  ]
  ↓
Voice Director → 配音方案
  {
    "voice": { "provider":"cosyvoice", "voice_id":"male_35_friend", ... },
    "breath": { "plan": [{after_segment:1, breath_file:"breath01.wav"}] },
    "ambient": { "track": "gentle_rain.wav", "volume": 0.03 }
  }
  ↓
TTS Provider → 配音 WAV/MP3
  ↓
Audio Post → 完整配音（拼接+呼吸+环境声）
  ↓
Video Renderer → MP4
```

---

## 三、引擎模块详解

### 3.1 口播优化引擎 (`engine/oral_optimizer.py`)

**职责**：书面文案 → 口语化配音脚本

**输入**：原始 subtitle 数组（一段一段的文案）

**输出**：结构化 segments JSON

```python
from engine.oral_optimizer import OralOptimizer

optimizer = OralOptimizer()
result = optimizer.optimize_to_variables(
    raw_text=["你有没有发现，现代人越来越累了。"],
    title="为什么现代人越来越累"
)
# → {"subtitle": [...], "segments": [{text, emotion, pause, speed, stress}, ...]}
```

**改写规则**（`agents/oral_optimizer.md`）：

| 维度 | 规则 |
|------|------|
| 断句 | 长句拆短 4-8 字，逗号变句号 |
| 口语化 | 去书卷尾音，书面词换口头词 |
| 节奏 | 3-2-4 呼吸组，段落间大停顿 |
| 语气 | 疑问→共鸣，结论→缓重，结尾→余味 |

**情绪标签**：疑问 / 平静 / 温柔 / 坚定 / 感叹 / 轻松 / 沉稳 / 共鸣 / 反问 / 劝慰

### 3.2 Voice Director (`engine/voice_director.py`)

**职责**：segments → 完整配音方案

**输入**：已优化的 segments + 标题

**输出**：配音方案 dict

```python
from engine.voice_director import direct_voice

plan = direct_voice(variables)  # 一行搞定
# → {voice, breath, ambient, bgm, session}
```

**自动匹配逻辑**：

| 内容关键词 | 声线 | 速度 | 风格 |
|-----------|------|------|------|
| 道德经/老子/经典 | male_55_wisdom | 0.82 | 沉稳厚重 |
| 庄子/逍遥 | male_40_story | 0.90 | 有故事感 |
| 修身/日常 | male_40_calm | 0.88 | 温柔沉稳 |
| 焦虑/累/静不下来 | male_35_friend | 0.92 | 朋友聊天 |
| 晚安/入眠 | male_35_soft | 0.78 | 轻柔慢语 |

**环境声匹配**：

| 关键词 | 环境声 |
|--------|--------|
| 山/云/竹/修行 | bamboo_wind.wav |
| 水/溪/上善 | river_flow.wav |
| 茶/席/慢 | tea_room.wav |
| 雨/静/夜 | gentle_rain.wav |
| 香/焚/古 | incense.wav |
| 鸟/晨/林 | forest_birds.wav |

**呼吸插入规则**：
- 段落结束（pause>=800ms）→ 必插呼吸
- 情绪转换 → 40% 概率插呼吸
- 每 4-6 句至少一次

### 3.3 TTS 抽象层 (`engine/tts_provider.py`)

**职责**：统一 TTS 接口，支持多引擎切换

```python
from engine.tts_provider import generate_tts

audio_path = generate_tts(variables, voice_plan=plan, output_name="主题名")
```

**当前实现**：
- Edge-TTS（zh-CN-YunjianNeural，rate=-20%）
- 优先使用 `subtitle_raw`（优化版纯文本）
- 降级使用 `subtitle` 数组

**未来扩展**：
- CosyVoice 逐句生成（每句独立 WAV + emotion 参数）
- 多声线切换

### 3.4 音频后制 (`engine/audio_post.py`)

**职责**：逐句 WAV → 拼接 + 呼吸 + 环境声 + BGM

```python
from engine.audio_post import AudioPostProducer

producer = AudioPostProducer(shared_audio_dir="~/xsh-work/共享/audio")
output = producer.produce(
    sentence_wavs=["001.wav", "002.wav", ...],
    segments=segments,
    voice_plan=voice_plan,
    output_path="output.wav",
)
```

**处理步骤**：
1. 按 segments 顺序拼接句子 WAV
2. 句间插入静音（seg.pause 毫秒）
3. 按 breath_plan 插入呼吸音效
4. 混入环境声（-30dB volume=0.03）
5. 可选叠加 BGM

**素材目录**：

```
~/xsh-work/共享/audio/
├── breath/          # 呼吸音效
│   ├── breath01.wav
│   ├── breath02.wav
│   └── breath03.wav
├── ambient/         # 环境声
│   ├── bamboo_wind.wav
│   ├── river_flow.wav
│   ├── tea_room.wav
│   ├── gentle_rain.wav
│   ├── incense.wav
│   ├── forest_birds.wav
│   ├── wooden_fish.wav
│   └── guqin.wav
└── bgm/             # 背景音乐
```

### 3.5 全流程管线 (`engine/audio_pipeline.py`)

**职责**：一口命令跑完全部配音流程

```python
from engine.audio_pipeline import produce_audio

result = produce_audio(variables, optimize=False)
# → {voice_plan, audio_path, optimized_variables, ambient, breath_count}
```

---

## 四、模板系统

### Template 设计理念

**Template 定布局，Variables 定内容。** 绝不交叉。

模板 JSON（`templates/dao_default.json`）：

```json
{
  "canvas": { "width": 1080, "height": 1920, "fps": 24, "bg_color": "#0d0d14" },
  "resources": {
    "background": { "type": "image", "path": "图片/1.png" },
    "logo": { "type": "image", "path": "logo/logo.png" }
  },
  "layers": [
    { "id": "bg_image", "type": "image", "animations": ["ken_burns"] },
    { "id": "logo",     "type": "image", "position": {"x":40,"y":232}, "size":{"width":240} },
    { "id": "main_title","type":"text", "text_source":"subtitle", "position":{"x":"50%","y":"30%"} },
    { "id": "tagline",  "type": "text", "text":"道法自然", "position":{"x":"50%","y":1830} }
  ],
  "subtitle": { "karaoke": true, "max_chars": 8 },
  "audio": { "voice": {"volume":1.0}, "music": {"volume":0.15} }
}
```

### 字幕系统

**模式切换**（模板 `subtitle.karaoke` 字段）：

| 值 | 效果 |
|----|------|
| `true` | ASS `{\k}` 逐字高亮（待播暖白→已播金色） |
| `false` | 传统整段显示 |

**ASS Karaoke 格式**：

```
Style: Karaoke,Ma Shan Zheng,100,&H00D0E0E8,&H00FFD700,...

Dialogue: {\k40}上{\k40}善{\k40}若{\k40}水
```

**当前模板参数**：

| 参数 | 值 |
|------|-----|
| 画布 | 1080×1920, 24fps |
| 背景动画 | Ken Burns 1.0→1.08 |
| Logo | 左上 (40,232), 240px |
| 字幕位置 | y=30%, ASS MarginV=500 |
| 字体 | Ma Shan Zheng（毛笔粗体, 100px） |
| 高亮色 | 待播暖白 → 已播金色 |
| 底标 | "道法自然", y=1830, 半透明 |

---

## 五、多账号架构

### 目录结构

```
~/xsh-work/
├── accounts/
│   ├── 云隐山居/          # 山｜东方修行文化
│   │   ├── 素材/图片/       # 背景图
│   │   ├── 素材/logo.png    # 专属 Logo
│   │   ├── 文案/            # 变量 JSON
│   │   └── 输出/
│   │       ├── tts_samples/ # 配音
│   │       ├── subtitles/   # 字幕 ASS
│   │       └── videos/      # 成品 MP4
│   ├── 天地方圆/          # 命｜东方命理文化
│   │   └── ...（同上）
│   └── 东方观境/          # 相｜东方环境美学
│       └── ...
│
├── 共享/                 # 通用素材池
│   ├── 图片/
│   ├── 字体/
│   ├── audio/{breath,ambient,bgm}/
│   └── BGM/
│
├── 账号信息.md           # 三账号定位/人设/视觉/内容方向
└── ave_account.sh        # 一键出片脚本
```

### 三账号定位

| 账号 | 核心 | 研究对象 | 人设 | 商业方向 |
|------|------|---------|------|---------|
| 云隐山居 | 山｜修行文化 | **人** | 传统文化研究者 | 茶器、香器、课程 |
| 天地方圆 | 命｜命理文化 | **时间** | 传统文化科普者 | 国学课程、文化IP |
| 东方观境 | 相｜环境美学 | **空间** | 空间文化传播者 | 家居产品、设计 |

形成「人—时间—空间」东方文化内容矩阵。

### 一键脚本

```bash
bash ~/xsh-work/ave_account.sh <账号名> <文案名>

# 示例
bash ~/xsh-work/ave_account.sh 云隐山居 上善若水
```

引擎代码不变，通过 `--resource-dir` / `--output-dir` 切换账号。

---

## 六、CLI 命令参考

```bash
cd ~/.openclaw/workspace/main/dao-video

# 渲染视频
python3 cli.py render \
  -t dao_default \
  -v variables/demo.json \
  --voice audio.mp3 \
  -o output.mp4

# 口播优化（输出 prompt，手动发给 LLM）
python3 cli.py optimize -v variables/demo.json --prompt-only

# 口播优化（直调 API）
python3 cli.py optimize -v variables/demo.json -o optimized.json

# 列出资源
python3 cli.py list templates
python3 cli.py list renderers
```

---

## 七、项目文件结构

```
dao-video/
├── pipeline.py               # 🚪 唯一渲染入口
├── cli.py                    # 💻 命令行
├── SKILL.md                  # 使用说明
├── README.md                 # 开发文档
├── requirements.txt
│
├── templates/                # 模板 (JSON)
│   └── dao_default.json
├── variables/                # 变量示例
│   ├── demo.json
│   └── shangshan.json
│
├── agents/                   # Agent Prompt 模板
│   ├── oral_optimizer.md     #   口播优化 Agent
│   └── voice_director.md     #   Voice Director Agent
│
├── domain/                   # 数据模型
│   ├── canvas.py, layer.py, animation.py
│   ├── renderplan.py, render_request.py
│   ├── render_result.py, render_context.py
│   ├── resource.py, timeline.py
│
├── engine/                   # 业务引擎
│   ├── template_loader.py    #   模板加载
│   ├── variable_loader.py    #   变量加载
│   ├── validator.py          #   前置校验
│   ├── layout_engine.py      #   布局计算
│   ├── subtitle_engine.py    #   字幕生成（含 karaoke）
│   ├── oral_optimizer.py     #   口播优化（第一层）
│   ├── voice_director.py     #   配音导演（第二层）
│   ├── tts_provider.py       #   TTS 抽象层（第二层）
│   ├── audio_post.py         #   音频后制（第三层）
│   └── audio_pipeline.py     #   全流程管线
│
├── renderer/
│   ├── registry.py
│   └── ffmpeg_renderer.py   # RenderPlan → MP4
│
└── providers/
    ├── base.py
    └── local.py
```

---

## 八、依赖清单

| 工具 | 路径 | 用途 |
|------|------|------|
| ffmpeg-full | `/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg` | drawtext+ass+zoompan |
| Edge-TTS | `~/Library/Python/3.9/bin/edge-tts` | 云健配音 |
| MaShanZheng | `~/Library/Fonts/MaShanZheng.ttf` | 毛笔粗体 |
| fc-match | `/opt/homebrew/bin/fc-match` | 查字体族名 |
| Python 3.9+ | — | 引擎运行 |

### 待补充的音频素材

```
~/xsh-work/共享/audio/
├── breath/
│   ├── breath01.wav    # 短促吸气（0.3s）
│   ├── breath02.wav    # 中等呼吸（0.5s）
│   └── breath03.wav    # 深长呼吸（0.8s）
└── ambient/
    ├── bamboo_wind.wav  # 竹林风
    ├── river_flow.wav   # 溪流
    ├── tea_room.wav     # 茶室
    ├── gentle_rain.wav  # 细雨
    ├── incense.wav      # 焚香
    ├── forest_birds.wav # 林间鸟鸣
    ├── wooden_fish.wav  # 木鱼
    └── guqin.wav        # 古琴
```

---

## 九、已知经验

### 字体

- ASS 必须用 fontconfig 族名（`"Ma Shan Zheng"`），drawtext 用文件名（`"MaShanZheng"`）
- `fc-match` 验证族名
- ffmpeg `ass` 滤镜必须加 `fontsdir` 参数

### ASS Karaoke

- `{\k40}字` 花括号包裹才能正确解析
- 裸 `\k40` 会被当成文字渲染
- PrimaryColour=待播，SecondaryColour=已播高亮

### `template_loader.py`

- 返回字典漏字段会导致 pipeline 读不到配置
- 新增字段记得加

### Python 3.9

- 不支持 `X | Y` 类型语法，用 `Union[X, Y]`

---

## 十、路线图

| 版本 | 功能 | 状态 |
|------|------|------|
| V3.1 | 核心架构：Domain+Engine+Renderer+Providers | ✅ |
| V3.2 | ASS Karaoke + MaShanZheng + 多账号 + 口播优化 Agent | ✅ |
| V3.2.1 | Voice Director + TTS 抽象层 + 音频后制引擎 | ✅ |
| V3.2.2 | 音频素材入库 + 逐句拼接 + 环境声/呼吸实测 | 🔜 |
| V3.3 | 动态图层（人物/商品/GIF） | 📅 |
| V3.4 | CosyVoice 逐句生成 + 多声线 | 📅 |
| V3.5 | 多 Renderer（剪映/HTML Preview） | 📅 |
| V3.6 | OpenClaw API（POST /render） | 📅 |
