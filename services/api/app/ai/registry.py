from app.ai.adapters.base import ProviderAdapter
from app.ai.adapters.mock import MockAdapter
from app.core.config import get_settings


def get_adapters() -> list[ProviderAdapter]:
    """mock mode -> the labelled mock adapter. live mode -> real adapters, none of which exist yet:
    Gemini/OpenAI/Claude adapters must be written, configured and approved (data governance) first."""
    if get_settings().ai_mode == "mock":
        return [MockAdapter()]
    return []
