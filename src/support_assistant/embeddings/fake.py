"""Deterministic hashing embeddings for tests and offline demos.

No model download and no network. Similar texts share tokens and therefore
land close in cosine space, which is enough to exercise retrieval.
"""

from __future__ import annotations

import hashlib
import itertools
import math
import re

_TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]+", re.UNICODE)


class HashingEmbeddings:
    def __init__(self, dimension: int = 64) -> None:
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self._dimension
        tokens = _TOKEN_RE.findall(text.lower())
        if not tokens:
            vector[0] = 1.0
            return vector
        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:2], "little") % self._dimension
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vector[index] += sign
            # Bigrams keep short queries closer to the matching paragraph.
        for left, right in itertools.pairwise(tokens):
            digest = hashlib.md5(f"{left}_{right}".encode()).digest()
            index = int.from_bytes(digest[:2], "little") % self._dimension
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vector[index] += 0.5 * sign
        return _l2_normalize(vector)


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]
