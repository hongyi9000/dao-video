"""Canvas — 画布定义"""
from dataclasses import dataclass, field


@dataclass
class Canvas:
    """视频画布。所有坐标和尺寸的参照系。"""

    width: int = 1080
    height: int = 1920
    fps: int = 24
    bg_color: str = "#0d0d14"
    duration: float = 0.0  # 0 = 由音频/字幕决定

    @property
    def resolution(self) -> tuple[int, int]:
        return (self.width, self.height)
