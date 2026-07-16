"""口语优化引擎 — 原始文案 → 结构化配音脚本

支持两种模式：
1. Prompt 模式：生成 LLM prompt，由外部 Agent 调用
2. 直调模式：通过 OpenAI 兼容 API 自动优化
"""
import json
import os
import re
from pathlib import Path


class OralOptimizer:
    """口播优化器。

    职责：
    - 接收原始文案（一段文字或 subtitle 数组）
    - 生成优化 prompt
    - （可选）调用 LLM 自动优化
    - 输出结构化配音脚本 JSON
    """

    def __init__(self, api_key: str = "", api_base: str = "", model: str = ""):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.api_base = api_base or os.environ.get("OPENAI_API_BASE", "")
        self.model = model or "gpt-4o-mini"

    def build_prompt(self, raw_text: str | list[str]) -> str:
        """构建优化 prompt（供外部 Agent 使用）。"""
        if isinstance(raw_text, list):
            text = " ".join(raw_text)
        else:
            text = raw_text

        prompt_path = Path(__file__).resolve().parent.parent / "agents" / "oral_optimizer.md"
        if prompt_path.is_file():
            template = prompt_path.read_text(encoding="utf-8")
        else:
            template = _DEFAULT_PROMPT

        return template.replace("{subtitle_text}", text.strip())

    def optimize(self, raw_text: str | list[str]) -> dict:
        """调用 LLM 自动优化（需要 API key）。"""
        prompt = self.build_prompt(raw_text)

        if not self.api_key:
            raise RuntimeError("未设置 API key。请设置 OPENAI_API_KEY 环境变量。")

        import urllib.request

        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 4096,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{self.api_base.rstrip('/')}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )

        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        content = data["choices"][0]["message"]["content"]
        segments = _parse_json_response(content)

        return {
            "segments": segments,
            "raw": raw_text if isinstance(raw_text, str) else " ".join(raw_text),
            "optimized_text": "".join(s["text"] for s in segments),
        }

    def optimize_to_variables(
        self, raw_text: str | list[str], title: str = ""
    ) -> dict:
        """优化并直接输出 AVE variables 格式。"""
        result = self.optimize(raw_text)
        segments = result["segments"]

        subtitle = []
        for seg in segments:
            text = seg.get("text", "")
            emotion = seg.get("emotion", "")
            if emotion:
                subtitle.append(f"【{emotion}】{text}")
            else:
                subtitle.append(text)

        return {
            "title": title,
            "subtitle": subtitle,
            "subtitle_raw": [s["text"] for s in segments],
            "segments": segments,
            "background": "图片/1.png",
            "logo": "logo.png",
        }


def _parse_json_response(content: str) -> list[dict]:
    """从 LLM 回复中提取 JSON 数组。"""
    try:
        data = json.loads(content)
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "segments" in data:
            return data["segments"]
    except json.JSONDecodeError:
        pass

    m = re.search(r'```(?:json)?\s*(\[[\s\S]*?\])\s*```', content)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass

    m = re.search(r'\[[\s\S]*\]', content)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass

    return []


_DEFAULT_PROMPT = """你是一个专注于内容口语化改编的专业编导。

将以下书面文案，改编为适合口播的自然语句，输出 JSON 数组。

规则：
1. 长句拆短：每个短语 4-8 字
2. 句号收尾，制造停顿感
3. 每句标注 emotion（平静/疑问/温柔/坚定/感叹/轻松/沉稳/共鸣/反问/劝慰）
4. 每句标注 pause（毫秒，300-1200）
5. 每句标注 speed（0.80-1.10）

输出格式：
[{"text":"短句","emotion":"平静","pause":600,"speed":0.90,"stress":"重读词"}]

文案：
{subtitle_text}"""


def optimize_copy(raw_text: str | list[str]) -> dict:
    """一行优化（需要 API key）。"""
    return OralOptimizer().optimize_to_variables(raw_text)


def build_optimize_prompt(raw_text: str | list[str]) -> str:
    """一行生成 prompt。"""
    return OralOptimizer().build_prompt(raw_text)
