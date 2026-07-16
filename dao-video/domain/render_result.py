"""RenderResult — 统一的渲染结果"""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RenderResult:
    """一次渲染的结果。

    OpenClaw 可以直接用 result.success 判断，不用关心文件系统细节。
    """

    success: bool = False

    # 输出文件
    video_path: str = ""
    cover_path: str = ""                 # 封面图（V3.3+）
    ass_path: str = ""                   # ASS 字幕文件

    # 渲染计划（可序列化，供调试/预览）
    renderplan: dict[str, Any] = field(default_factory=dict)

    # 统计
    elapsed: float = 0.0                 # 渲染耗时（秒）
    duration: float = 0.0                # 视频时长（秒）

    # 日志
    log: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
