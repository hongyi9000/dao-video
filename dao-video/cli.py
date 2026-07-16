#!/usr/bin/env python3.11
"""AVE CLI — 命令行入口

渲染视频:
  ave render -t dao_default -v demo.json --voice audio.mp3

口播优化（文案→口语化配音脚本）:
  ave optimize -v demo.json
  ave optimize --text "原始文案内容"

列出资源:
  ave list templates
  ave list renderers
"""
import argparse
import json
import sys
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))


def main():
    parser = argparse.ArgumentParser(
        prog="ave", description="AI Video Engine CLI"
    )
    sub = parser.add_subparsers(dest="command")

    # render
    r = sub.add_parser("render", help="渲染视频")
    r.add_argument("-t", "--template", default="dao_default")
    r.add_argument("-v", "--variables", default="variables/demo.json")
    r.add_argument("--voice", default="")
    r.add_argument("--music", default="")
    r.add_argument("-o", "--output", default="")
    r.add_argument("--renderer", default="ffmpeg")
    r.add_argument("--resource-dir", default="~/xsh-work/素材")
    r.add_argument("--output-dir", default="~/xsh-work/短视频")
    r.add_argument("--debug", action="store_true")

    # optimize
    opt = sub.add_parser("optimize", help="口播优化：原始文案→口语化配音脚本")
    opt.add_argument("-v", "--variables", default="", help="变量 JSON 文件或 subtitle 数组")
    opt.add_argument("--text", default="", help="直接输入文案文本")
    opt.add_argument("--prompt-only", action="store_true", help="只输出 prompt（不调用 API）")
    opt.add_argument("-o", "--output", default="", help="输出优化后的 variables JSON 文件路径")

    # list
    ls = sub.add_parser("list", help="列出可用资源")
    ls.add_argument("what", choices=["templates", "renderers"], default="templates")

    args = parser.parse_args()

    if args.command == "render":
        _cmd_render(args)
    elif args.command == "optimize":
        _cmd_optimize(args)
    elif args.command == "list":
        _cmd_list(args)
    else:
        parser.print_help()


def _cmd_render(args):
    from domain.render_request import RenderRequest
    from pipeline import Pipeline

    # 解析 variables（支持 JSON 字符串或文件路径）
    if args.variables.startswith("{"):
        variables = json.loads(args.variables)
    else:
        variables = args.variables

    request = RenderRequest(
        template=args.template,
        variables=variables,
        resource_dir=args.resource_dir,
        output_dir=args.output_dir,
        renderer=args.renderer,
        debug=args.debug,
    )

    pipe = Pipeline()
    result = pipe.run(request, voice=args.voice, music=args.music, output=args.output)

    if result.success:
        size_mb = Path(result.video_path).stat().st_size / 1024 / 1024 if result.video_path else 0
        print(f"\n✅ {result.video_path}")
        print(f"   {result.duration:.1f}s, {size_mb:.1f}MB, {result.elapsed:.1f}s elapsed")
    else:
        print(f"\n❌ 渲染失败")
        for e in result.errors:
            print(f"   {e}")
        sys.exit(1)


def _cmd_optimize(args):
    """口播优化命令"""
    from engine.oral_optimizer import OralOptimizer, build_optimize_prompt, optimize_copy

    # 加载原文案
    if args.text:
        raw = args.text
    elif args.variables:
        vpath = Path(args.variables)
        if vpath.is_file():
            with open(vpath, encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("subtitle", [])
        elif args.variables.startswith("["):
            raw = json.loads(args.variables)
        else:
            raw = args.variables
    else:
        print("请用 --text 或 -v 提供文案")
        sys.exit(1)

    # 合并 subtitle 数组为文本
    if isinstance(raw, list):
        text_for_prompt = " ".join(raw)
    else:
        text_for_prompt = raw

    if args.prompt_only:
        # 只输出 prompt，供外部 Agent 使用
        prompt = build_optimize_prompt(raw)
        print(prompt)
        return

    # 调用 LLM 自动优化
    print(f"🎙 口播优化中 ({len(text_for_prompt)} 字)...")
    try:
        result = OralOptimizer().optimize_to_variables(raw)
    except RuntimeError as e:
        print(f"❌ {e}")
        print("\n提示：设置 OPENAI_API_KEY 和 OPENAI_API_BASE 环境变量")
        print("或使用 --prompt-only 参数只输出 prompt，手动发给 LLM")
        sys.exit(1)

    segments = result.get("segments", [])
    print(f"✅ 优化完成：{len(segments)} 个短句\n")
    print("━" * 50)

    for seg in segments:
        emotion = seg.get("emotion", "")
        pause_ms = seg.get("pause", 0)
        speed = seg.get("speed", 1.0)
        print(f"  【{emotion}】{seg['text']}  ← {pause_ms}ms  @{speed:.2f}x")

    print("━" * 50)
    print(f"\n配音文本（可直送 TTS）：")
    print("".join(s["text"] for s in segments))

    # 保存
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n💾 已保存: {out_path}")



def _cmd_list(args):
    if args.what == "templates":
        td = _THIS_DIR / "templates"
        if td.is_dir():
            for f in sorted(td.glob("*.json")):
                print(f"  {f.stem}")
    elif args.what == "renderers":
        from renderer.registry import RendererRegistry
        from renderer.ffmpeg_renderer import render
        reg = RendererRegistry()
        reg.register("ffmpeg", render)
        for name in reg.list():
            print(f"  {name}")


if __name__ == "__main__":
    main()
