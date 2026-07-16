"""Resource — 资源定义"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ResourceType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    FONT = "font"


@dataclass
class Resource:
    """模板引用的一个素材资源。"""

    id: str                           # 资源 ID（如 "logo", "bg001"）
    type: ResourceType                # 资源类型
    path: str                         # 相对于素材目录的路径
    width: Optional[int] = None       # 原始宽度（图片/视频）
    height: Optional[int] = None      # 原始高度
    duration: Optional[float] = None  # 视频/音频时长
