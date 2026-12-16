from typing import Protocol

from app.ai.schemas import ImageInput


class ProviderAdapter(Protocol):
    name: str
    model_version: str
    is_mock: bool

    def analyze(self, images: list[ImageInput], prompt: str) -> dict:
        """Return a dict matching ProviderFinding. May raise; the orchestrator isolates failures."""
        ...
