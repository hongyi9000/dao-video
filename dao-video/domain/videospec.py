"""VideoSpec — V3.3 核心数据协议

Audio Pipeline 输出 VideoSpec → Video Engine 渲染。

这是从"变量文件"升级为"视频规格协议"的关键一步。
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Hook:
    """开场钩子"""
    type: str = ""              # question / quote / statement / statistic
    text: str = ""


@dataclass
class VoiceProfile:
    """声音配置"""
    profile: str = ""           # Profile name (e.g., "yunyin_male01")
    engine: str = "qwen3"       # qwen3 / edge-tts
    ref_audio: str = ""         # 参考音频路径
    ref_text: str = ""          # 参考音频文案
    speed: float = 0.88         # 全局速度系数
    description: str = ""       # 声音描述 (沉静/东方/智慧)


@dataclass
class Transition:
    """段落过渡效果"""
    type: str = "none"          # none / crossfade / fade
    duration: float = 0.5       # 过渡时长（秒）


@dataclass
class Segment:
    """一个视频段落

    每个 Segment 独立控制：文案、背景、时长、过渡。
    """
    text: str = ""
    duration: float = 3.0       # 预估时长（秒）
    background: str = ""        # 背景素材路径或 ID
    emotion: str = ""           # 情绪标签
    pause: int = 300            # 句末停顿 (ms)
    speed: float = 0.90         # 语速系数
    stress: str = ""            # 重读词
    transition: Optional[Transition] = None  # 进入本段的过渡效果


@dataclass
class StyleSpec:
    """视觉风格"""
    template: str = "dao_default"   # 模板名
    font: str = "MaShanZheng"       # 字体
    color_theme: str = "black_gold" # 黑金 / 原木 / 墨绿
    logo: str = ""                  # Logo 覆盖


@dataclass
class VideoSpec:
    """完整的视频规格协议 — Render Engine 唯一输入

    分层设计：
    - level 1 (P0): 目前需要的字段
    - level 2 (P1): 素材自动匹配
    - level 3 (P3): AI 图片 prompt
    """
    # ── 基础信息 ──
    id: str = ""
    account: str = ""
    title: str = ""

    # ── 开场钩子 ──
    hook: Optional[Hook] = None

    # ── 声音 ──
    voice: VoiceProfile = field(default_factory=VoiceProfile)

    # ── 内容段落 ──
    segments: list[Segment] = field(default_factory=list)

    # ── 视觉风格 ──
    style: StyleSpec = field(default_factory=StyleSpec)

    # ── Level 2: 素材引用 (P1) ──
    materials: dict = field(default_factory=dict)
    # {"backgrounds": ["mountain_001", "tea_room_001"], "product": "bracelet_001"}

    # ── Level 3: AI 生成 (P3) ──
    image_prompts: list[dict] = field(default_factory=list)
    # [{"segment": 0, "prompt": "道士站在山雾中", "style": "水墨"}]


def videospec_to_dict(spec: VideoSpec) -> dict:
    """VideoSpec → JSON 兼容 dict"""
    result: dict = {
        "id": spec.id or "",
        "account": spec.account or "",
        "title": spec.title or "",
    }

    if spec.hook:
        result["hook"] = {"type": spec.hook.type, "text": spec.hook.text}

    result["voice"] = {
        "profile": spec.voice.profile,
        "engine": spec.voice.engine,
        "speed": spec.voice.speed,
    }
    if spec.voice.ref_audio:
        result["voice"]["ref_audio"] = spec.voice.ref_audio
        result["voice"]["ref_text"] = spec.voice.ref_text

    result["segments"] = []
    for seg in spec.segments:
        s = {
            "text": seg.text,
            "duration": seg.duration,
            "background": seg.background,
            "emotion": seg.emotion,
            "pause": seg.pause,
            "speed": seg.speed,
        }
        if seg.stress:
            s["stress"] = seg.stress
        if seg.transition:
            s["transition"] = {
                "type": seg.transition.type,
                "duration": seg.transition.duration,
            }
        result["segments"].append(s)

    result["style"] = {
        "template": spec.style.template,
        "font": spec.style.font,
        "color_theme": spec.style.color_theme,
    }
    if spec.style.logo:
        result["style"]["logo"] = spec.style.logo

    if spec.materials:
        result["materials"] = dict(spec.materials)
    if spec.image_prompts:
        result["image_prompts"] = [dict(p) for p in spec.image_prompts]

    return result


def dict_to_videospec(data: dict) -> VideoSpec:
    """dict → VideoSpec"""
    spec = VideoSpec(
        id=data.get("id", ""),
        account=data.get("account", ""),
        title=data.get("title", ""),
        voice=VoiceProfile(**data.get("voice", {})),
        style=StyleSpec(**data.get("style", {})),
        materials=data.get("materials", {}),
        image_prompts=data.get("image_prompts", []),
    )

    if "hook" in data:
        spec.hook = Hook(**data["hook"])

    for seg in data.get("segments", []):
        t = None
        if "transition" in seg:
            t = Transition(**seg["transition"])
        spec.segments.append(Segment(
            text=seg.get("text", ""),
            duration=seg.get("duration", 3.0),
            background=seg.get("background", ""),
            emotion=seg.get("emotion", ""),
            pause=seg.get("pause", 300),
            speed=seg.get("speed", 0.90),
            stress=seg.get("stress", ""),
            transition=t,
        ))

    return spec
