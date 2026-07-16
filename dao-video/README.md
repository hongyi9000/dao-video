# AI Video Engine (AVE)

> OpenClaw 视频能力模块。不只是脚本——是一个完整的渲染引擎。

## 设计原则

```
不是: 文案 → ffmpeg → 视频
而是: Template + Variables → Layout Engine → RenderPlan → Renderer → MP4
```

- **Template 定义布局**（坐标、字体、字号、锚点）
- **Variables 提供内容**（文案、素材引用）
- **Layout Engine** 是大脑：解析 Template + Variables → 绝对坐标 RenderPlan
- **Renderer** 不思考：只把 RenderPlan 翻译为 ffmpeg 命令

## 目录结构

```
dao-video/
├── pipeline.py              # 🚪 唯一入口
├── SKILL.md                 # OpenClaw Skill 描述
├── README.md                # 本文档
├── requirements.txt
│
├── models/                  # 📐 数据模型
│   ├── canvas.py            #   画布
│   ├── layer.py             #   图层（anchor + position 系统）
│   ├── resource.py          #   资源
│   ├── animation.py         #   动画
│   └── renderplan.py        #   渲染计划（全绝对坐标）
│
├── engine/                  # 🧠 核心引擎
│   ├── template_loader.py   #   模板加载
│   ├── variable_loader.py   #   变量加载
│   ├── validator.py         #   渲染前校验
│   ├── resource_manager.py  #   统一资源接口
│   ├── layout_engine.py     #   Template+Variables→RenderPlan
│   └── subtitle_engine.py   #   文案→ASS 字幕
│
├── renderer/                # 🎬 渲染器
│   ├── ffmpeg_filter_builder.py
│   └── ffmpeg_renderer.py   #   RenderPlan→MP4
│
├── templates/               # 📄 模板
│   └── dao_default.json
│
├── variables/               # 🏷️ 变量示例
│   └── demo.json
│
├── resources/               # 🎨 本地资源
│   ├── fonts/
│   ├── logo/
│   └── bgm/
│
├── output/                  # 📦 输出
│   ├── preview/
│   └── mp4/
│
└── utils/                   # 🔧 工具
```

## 快速开始

```python
from pipeline import Pipeline

pipe = Pipeline(
    materials_dir="~/xsh-work/素材",
    template_dir="templates",
)

result = pipe.run(
    template="dao_default",
    variables="variables/demo.json",
    voice="~/xsh-work/短视频/tts_samples/demo.mp3",
)

if result.success:
    print(f"✅ {result.output_path} ({result.duration:.1f}s)")
else:
    print(f"❌ {result.errors}")
```

## Template 系统

### 设计理念

**Template 固定，Variables 可变。**

```json
// Template（设计人员维护）
{
  "layers": [{
    "id": "main_title",
    "type": "text",
    "text_source": "subtitle",    // ← 从 Variables 取值
    "anchor": "top_center",       // ← 锚点
    "position": { "x": "50%", "y": "30%" },  // ← 相对位置
    "font": "ZCOOLQingKe",        // ← 固定样式
    "font_size": 72
  }]
}

// Variables（OpenClaw 输出）
{
  "subtitle": ["道家的精髓四个字，兵道伐谋。"]
}
```

Layout Engine 解析后：
```
x=540, y=576, font_size=72  ← 全绝对坐标
```

### Anchor（锚点）

| 锚点 | 含义 |
|------|------|
| top_left | 元素左上角对齐 position |
| top_center | 元素顶部中点对齐 position |
| center_center | 元素中心对齐 position |
| bottom_center | 元素底部中点对齐 position |

### 图层类型

| 类型 | 说明 |
|------|------|
| image | 图片/Logo/人物 |
| text | 文本（标题/标签） |
| video | 视频背景（V3.3+） |

## Variables 约定

OpenClaw 输出以下字段：

```json
{
  "title": "视频标题",
  "subtitle": ["句子1。", "句子2。"],
  "background": "背景资源ID",
  "logo": "Logo资源ID",
  "person": "人物图资源ID",
  "voice": "配音文件路径",
  "music": "BGM文件路径"
}
```

**重要：Variables 不包含任何布局信息。** 坐标、字体、字号全部在 Template 中。

## 开发路线

| 版本 | 功能 |
|------|------|
| V3.1 | 核心架构：Models → Layout Engine → FFmpeg Renderer |
| V3.2 | ASS 逐字高亮（卡拉OK） |
| V3.3 | 人物/商品/二维码/GIF 动态图层 |
| V3.4 | 多 Renderer（剪映/HTML Preview） |
| V3.5 | OpenClaw API（POST /render） |
