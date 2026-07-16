"""RenderRequest — 统一的渲染请求

CLI / API / OpenClaw Skill 全部使用相同的请求格式。
"""
from dataclasses import dataclass, field
from typing import Any, Union


@dataclass
class RenderRequest:
    """一次渲染请求。

    所有调用方（CLI、API、Skill）都构造此对象传给 Pipeline。
    """

    template: str = ""                    # 模板名或路径
    variables: Union[str, dict[str, Any]] = field(default_factory=dict)

    # 路径
    resource_dir: str = "~/xsh-work/素材"
    output_dir: str = "~/xsh-work/短视频"

    # 渲染器选择
    renderer: str = "ffmpeg"             # "ffmpeg" | "jianying" | "html"

    # 调试
    debug: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
