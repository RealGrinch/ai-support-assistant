"""Local multilingual embeddings via FastEmbed (ONNX, no PyTorch)."""

from __future__ import annotations

from pathlib import Path

from support_assistant.exceptions import ProviderError


class FastEmbedProvider:
    def __init__(self, model_name: str, cache_dir: Path | None = None) -> None:
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:  # pragma: no cover - optional at runtime
            raise ProviderError("fastembed is not installed") from exc

        kwargs: dict[str, str] = {}
        if cache_dir is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)
            kwargs["cache_dir"] = str(cache_dir)
        self._model_name = model_name
        self._model = TextEmbedding(model_name=model_name, **kwargs)
        probe = next(iter(self._model.embed(["dimension probe"])))
        self._dimension = len(probe)

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.astype(float).tolist() for vector in self._model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        vector = next(iter(self._model.embed([text])))
        return vector.astype(float).tolist()
