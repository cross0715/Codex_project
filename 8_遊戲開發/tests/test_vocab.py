from offline_voice_ime.config import VocabularyConfig
from offline_voice_ime.vocab import VocabularyStore, extract_terms


def test_extract_terms_keeps_chinese_and_technical_terms():
    terms = extract_terms("我要測試 qwen2.5:7b 和 EldenRing 的設定檔 config.toml")
    assert "qwen2.5:7b" in terms
    assert "EldenRing" in terms
    assert "設定檔" in terms


def test_vocabulary_store_records_and_ranks_terms(tmp_path):
    store = VocabularyStore(VocabularyConfig(database_path=tmp_path / "vocab.sqlite3"))
    store.record_text("艾爾登法環 qwen2.5 艾爾登法環")
    store.record_text("艾爾登法環 Ollama")
    top = store.top_terms(3)
    assert top[0] == "艾爾登法環"
    assert "qwen2.5" in top
