from offline_voice_ime.llm import LLMError
from offline_voice_ime.optimizer import TextOptimizer, build_polish_prompt, fallback_cleanup, sanitize_llm_output


class FakeLLM:
    def __init__(self, text: str | None = None, error: bool = False):
        self.text = text
        self.error = error

    def polish(self, raw_text, system_prompt, user_prompt):  # noqa: ANN001
        if self.error:
            raise LLMError("timeout")
        return type("Result", (), {"text": self.text, "backend": "fake", "model": "test"})()

    def health(self):
        return "ok"


def test_fallback_cleanup_removes_fillers_and_adds_period():
    assert fallback_cleanup("嗯 那個 我今天要測試 Ollama qwen2.5") == "我今天要測試 Ollama qwen2.5。"


def test_prompt_includes_vocabulary_and_constraints():
    system, user = build_polish_prompt("測試文字", ["艾爾登法環", "qwen2.5"], "traditional_zh_tw")
    assert "不新增事實" in system
    assert "艾爾登法環" in user
    assert "台灣繁體中文" in user


def test_optimizer_uses_llm_when_available():
    optimizer = TextOptimizer(FakeLLM("整理後文字：我要測試 Ollama。"))
    outcome = optimizer.polish("嗯我要測試 Ollama")
    assert outcome.used_llm is True
    assert outcome.text == "我要測試 Ollama。"


def test_optimizer_falls_back_on_llm_error():
    optimizer = TextOptimizer(FakeLLM(error=True))
    outcome = optimizer.polish("那個我要測試")
    assert outcome.used_llm is False
    assert outcome.text == "我要測試。"
    assert outcome.error == "timeout"


def test_sanitize_llm_output_strips_label_and_ticks():
    assert sanitize_llm_output("`整理後文字：你好。`") == "你好。"
