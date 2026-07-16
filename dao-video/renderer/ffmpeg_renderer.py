"""FFmpeg Renderer — RenderPlan → MP4 (ffmpeg-full)

使用 ffmpeg-full 的 native 滤镜：drawtext (libfreetype) / ass (libass) / zoompan
"""
import os
import subprocess
from pathlib import Path
 

from domain.renderplan import RenderPlan

FFMPEG = "/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg"
def render(plan: RenderPlan) -> str:
    """RenderPlan → MP4

    V3.3: 支持多背景 + crossfade 过渡。
    """
    canvas = plan.canvas
    has_multi_bg = len(plan.background_paths) > 1

    cmd = [FFMPEG, "-y"]

    # 输入: 背景（单张 or 多张）
    if has_multi_bg:
        # V3.3: 多背景
        for bgp in plan.background_paths:
            cmd += ["-loop", "1", "-i", bgp]
    else:
        bg_path = _find_background(plan)
        if bg_path:
            cmd += ["-loop", "1", "-i", str(bg_path)]

    bg_input_count = len(plan.background_paths) if has_multi_bg else (1 if _find_background(plan) else 0)

    # 输入: 音频
    has_voice = plan.audio_voice and os.path.isfile(plan.audio_voice.path)
    if has_voice:
        cmd += ["-i", plan.audio_voice.path]
    voice_input_idx = bg_input_count

    has_music = plan.audio_music and os.path.isfile(plan.audio_music.path)
    if has_music:
        cmd += ["-i", plan.audio_music.path]
    music_input_idx = voice_input_idx + 1

    # 输入: Logo 等图片 overlay
    image_layers = [l for l in plan.layers if l.type == "image" and l.resource_path and not l.id.startswith("bg_image")]
    for il in image_layers:
        cmd += ["-loop", "1", "-i", il.resource_path]
    overlay_start_idx = music_input_idx + (1 if has_music else 0)

    # 滤镜链
    filters = _build_chain_v33(plan, bg_input_count, image_layers, has_voice, has_music,
                                 voice_input_idx, music_input_idx, overlay_start_idx, has_multi_bg)
    cmd += ["-filter_complex", filters]
    cmd += ["-map", "[vout]"]

    # 音频
    if has_voice and has_music:
        cmd += ["-map", "[aout]"]
    elif has_voice:
        cmd += ["-map", f"{voice_input_idx}:a"]
    elif has_music:
        cmd += ["-map", f"{music_input_idx}:a"]

    # 编码
    cmd += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-r", str(canvas.fps),
        "-c:a", "aac", "-b:a", "128k",
    ]
    if canvas.duration > 0:
        cmd += ["-t", str(canvas.duration)]

    cmd.append(plan.output_path)
    os.makedirs(os.path.dirname(plan.output_path) or ".", exist_ok=True)

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    if os.path.isfile(plan.output_path) and os.path.getsize(plan.output_path) > 0:
        return plan.output_path
    raise RuntimeError(f"FFmpeg 编码失败:\n{result.stderr[-1500:]}")
def _find_background(plan: RenderPlan) -> Path | None:
    for lid in ("bg_image", "background"):
        for l in plan.layers:
            if l.id == lid and l.resource_path:
                p = Path(l.resource_path)
                if p.is_file():
                    return p
    for l in plan.layers:
        if l.type == "image" and l.resource_path:
            p = Path(l.resource_path)
            if p.is_file():
                return p
    return None
