"""Image Provider — AI 图片生成抽象层 (V3.3 skeleton)

设计原则：
- 定义统一接口，不实现具体引擎
- 未来接入 GPT-image-2 / ComfyUI / Kling / SDXL 时，继承此基类
- 当前默认实现：返回本地素材路径（fallback）
"""


class ImageProvider:
    """图片生成器基类。

    子类实现 generate()，返回图片路径。

    用法:
        provider = ComfyUIProvider(api_url="http://localhost:8188")
        path = provider.generate(prompt="道士站在山雾中", style="水墨")
    """

    def generate(
        self,
        prompt: str,
        style: str = "ink",
        width: int = 1080,
        height: int = 1920,
        negative: str = "",
    ) -> str:
        """生成图片。

        Args:
            prompt: 正向提示词
            style: 风格 (ink / photo / minimalist)
            width: 宽度
            height: 高度
            negative: 负向提示词

        Returns:
            生成的图片路径

        Raises:
            NotImplementedError: 子类必须实现
        """
        raise NotImplementedError(
            "ImageProvider is abstract. Use a concrete provider:\n"
            "  - GPTImageProvider(api_key=...)\n"
            "  - ComfyUIProvider(api_url=...)\n"
            "  - KlingProvider(api_key=...)"
        )

    def generate_batch(
        self,
        prompts: list[dict],
        style: str = "ink",
    ) -> list[str]:
        """批量生成。

        Args:
            prompts: [{"segment": 0, "prompt": "...", "style": "..."}]
            style: 默认风格

        Returns:
            每张图片的路径列表
        """
        results = []
        for p in prompts:
            path = self.generate(
                prompt=p.get("prompt", ""),
                style=p.get("style", style),
            )
            results.append(path)
        return results


class LocalFallbackProvider(ImageProvider):
    """本地素材兜底——不生成，直接用已有图片。

    用于还没有 API key 的阶段，保持 pipeline 可运行。
    """

    def __init__(self, image_dir: str = ""):
        import os
        self.image_dir = image_dir or os.path.expanduser(
            "~/xsh-work/共享/图片"
        )

    def generate(
        self,
        prompt: str = "",
        style: str = "",
        width: int = 0,
        height: int = 0,
        negative: str = "",
    ) -> str:
        import os
        # 返回第一张可用图片
        for f in os.listdir(self.image_dir):
            if f.endswith((".png", ".jpg", ".jpeg", ".webp")):
                path = os.path.join(self.image_dir, f)
                if os.path.isfile(path):
                    return path
        return ""


# ── 未来实现示例（注释）──

"""
class GPTImageProvider(ImageProvider):
    def __init__(self, api_key: str, api_base: str = ""):
        self.api_key = api_key
        self.api_base = api_base or "https://api.openai.com"

    def generate(self, prompt, style="ink", **kwargs):
        # POST /v1/images/generations
        pass

class ComfyUIProvider(ImageProvider):
    def __init__(self, api_url: str):
        self.api_url = api_url

    def generate(self, prompt, style="ink", **kwargs):
        # POST /api/prompt
        pass

class KlingProvider(ImageProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key

    def generate(self, prompt, style="ink", **kwargs):
        # Kling API
        pass
"""
