"""Validator — 渲染前校验（接收 RenderContext）"""
from dataclasses import dataclass, field

from domain.render_context import RenderContext
from providers.base import ResourceProvider


@dataclass
class ValidationError:
    level: str = ""
    category: str = ""
    message: str = ""
    detail: str = ""


@dataclass
class ValidationResult:
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def error(self, category: str, message: str, detail: str = ""):
        self.errors.append(ValidationError("error", category, message, detail))

    def warning(self, category: str, message: str, detail: str = ""):
        self.warnings.append(ValidationError("warning", category, message, detail))


def validate(ctx: RenderContext, provider: ResourceProvider) -> ValidationResult:
    """在渲染前校验模板、变量、资源。"""
    result = ValidationResult()
    _validate_template(result, ctx)
    _validate_variables(result, ctx)
    _validate_layers(result, ctx)
    _validate_resources(result, ctx, provider)
    return result


def _validate_template(result: ValidationResult, ctx: RenderContext):
    layers = ctx.template.get("layers", [])
    if not layers:
        result.error("template", "模板没有定义任何图层")
    canvas = ctx.template.get("canvas")
    if canvas and (canvas.width <= 0 or canvas.height <= 0):
        result.error("template", "画布尺寸无效")


def _validate_variables(result: ValidationResult, ctx: RenderContext):
    required = set()
    for l in ctx.template.get("layers", []):
        if l.text_source:
            required.add(l.text_source)
        if l.resource and l.resource not in ctx.template.get("resources", {}):
            required.add(l.resource)
    for v in required:
        if v not in ctx.variables:
            result.warning("variable", f"变量 '{v}' 未提供")


def _validate_layers(result: ValidationResult, ctx: RenderContext):
    canvas = ctx.template.get("canvas")
    if not canvas:
        return
    for l in ctx.template.get("layers", []):
        if isinstance(l.position.x, (int, float)):
            if l.position.x < 0 or l.position.x > canvas.width:
                result.warning("layer", f"图层 '{l.id}' x 越界")


def _validate_resources(result: ValidationResult, ctx: RenderContext, provider: ResourceProvider):
    for rid, res in ctx.template.get("resources", {}).items():
        if not provider.exists(rid, {"path": res.path}):
            result.error("resource", f"资源 '{rid}' 不存在", f"路径: {res.path}")
