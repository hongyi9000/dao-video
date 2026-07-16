#!/usr/bin/env python3.11
"""AI Video Engine — Pipeline（唯一入口）

所有调用方（CLI / API / OpenClaw Skill）都通过 Pipeline.run()。

架构:
  RenderRequest → Pipeline.run() → RenderResult
"""
import time
from pathlib import Path
from typing import Callable

from domain.render_request import RenderRequest
from domain.render_result import RenderResult
from domain.render_context import RenderContext

from engine.template_loader import load_template
from engine.variable_loader import load_variables, load_variables_dict
from engine.validator import validate
from engine.layout_engine import build_renderplan
from engine.subtitle_engine import generate_ass

from providers.local import LocalProvider
from renderer.registry import RendererRegistry
from renderer.ffmpeg_renderer import render as ffmpeg_render
class Pipeline:
    """AI Video Engine 主入口。

    设计原则：
    - 接收 RenderRequest，返回 RenderResult
    - 内部使用 RenderContext 贯穿所有模块
    - 不关心调用方是谁（CLI/API/Skill 完全一样）
    """

    def __init__(self):
        self._renderers = RendererRegistry()
        self._renderers.register("ffmpeg", ffmpeg_render)

    def run(
        self,
        request: RenderRequest = None,
        *,
        template: str = "",
        variables: str | dict = None,
        voice: str = "",
        music: str = "",
        output: str = "",
        **kwargs,
    ) -> RenderResult:
        """执行渲染。

        Args:
            request: RenderRequest 对象（优先）
            template: 模板名（request 未提供时使用）
            variables: 变量（request 未提供时使用）
            voice: 配音路径
            music: BGM 路径
            output: 输出路径（覆盖 request 中的默认值）

        Returns:
            RenderResult
        """
        t0 = time.time()

        # ── 构建 RenderRequest ──
        if request is None:
            request = RenderRequest(
                template=template,
                variables=variables or {},
                **{k: v for k, v in kwargs.items() if hasattr(RenderRequest, k)},
            )

        result = RenderResult()
        ctx = RenderContext(request=request)

        try:
            # ── 1. 加载模板 ──
            ctx.info(f"加载模板: {request.template}")
            template_path = _resolve_template_path(request.template)
            ctx.template = load_template(template_path)
            ctx.canvas = ctx.template["canvas"]
            ctx.info(f"  画布: {ctx.canvas.width}x{ctx.canvas.height} @ {ctx.canvas.fps}fps")

            # ── 2. 加载变量 ──
            ctx.info("加载变量")
            if isinstance(request.variables, dict):
                ctx.variables = load_variables_dict(request.variables)
            else:
                ctx.variables = load_variables(request.variables)

            # ── 3. Provider ──
            provider = LocalProvider(request.resource_dir)
            ctx.info(f"资源目录: {provider.base_dir}")

            # ── 4. 校验 ──
            ctx.info("校验")
            validation = validate(ctx, provider)
            result.warnings = [w.message for w in validation.warnings]
            for w in result.warnings:
                ctx.warn(w)
            if not validation.is_valid:
                result.errors = [e.message for e in validation.errors]
                for e in result.errors:
                    ctx.error(e)
                return result

            # ── 5. 音频时长 ──
            if voice and Path(voice).is_file():
                import subprocess
                r = subprocess.run(
                    ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                     "-of", "csv=p=0", voice],
                    capture_output=True, text=True, timeout=30,
                )
                ctx.canvas.duration = float(r.stdout.strip())
                ctx.info(f"音频时长: {ctx.canvas.duration:.1f}s")

            # ── 6. 字幕 ──
            if ctx.variables.get("subtitle"):
                out_base = Path(request.output_dir).expanduser()
                ass_path = out_base / "subtitles" / f"{Path(output or request.template).stem}.ass"
                ctx.info("生成字幕")
                # 从模板配置读取卡拉 OK 开关
                karaoke = ctx.template.get("subtitle", {}).get("karaoke", False)
                generate_ass(ctx, audio_path=voice, output_path=str(ass_path),
                             karaoke=karaoke)

            # ── 7. 布局 → RenderPlan ──
            ctx.info("布局")
            _out_dir = Path(request.output_dir).expanduser() / "videos"
            if output:
                out_path = Path(output)
                if not out_path.is_absolute():
                    out = str(_out_dir / out_path.name)
                else:
                    out = output
            else:
                out = str(_out_dir / f"{request.template}.mp4")
            plan = build_renderplan(
                ctx, provider,
                output_path=out,
                audio_voice_path=voice,
                audio_music_path=music,
            )

            # ── 8. 字幕路径注入 ──
            _ass_stem = Path(output).stem if output else request.template
            ass_path = str(Path(request.output_dir).expanduser() / "subtitles" / f"{_ass_stem}.ass")
            if Path(ass_path).is_file():
                plan.subtitle_path = ass_path

            # ── 9. 渲染 ──
            ctx.info(f"渲染 ({request.renderer})")
            renderer = self._renderers.get(request.renderer)
            video_path = renderer(plan)
            ctx.info(f"输出: {video_path}")

            result.success = True
            result.video_path = video_path
            result.ass_path = plan.subtitle_path
            result.duration = ctx.canvas.duration
            result.elapsed = time.time() - t0
            result.log = ctx.log

        except Exception as e:
            ctx.error(str(e))
            result.errors.append(str(e))

        result.elapsed = time.time() - t0
        return result
def _resolve_template_path(template: str) -> Path:
    if template.endswith(".json"):
        return Path(template)
    p = Path(__file__).resolve().parent / "templates" / f"{template}.json"
    if p.is_file():
        return p
    raise FileNotFoundError(f"模板不存在: {template}")
