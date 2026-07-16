"""Layer — 图层定义"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Union

from .animation import Animation


class LayerType(str, Enum):
    IMAGE = "image"
    TEXT = "text"
    VIDEO = "video"


class Anchor(str, Enum):
    """锚点：定义 position 的参照位置。Layout Engine 据此计算绝对坐标。"""
    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER_LEFT = "center_left"
    CENTER_CENTER = "center_center"
    CENTER_RIGHT = "center_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"


@dataclass
class Position:
    """Template 中的相对位置。Layout Engine 解析后变为绝对坐标。"""
    x: Union[str, int] = "50%"   # "50%" | "center" | 540
    y: Union[str, int] = "50%"


@dataclass
class Size:
    """Template 中的尺寸。"""
    width: Union[str, int, None] = None    # "100%" | 1080 | None=auto
    height: Union[str, int, None] = None


@dataclass
class Layer:
    """Template 中的图层定义。

    Template 定义"怎么摆"（layout），Variables 提供"摆什么"（content）。
    """

    id: str
    type: LayerType
    resource: str = ""                  # 资源 ID（引用 Template.resources 或 Variables）
    anchor: Anchor = Anchor.CENTER_CENTER

    # 布局 → Layout Engine 负责解析到绝对坐标
    position: Position = field(default_factory=Position)
    size: Size = field(default_factory=Size)

    # 文本专用
    text: str = ""                      # 静态文本（如 tagline）
    text_source: str = ""               # 动态文本源（"title" | "subtitle"）
    font: str = ""
    font_size: int = 48
    color: str = "#FFFFFF"
    stroke_color: str = ""
    stroke_width: int = 0
    max_width: int = 900
    line_spacing: int = 0               # 0 = 自动 (font_size * 1.4)

    # 显示
    opacity: float = 1.0
    z_index: int = 0
    animations: list[Animation] = field(default_factory=list)

    # 时间（秒，从视频开始算。0 = 跟随字幕段）
    start_time: float = 0.0
    end_time: float = 0.0
