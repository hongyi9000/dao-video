"""Renderer Registry — 渲染器注册与查找"""
from typing import Callable

from domain.renderplan import RenderPlan
class RendererRegistry:
    """渲染器注册表。

    新增 Renderer 只需注册，Pipeline 不用修改。
    """

    def __init__(self):
        self._renderers: dict[str, Callable] = {}

    def register(self, name: str, render_func: Callable):
        """注册一个渲染器。

        Args:
            name: 渲染器名（如 "ffmpeg", "html"）
            render_func: 签名 (RenderPlan) -> str 的可调用对象
        """
        self._renderers[name] = render_func

    def get(self, name: str) -> Callable:
        """获取渲染器。"""
        if name not in self._renderers:
            raise ValueError(f"未知渲染器: {name}。可用: {list(self._renderers.keys())}")
        return self._renderers[name]

    def list(self) -> list[str]:
        return list(self._renderers.keys())
