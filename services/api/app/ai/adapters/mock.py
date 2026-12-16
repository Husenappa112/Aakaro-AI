from app.ai.schemas import ImageInput


class MockAdapter:
    """Development only. Returns FIXED synthetic text that says nothing about the uploaded image."""

    name = "mock"
    model_version = "mock-synthetic-1"
    is_mock = True

    def analyze(self, images: list[ImageInput], prompt: str) -> dict:
        return {
            "image_quality_adequate": True,
            "observations": ["SYNTHETIC EXAMPLE: this text is a placeholder and does not describe your image."],
            "considerations": ["SYNTHETIC EXAMPLE: a clinician would normally examine the area in person."],
            "suspicious_features": False,
            "urgency": "routine",
            "confidence": "low",
            "limitations": ["Development mock output; no real analysis was performed."],
        }
