"""ResourceProvider — 资源提供者基类

所有资源通过此接口获取。Renderer 不知道资源来自本地/S3/HTTP。
"""
from abc import ABC, abstractmethod
from pathlib import Path
 


class ResourceProvider(ABC):
    """资源提供者抽象基类。"""

    @abstractmethod
    def get(self, resource_id: str, resource_def: dict | None = None) -> Path | None:
        """获取资源文件路径。"""
        ...

    @abstractmethod
    def exists(self, resource_id: str, resource_def: dict | None = None) -> bool:
        """检查资源是否存在。"""
        ...

    @abstractmethod
    def get_font(self, font_name: str) -> Path | None:
        """获取字体文件路径。"""
        ...

    @abstractmethod
    def list(self, resource_type: str = "") -> list[str]:
        """列出可用资源 ID。"""
        ...
