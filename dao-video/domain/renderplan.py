"""RenderPlan — 渲染计划（Layout Engine 输出，Renderer 输入）

RenderPlan 中所有坐标都是绝对像素值。
Renderer 不需要做任何布局计算。
"""
from dataclasses import dataclass, field
from typing import Optional

from .canvas import Canvas


@dataclass
class RenderedLayerFlags:
    """图层标记位，Renderer 据此调整渲染行为。"""
    from_subtitle: bool = False  # True = 文本来自字幕，ASS 已处理


@dataclass
class RenderedLayer:
    """一个完全解析的图层——所有坐标都是绝对像素。"""
    id: str
    type: str                          # "image" | "text" | "video"
    
    # 绝对布局
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0

    # 图片/视频
    resource_path: str = ""

    # 文本
    text: str = ""
    font_path: str = ""
    font_size: int = 48
    color: str = "#FFFFFF"
    stroke_color: str = ""
    stroke_width: int = 0
    max_width: int = 900

    # 显示
    opacity: float = 1.0
    z_index: int = 0

    # 标记
    flags: RenderedLayerFlags = field(default_factory=RenderedLayerFlags)

    # V3.3: segment 级背景和过渡
    transition_type: str = ""     # "none" / "crossfade" / "fade"
    transition_duration: float = 0.5
    segment_index: int = -1        # 所属 segment 索引

    # 时间
    start_time: float = 0.0
    end_time: float = 0.0

    # 动画（已解析的参数）
    animation_type: str = ""           # "ken_burns" | "typewriter" | "fade_in"
    animation_params: dict = field(default_factory=dict)


@dataclass
class AudioTrack:
    """音频轨道。"""
    path: str = ""
    volume: float = 1.0
    start_offset: float = 0.0  # 延迟（秒）


@dataclass
class RenderPlan:
    """完整的渲染计划——Renderer 的输入。

    所有坐标、路径、参数都已解析为绝对/最终值。
    Renderer 只需要「执行」，不需要「思考」。
    """

    canvas: Canvas = field(default_factory=Canvas)
    layers: list[RenderedLayer] = field(default_factory=list)
    audio_voice: Optional[AudioTrack] = None
    audio_music: Optional[AudioTrack] = None
    subtitle_path: str = ""             # ASS 字幕文件路径
    output_path: str = ""

    # V3.3: segment 级背景路径列表
    background_paths: list[str] = field(default_factory=list)
