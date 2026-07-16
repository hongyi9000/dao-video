"""Animation — 动画定义"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AnimationType(str, Enum):
    KEN_BURNS = "ken_burns"       # 缩放平移
    TYPEWRITER = "typewriter"     # 逐字渐显
    FADE_IN = "fade_in"           # 淡入
    FADE_OUT = "fade_out"         # 淡出
    SLIDE_UP = "slide_up"         # 上滑入


class Easing(str, Enum):
    LINEAR = "linear"
    SMOOTHSTEP = "smoothstep"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"


@dataclass
class Animation:
    """应用于图层的动画效果。"""

    type: AnimationType
    params: dict[str, Any] = field(default_factory=dict)
    easing: Easing = Easing.SMOOTHSTEP
    start_time: float = 0.0
    end_time: float = 0.0  # 0 = 图层持续时长
