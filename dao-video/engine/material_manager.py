"""Material Manager — 素材索引 + 关键词自动匹配

V3.3: 让素材从"手工指定"变成"自动匹配"

目录结构：
  materials/
    background/               ← 背景素材
      metadata.json           ← 全局索引
    product/                   ← 产品素材
      metadata.json
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


DEFAULT_MATERIALS_DIR = os.path.expanduser("~/xsh-work/共享")


@dataclass
class MaterialMeta:
    """单张素材元数据"""
    id: str = ""
    path: str = ""
    type: str = ""              # background / product / person
    style: str = ""             # ink / photo / minimalist
    emotion: str = ""           # quiet / calm / mysterious / warm
    keywords: list[str] = field(default_factory=list)
    color_theme: str = ""       # black_gold / wood / ink_green
    width: int = 0
    height: int = 0


class MaterialManager:
    """素材管理器。

    - 索引本地素材库
    - 根据关键词/情绪自动匹配
    - 输出匹配结果供 Render Engine 使用
    """

    def __init__(self, base_dir: str = ""):
        self.base_dir = Path(base_dir or DEFAULT_MATERIALS_DIR)
        self._index: dict[str, list[MaterialMeta]] = {}

    def index(self, category: str, metadata_file: str = "metadata.json") -> list[MaterialMeta]:
        """扫描素材目录，建立索引。

        Args:
            category: 素材类型 (background / product / person)
            metadata_file: 元数据文件名

        Returns:
            该类型的所有素材列表
        """
        cat_dir = self.base_dir / category
        if not cat_dir.is_dir():
            return []

        meta_path = cat_dir / metadata_file
        if meta_path.is_file():
            with open(meta_path, encoding="utf-8") as f:
                raw = json.load(f)
            items = [_dict_to_meta(m, str(cat_dir)) for m in raw.get("items", [])]
        else:
            # 自动扫描：每个子目录或图片
            items = self._scan_directory(cat_dir, category)

        self._index[category] = items
        return items

    def match(
        self,
        category: str,
        emotion: str = "",
        keywords: list[str] = None,
        style: str = "",
        count: int = 1,
    ) -> list[MaterialMeta]:
        """根据条件匹配素材。

        Args:
            category: 素材类型
            emotion: 情绪标签
            keywords: 关键词列表
            style: 风格
            count: 返回数量

        Returns:
            匹配结果（按匹配度排序）
        """
        if category not in self._index:
            self.index(category)

        items = self._index.get(category, [])
        if not items:
            return []

        keywords = keywords or []
        scored = []

        for item in items:
            score = 0
            if emotion and item.emotion == emotion:
                score += 3
            for kw in keywords:
                if kw in item.keywords:
                    score += 2
            if style and item.style == style:
                score += 1
            scored.append((score, item))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:max(count, 1)]]

    def _scan_directory(self, cat_dir: Path, category: str) -> list[MaterialMeta]:
        """自动扫描目录，为每个图片生成基本元数据。"""
        items = []
        image_exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

        for f in sorted(cat_dir.glob("*")):
            if not f.is_file():
                continue
            if f.suffix.lower() not in image_exts:
                continue

            stem = f.stem
            # 从文件名提取关键词
            keywords = stem.replace("_", " ").replace("-", " ").split()

            items.append(MaterialMeta(
                id=stem,
                path=f.name,
                type=category,
                keywords=keywords,
            ))

        return items


def _dict_to_meta(d: dict, base_dir: str) -> MaterialMeta:
    return MaterialMeta(
        id=d.get("id", ""),
        path=d.get("path", ""),
        type=d.get("type", ""),
        style=d.get("style", ""),
        emotion=d.get("emotion", ""),
        keywords=d.get("keywords", []),
        color_theme=d.get("color_theme", ""),
        width=d.get("width", 0),
        height=d.get("height", 0),
    )


# ── 便捷函数 ──

def match_backgrounds(
    segments: list[dict],
    base_dir: str = "",
    default_bg: str = "图片/1.png",
) -> list[str]:
    """给每个 segment 自动匹配背景。

    Returns:
        每个 segment 对应的背景路径列表
    """
    mgr = MaterialManager(base_dir=base_dir)
    mgr.index("图片")

    results = []
    for seg in segments:
        emotion = seg.get("emotion", "")
        text = seg.get("text", "")
        # 从文字提取关键词
        keywords = list(text) if text else []

        matched = mgr.match(
            "图片",
            emotion=emotion,
            keywords=keywords[:3],
            count=1,
        )
        if matched:
            results.append(f"图片/{matched[0].path}")
        else:
            results.append(default_bg)

    return results