def _build_chain_v33(
    plan, bg_count, image_layers, has_voice, has_music,
    voice_idx, music_idx, overlay_start, has_multi_bg,
) -> str:
    """V3.3 滤镜链: 支持多背景 + crossfade"""
    canvas = plan.canvas
    filters: list[str] = []

    # ── 1. 背景处理 ──
    if bg_count == 0:
        # 纯色背景
        color = canvas.bg_color.lstrip("#")
        dur = canvas.duration or 30
        filters.append(
            f"color=c=0x{color}:s={canvas.width}x{canvas.height}:"
            f"d={dur}:r={canvas.fps}[bg0]"
        )
        prev = "bg0"
    elif bg_count == 1:
        # 单背景（兼容旧模式）
        bg_layer = next((l for l in plan.layers if l.id.startswith("bg_image")), None)
        has_ken = bg_layer and bg_layer.animation_type == "ken_burns"
        if has_ken:
            z_min = bg_layer.animation_params.get("zoom_min", 1.0)
            z_max = bg_layer.animation_params.get("zoom_max", 1.08)
            dur = canvas.duration or 30
            frames = int(dur * canvas.fps)
            filters.append(
                f"[0:v]scale={canvas.width + 200}:{canvas.height + 200},"
                f"zoompan=z='{z_min}+({z_max - z_min})*on/{max(frames, 1)}':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d=1:s={canvas.width}x{canvas.height}:fps={canvas.fps}[bg0]"
            )
        else:
            filters.append(
                f"[0:v]scale={canvas.width}:{canvas.height}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={canvas.width}:{canvas.height}:(ow-iw)/2:(oh-ih)/2[bg0]"
            )
        prev = "bg0"
    else:
        # V3.3: 多背景 + 过渡
        dur = canvas.duration or 30
        seg_count = len(plan.background_paths)
        seg_dur = dur / max(seg_count, 1)

        # 每个背景处理为 Ken Burns
        bg_layers = [l for l in plan.layers if l.id.startswith("bg_image")]
        for i in range(seg_count):
            has_ken = i < len(bg_layers) and bg_layers[i].animation_type == "ken_burns"
            if has_ken:
                z_min = bg_layers[i].animation_params.get("zoom_min", 1.0)
                z_max = bg_layers[i].animation_params.get("zoom_max", 1.08)
                frames = int(seg_dur * canvas.fps)
                filters.append(
                    f"[{i}:v]scale={canvas.width + 200}:{canvas.height + 200},"
                    f"zoompan=z='{z_min}+({z_max - z_min})*on/{max(frames, 1)}':"
                    f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                    f"d=1:s={canvas.width}x{canvas.height}:fps={canvas.fps}[seg{i}]"
                )
            else:
                filters.append(
                    f"[{i}:v]scale={canvas.width}:{canvas.height}:"
                    f"force_original_aspect_ratio=decrease,"
                    f"pad={canvas.width}:{canvas.height}:(ow-iw)/2:(oh-ih)/2[seg{i}]"
                )

        # Crossfade 连接
        xfade_dur = 0.5  # default
        prev = "seg0"
        for i in range(1, seg_count):
            # 获取该 segment 的 transition 配置
            trans_type = "none"
            if i < len(bg_layers):
                trans_type = bg_layers[i].transition_type or "none"
                xfade_dur = bg_layers[i].transition_duration or 0.5

            if trans_type == "crossfade" and xfade_dur > 0:
                offset = seg_dur - xfade_dur
                filters.append(
                    f"[{prev}][seg{i}]xfade=transition=fade:duration={xfade_dur}:"
                    f"offset={offset}[xf{i}]"
                )
                prev = f"xf{i}"
            else:
                # 无过渡: 直接 concat
                filters.append(
                    f"[{prev}][seg{i}]concat=n=2:v=1:a=0[cc{i}]"
                )
                prev = f"cc{i}"

        prev_name = prev
        filters.append(f"[{prev_name}]null[bg0]")
        prev = "bg0"

    # ── 2. Logo overlay ──
    for i, il in enumerate(image_layers):
        idx = overlay_start + i
        w = il.width or 120
        filters.append(
            f"[{idx}:v]scale={w}:-1[img{i}];"
            f"[{prev}][img{i}]overlay={il.x}:{il.y}[l{i}]"
        )
        prev = f"l{i}"

    # ── 3. drawtext（跳过来自 subtitle 的文本层）─
    has_ass = plan.subtitle_path and os.path.isfile(plan.subtitle_path)
    for tl in [l for l in plan.layers if l.type == "text" and l.text]:
        if has_ass and getattr(tl.flags, "from_subtitle", False):
            continue
        dt = _build_drawtext(tl, canvas)
        filters.append(f"[{prev}]{dt}[l{len(filters)}]")
        prev = f"l{len(filters) - 1}"

    # ── 4. ASS 字幕 ──
    if has_ass:
        ass_path = str(Path(plan.subtitle_path).resolve())
        fonts_dir = str(Path.home() / "Library" / "Fonts")
        filters.append(
            f"[{prev}]ass=filename='{ass_path}':fontsdir='{fonts_dir}'[l{len(filters)}]"
        )
        prev = f"l{len(filters) - 1}"

    filters.append(f"[{prev}]null[vout]")

    # ── 5. 音频混音 ──
    if has_voice and has_music:
        vv, mv = plan.audio_voice.volume, plan.audio_music.volume
        filters.append(
            f"[{voice_idx}:a]volume={vv}[v];[{music_idx}:a]volume={mv}[m];"
            f"[v][m]amix=inputs=2:duration=shortest[aout]"
        )

    return ";\n".join(filters)


