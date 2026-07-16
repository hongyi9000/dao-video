"""Template Loader — 加载并解析模板 JSON"""
import json
from pathlib import Path
from typing import Any

from domain.layer import Layer, LayerType, Anchor, Position, Size
from domain.animation import Animation, AnimationType, Easing
from domain.resource import Resource, ResourceType
from domain.canvas import Canvas


def load_template(path: str | Path) -> dict[str, Any]:
    """加载模板 JSON 文件，返回解析后的数据字典。

    Returns:
        {
            "version": str, "canvas": Canvas,
            "resources": dict[str, Resource],
            "layers": list[Layer], "audio": dict, "export": dict,
        }
    """
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    version = raw.get("version", "1.0")

    c = raw.get("canvas", {})
    canvas = Canvas(
        width=c.get("width", 1080), height=c.get("height", 1920),
        fps=c.get("fps", 24), bg_color=c.get("bg_color", "#0d0d14"),
    )

    resources: dict[str, Resource] = {}
    for rid, rdef in raw.get("resources", {}).items():
        resources[rid] = Resource(
            id=rid, type=ResourceType(rdef.get("type", "image")),
            path=rdef.get("path", ""),
            width=rdef.get("width"), height=rdef.get("height"),
            duration=rdef.get("duration"),
        )

    layers: list[Layer] = []
    for ldef in raw.get("layers", []):
        layers.append(_parse_layer(ldef))

    return {
        "version": version, "canvas": canvas,
        "resources": resources, "layers": layers,
        "audio": raw.get("audio", {}), "export": raw.get("export", {}),
        "subtitle": raw.get("subtitle", {}),
    }


def _parse_layer(ldef: dict) -> Layer:
    pos = ldef.get("position", {})
    sz = ldef.get("size", {})
    animations = []
    for adef in ldef.get("animations", []):
        animations.append(Animation(
            type=AnimationType(adef["type"]),
            params=adef.get("params", {}),
            easing=Easing(adef.get("easing", "smoothstep")),
            start_time=adef.get("start_time", 0.0),
            end_time=adef.get("end_time", 0.0),
        ))
    return Layer(
        id=ldef["id"], type=LayerType(ldef["type"]),
        resource=ldef.get("resource", ""),
        anchor=Anchor(ldef.get("anchor", "center_center")),
        position=Position(x=pos.get("x", "50%"), y=pos.get("y", "50%")),
        size=Size(width=sz.get("width"), height=sz.get("height")),
        text=ldef.get("text", ""), text_source=ldef.get("text_source", ""),
        font=ldef.get("font", ""), font_size=ldef.get("font_size", 48),
        color=ldef.get("color", "#FFFFFF"),
        stroke_color=ldef.get("stroke_color", ""),
        stroke_width=ldef.get("stroke_width", 0),
        max_width=ldef.get("max_width", 900),
        line_spacing=ldef.get("line_spacing", 0),
        opacity=ldef.get("opacity", 1.0),
        z_index=ldef.get("z_index", 0),
        animations=animations,
        start_time=ldef.get("start_time", 0.0),
        end_time=ldef.get("end_time", 0.0),
    )
