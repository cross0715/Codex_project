from __future__ import annotations

import re
from dataclasses import dataclass

from .llm import LLMError, LLMProvider, LLMResult

FILLER_PATTERN = re.compile(r"(嗯+|呃+|痾+|啊+|那個|就是|然後然後|你知道|我跟你講)")


@dataclass(frozen=True)
class PolishOutcome:
    text: str
    used_llm: bool
    backend: str = "fallback"
    error: str | None = None


class TextOptimizer:
    def __init__(self, llm: LLMProvider, language_style: str = "traditional_zh_tw"):
        self.llm = llm
        self.language_style = language_style

    def polish(self, raw_text: str, vocabulary_terms: list[str] | None = None) -> PolishOutcome:
        cleaned = fallback_cleanup(raw_text)
        if not cleaned:
            return PolishOutcome(text="", used_llm=False)

        system_prompt, user_prompt = build_polish_prompt(cleaned, vocabulary_terms or [], self.language_style)
        try:
            result: LLMResult = self.llm.polish(cleaned, system_prompt, user_prompt)
            text = sanitize_llm_output(result.text)
            return PolishOutcome(text=text or cleaned, used_llm=True, backend=f"{result.backend}:{result.model}")
        except LLMError as exc:
            return PolishOutcome(text=cleaned, used_llm=False, error=str(exc))


def build_polish_prompt(raw_text: str, vocabulary_terms: list[str], language_style: str) -> tuple[str, str]:
    style = "台灣繁體中文、自然書面語" if language_style == "traditional_zh_tw" else language_style
    vocab_line = "、".join(vocabulary_terms) if vocabulary_terms else "無"
    system_prompt = (
        "你是離線語音輸入法的文字整理器。只輸出整理後文字，不要解釋。"
        "保留原意，不新增事實，不回答內容問題。"
        "保留專有名詞、英文、數字、檔名、指令、遊戲術語。"
    )
    user_prompt = (
        f"輸出風格：{style}\n"
        f"常用詞彙：{vocab_line}\n"
        "任務：移除口語填充詞，補上標點，整理斷句，讓文字適合直接輸入。\n"
        f"原始語音文字：\n{raw_text}"
    )
    return system_prompt, user_prompt


def fallback_cleanup(text: str) -> str:
    text = text.strip()
    text = FILLER_PATTERN.sub("", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([，。！？,.!?])", r"\1", text)
    text = text.strip(" ，,")
    if text and text[-1] not in "。！？.!?":
        text += "。"
    return text


def sanitize_llm_output(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^整理後文字[:：]\s*", "", text)
    text = text.strip("` \n")
    return text
