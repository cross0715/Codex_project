from __future__ import annotations

import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .config import VocabularyConfig

TERM_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_.:+#-]{1,}|[\u4e00-\u9fff]{2,8}")


@dataclass(frozen=True)
class VocabularyTerm:
    term: str
    frequency: int
    last_used_at: str


class VocabularyStore:
    def __init__(self, config: VocabularyConfig):
        self.path = config.database_path
        self.min_term_length = config.min_term_length
        self.max_terms_per_output = config.max_terms_per_output
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def record_text(self, text: str, source: str = "output") -> list[str]:
        terms = extract_terms(text, self.min_term_length)
        if not terms:
            return []
        now = datetime.now(UTC).isoformat(timespec="seconds")
        counts = Counter(terms).most_common(self.max_terms_per_output)
        with sqlite3.connect(self.path) as conn:
            conn.executemany(
                """
                INSERT INTO terms(term, frequency, last_used_at, source)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(term) DO UPDATE SET
                    frequency = frequency + excluded.frequency,
                    last_used_at = excluded.last_used_at,
                    source = excluded.source
                """,
                [(term, count, now, source) for term, count in counts],
            )
        return [term for term, _ in counts]

    def top_terms(self, limit: int = 40) -> list[str]:
        with sqlite3.connect(self.path) as conn:
            rows = conn.execute(
                """
                SELECT term FROM terms
                ORDER BY frequency DESC, last_used_at DESC, length(term) DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [row[0] for row in rows]

    def _init_db(self) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS terms (
                    term TEXT PRIMARY KEY,
                    frequency INTEGER NOT NULL DEFAULT 0,
                    last_used_at TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'output'
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_terms_rank ON terms(frequency DESC, last_used_at DESC)")


def extract_terms(text: str, min_length: int = 2) -> list[str]:
    terms: list[str] = []
    for match in TERM_PATTERN.finditer(text):
        term = match.group(0).strip()
        if len(term) >= min_length and not term.isdigit():
            terms.append(term)
    return terms