# 保留旧函数名作为兼容别名
    canvas = plan.canvas
    filters = []
    chain = 0

    if has_bg:
        bg_layer = next((l for l in plan.layers if l.id == "bg_image"), None)
        has_ken = bg_layer and bg_layer.animation_type == "ken_burns"
        if has_ken:
            z_min = bg_layer.animation_params.get("zoom_min", 1.0)
            z_max = bg_layer.animation_params.get("zoom_max", 1.08)
            dur = plan.canvas.duration or 30
            frames = int(dur * plan.canvas.fps)
            filters.append(
                f"[0:v]scale={canvas.width + 200}:{canvas.height + 200},"
                f"zoompan=z='{z_min}+({z_max - z_min})*on/{max(frames, 1)}':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d=1:s={canvas.width}x{canvas.height}:fps={plan.canvas.fps}[bg{chain}]"
            )
        else:
            filters.append(
                f"[0:v]scale={canvas.width}:{canvas.height}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={canvas.width}:{canvas.height}:(ow-iw)/2:(oh-ih)/2[bg{chain}]"
            )
        prev = f"bg{chain}"
        chain += 1
    else:
        color = canvas.bg_color.lstrip("#")
        filters.append(
            f"color=c=0x{color}:s={canvas.width}x{canvas.height}:"
            f"d={plan.canvas.duration or 30}:r={plan.canvas.fps}[bg{chain}]"
        )
        prev = f"bg{chain}"
        chain += 1

    # Logo overlay
    img_input_start = 1 + (1 if has_voice else 0) + (1 if has_music else 0)
    for i, il in enumerate(image_layers):
        idx = img_input_start + i
        w = il.width or 120
        filters.append(
            f"[{idx}:v]scale={w}:-1[img{chain}];"
            f"[{prev}][img{chain}]overlay={il.x}:{il.y}[l{chain}]"
        )
        prev = f"l{chain}"
        chain += 1

    # drawtext（只渲染静态文本，ASS 字幕已经处理了 subtitle 来源的文字）
    has_ass = plan.subtitle_path and os.path.isfile(plan.subtitle_path)
    for tl in [l for l in plan.layers if l.type == "text" and l.text]:
        if has_ass and getattr(tl.flags, "from_subtitle", False):
            continue  # ASS 已经渲染了
        dt = _build_drawtext(tl, canvas)
        filters.append(f"[{prev}]{dt}[l{chain}]")
        prev = f"l{chain}"
        chain += 1

    # ASS 字幕（显式指定字体路径，确保 libass 能找到中文字体）
    if plan.subtitle_path and os.path.isfile(plan.subtitle_path):
        ass_path = str(Path(plan.subtitle_path).resolve())
        fonts_dir = str(Path.home() / "Library" / "Fonts")
        filters.append(
            f"[{prev}]ass=filename='{ass_path}':fontsdir='{fonts_dir}'[l{chain}]"
        )
        prev = f"l{chain}"
        chain += 1

    filters.append(f"[{prev}]null[vout]")

    if has_voice and has_music:
        vv, mv = plan.audio_voice.volume, plan.audio_music.volume
        filters.append(
            f"[1:a]volume={vv}[v];[2:a]volume={mv}[m];"
            f"[v][m]amix=inputs=2:duration=shortest[aout]"
        )

    return ";\n".join(filters)
def _build_drawtext(layer, canvas) -> str:
    font_path = _resolve_font(layer.font_path or "Sans")
    text = (layer.text
            .replace("\\", "\\\\").replace(":", "\\:")
            .replace("'", "\\'").replace("%", "\\\\\\%"))
    parts = ["drawtext=", f"text='{text}'"]
    if font_path:
        parts.append(f"fontfile='{font_path}'")
    parts.append(f"fontsize={layer.font_size}")
    parts.append(f"fontcolor={layer.color.lstrip('#')}")
    parts.append("x=(w-text_w)/2" if layer.x == canvas.width // 2 else f"x={layer.x}")
    parts.append(f"y={layer.y}")
    if layer.stroke_width > 0 and layer.stroke_color:
        parts.append(f"bordercolor={layer.stroke_color.lstrip('#')}")
        parts.append(f"borderw={layer.stroke_width}")
    if layer.opacity < 1.0:
        parts.append(f"alpha={layer.opacity}")
    return ":".join(parts)
def _resolve_font(name: str) -> str:
    for ext in [".ttf", ".otf"]:
        p = Path.home() / "Library" / "Fonts" / f"{name}{ext}"
        if p.is_file():
            return str(p)
    return ""
