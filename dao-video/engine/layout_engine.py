"""Layout Engine — Template + Variables → RenderPlan

接收 RenderContext，读取 ctx.template + ctx.variables，
输出 ctx.render_plan（全部绝对坐标）。
"""
from typing import Any

from domain.canvas import Canvas
from domain.layer import Layer, Anchor
from domain.renderplan import RenderPlan, RenderedLayer, RenderedLayerFlags, AudioTrack
from domain.render_context import RenderContext
from providers.base import ResourceProvider


def build_renderplan(
    ctx: RenderContext,
    provider: ResourceProvider,
    output_path: str = "",
    audio_voice_path: str = "",
    audio_music_path: str = "",
) -> RenderPlan:
    """核心入口：编译 RenderPlan。结果写入 ctx.render_plan。"""
    canvas = ctx.template["canvas"]
    layers = ctx.template["layers"]
    resources_def = ctx.template.get("resources", {})

    plan = RenderPlan(canvas=canvas, output_path=output_path)

    audio_cfg = ctx.template.get("audio", {})
    if audio_voice_path:
        plan.audio_voice = AudioTrack(path=audio_voice_path, volume=audio_cfg.get("voice", {}).get("volume", 1.0))
    if audio_music_path:
        plan.audio_music = AudioTrack(path=audio_music_path, volume=audio_cfg.get("music", {}).get("volume", 0.15))

    for layer in layers:
        if layer.id == "bg_image":
            bg_layers = _build_background_layers(layer, ctx, provider)
            for bg in bg_layers:
                plan.layers.append(bg)
                if bg.resource_path:
                    plan.background_paths.append(bg.resource_path)
        else:
            rl = _resolve_layer(layer, ctx.variables, resources_def, provider, canvas)
            if rl:
                plan.layers.append(rl)

    plan.layers.sort(key=lambda l: l.z_index)
    ctx.render_plan = plan
    ctx.info(f"Layout: {len(plan.layers)} 图层")
    return plan


def _build_background_layers(
    layer: Layer, ctx: "RenderContext", provider: "ResourceProvider",
) -> list:
    """V3.3: 根据 segments 构建逐段背景图层。

    如果 variables.segments 里有 background 字段，每个 segment 生成独立背景。
    否则回退到全局背景。
    """
    segments = ctx.variables.get("segments", [])
    canvas = ctx.template["canvas"]
    resources_def = ctx.template.get("resources", {})

    # 回退：无 segments 或 segments 无 background
    if not segments or not any(s.get("background") for s in segments):
        rl = _resolve_layer(layer, ctx.variables, resources_def, provider, canvas)
        return [rl] if rl else []

    # 逐段背景
    result = []
    for i, seg in enumerate(segments):
        bg_path = seg.get("background", "")
        if not bg_path:
            # 用全局背景兜底
            bg_path = ctx.variables.get("background", "")

        # 解析背景图片路径
        resource_path = ""
        if bg_path:
            # 优先尝试直接解析路径（相对于 resource_dir）
            candidate = provider.base_dir / bg_path
            if candidate.is_file():
                resource_path = str(candidate)
            else:
                # 回退到 provider.get 查找
                fp = provider.get("", {"path": bg_path})
                if fp:
                    resource_path = str(fp)

        abs_x, abs_y = _resolve_anchor_position(layer, canvas)
        abs_w, abs_h = _resolve_size(layer, canvas)

        anim_type = ""
        anim_params = {}
        if layer.animations:
            anim = layer.animations[0]
            anim_type = anim.type.value
            anim_params = dict(anim.params)

        transition_type = ""
        transition_dur = 0.5
        trans = seg.get("transition")
        if trans and isinstance(trans, dict):
            transition_type = trans.get("type", "")
            transition_dur = trans.get("duration", 0.5)

        rl = RenderedLayer(
            id=f"{layer.id}_{i}",
            type=layer.type.value,
            x=abs_x, y=abs_y, width=abs_w, height=abs_h,
            resource_path=resource_path,
            z_index=layer.z_index,
            opacity=layer.opacity,
            animation_type=anim_type,
            animation_params=anim_params,
            start_time=layer.start_time,
            end_time=layer.end_time,
            transition_type=transition_type,
            transition_duration=transition_dur,
            segment_index=i,
        )
        result.append(rl)

    return result


def _resolve_layer(
    layer: Layer, variables: dict, resources_def: dict,
    provider: ResourceProvider, canvas: Canvas,
) -> RenderedLayer | None:
    text = layer.text
    if layer.text_source:
        text = variables.get(layer.text_source, layer.text)
        if isinstance(text, list):
            text = " ".join(text)

    resource_path = ""
    if layer.resource:
        res_def = resources_def.get(layer.resource)
        if res_def:
            override = variables.get(layer.resource)
            if override:
                res_def = {"path": override}
            else:
                res_def = {"path": res_def.path}
        fp = provider.get(layer.resource, res_def)
        if fp:
            resource_path = str(fp)

    abs_x, abs_y = _resolve_anchor_position(layer, canvas)
    abs_w, abs_h = _resolve_size(layer, canvas)

    anim_type = ""
    anim_params: dict = {}
    if layer.animations:
        anim = layer.animations[0]
        anim_type = anim.type.value
        anim_params = dict(anim.params)

    from_sub = layer.text_source == "subtitle"

    return RenderedLayer(
        id=layer.id, type=layer.type.value,
        x=abs_x, y=abs_y, width=abs_w, height=abs_h,
        resource_path=resource_path,
        text=text, font_path=layer.font, font_size=layer.font_size,
        color=layer.color,
        stroke_color=layer.stroke_color, stroke_width=layer.stroke_width,
        max_width=layer.max_width,
        flags=RenderedLayerFlags(from_subtitle=from_sub),
        opacity=layer.opacity, z_index=layer.z_index,
        start_time=layer.start_time, end_time=layer.end_time,
        animation_type=anim_type, animation_params=anim_params,
    )


def _resolve_anchor_position(layer: Layer, canvas: Canvas) -> tuple[int, int]:
    pos = layer.position
    if isinstance(pos.x, str):
        x_raw = canvas.width // 2 if pos.x == "center" else int(canvas.width * float(pos.x.rstrip("%")) / 100) if pos.x.endswith("%") else 0
    else:
        x_raw = int(pos.x)
    if isinstance(pos.y, str):
        y_raw = canvas.height // 2 if pos.y == "center" else int(canvas.height * float(pos.y.rstrip("%")) / 100) if pos.y.endswith("%") else 0
    else:
        y_raw = int(pos.y)
    return x_raw, y_raw


def _resolve_size(layer: Layer, canvas: Canvas) -> tuple[int, int]:
    sz = layer.size
    w = int(canvas.width * float(sz.width.rstrip("%")) / 100) if isinstance(sz.width, str) and sz.width.endswith("%") else int(sz.width) if sz.width is not None else 0
    h = int(canvas.height * float(sz.height.rstrip("%")) / 100) if isinstance(sz.height, str) and sz.height.endswith("%") else int(sz.height) if sz.height is not None else 0
    return w, h
