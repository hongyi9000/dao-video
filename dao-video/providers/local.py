"""LocalProvider — 本地文件系统资源提供者"""
from pathlib import Path
 

from .base import ResourceProvider
class LocalProvider(ResourceProvider):
    """从本地目录加载资源。"""

    def __init__(self, base_dir: str | Path):
        self.base_dir = Path(base_dir).expanduser().resolve()

    def get(self, resource_id: str, resource_def: dict | None = None) -> Path | None:
        if resource_def and resource_def.get("path"):
            full = self.base_dir / resource_def["path"]
            if full.is_file():
                return full

        for ext in [".png", ".jpg", ".mp3", ".mp4", ".ttf", ".otf"]:
            candidate = self.base_dir / f"{resource_id}{ext}"
            if candidate.is_file():
                return candidate
        return None

    def exists(self, resource_id: str, resource_def: dict | None = None) -> bool:
        return self.get(resource_id, resource_def) is not None

    def get_font(self, font_name: str) -> Path | None:
        search_dirs = [
            self.base_dir / "fonts",
            Path.home() / "Library" / "Fonts",
            self.base_dir,
        ]
        for d in search_dirs:
            for ext in [".ttf", ".otf"]:
                fp = d / f"{font_name}{ext}"
                if fp.is_file():
                    return fp
        return None

    def list(self, resource_type: str = "") -> list[str]:
        ids = []
        if self.base_dir.is_dir():
            for f in self.base_dir.rglob("*"):
                if f.is_file() and not f.name.startswith("."):
                    rel = f.relative_to(self.base_dir)
                    ids.append(str(rel.with_suffix("")))
        return ids
