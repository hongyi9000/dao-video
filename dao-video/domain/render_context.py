"""RenderContext — 贯穿整个渲染流程的上下文

所有模块（LayoutEngine、SubtitleEngine、Renderer）只接收这一个对象，
不再需要十几个参数。
"""
from dataclasses import dataclass, field
from typing import Any, Optional

from .render_request import RenderRequest
from .canvas import Canvas
from .renderplan import RenderPlan


@dataclass
class RenderContext:
    """渲染上下文。

    Pipeline 负责填充此对象，Engine 模块负责消费。
    """

    request: RenderRequest = field(default_factory=RenderRequest)

    # 加载后的数据
    template: dict[str, Any] = field(default_factory=dict)
    variables: dict[str, Any] = field(default_factory=dict)

    # 画布
    canvas: Canvas = field(default_factory=Canvas)

    # 渲染计划（Layout Engine 输出）
    render_plan: Optional[RenderPlan] = None

    # 缓存（跨模块共享）
    cache: dict[str, Any] = field(default_factory=dict)

    # 日志
    log: list[str] = field(default_factory=list)

    def info(self, msg: str):
        self.log.append(f"[INFO] {msg}")
        if self.request.debug:
            print(f"  {msg}")

    def warn(self, msg: str):
        self.log.append(f"[WARN] {msg}")
        print(f"  ⚠️  {msg}")

    def error(self, msg: str):
        self.log.append(f"[ERROR] {msg}")
        print(f"  ❌ {msg}")
