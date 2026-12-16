import io

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def jpeg(size=(640, 640)) -> bytes:
    """Noisy (so it passes the sharpness heuristic) and different on every call."""
    buf = io.BytesIO()
    Image.effect_noise(size, 64).save(buf, "JPEG")
    return buf.getvalue()


def png(size=(640, 640)) -> bytes:
    buf = io.BytesIO()
    Image.effect_noise(size, 64).save(buf, "PNG")
    return buf.getvalue()


def poor_jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("L", (100, 100), 128).save(buf, "JPEG")
    return buf.getvalue()


def new_client() -> TestClient:
    return TestClient(app, headers={"x-requested-with": "aakaro-web"})


def signup(client: TestClient, email="ana@example.com", consent=True) -> None:
    client.post("/auth/register", json={"email": email, "password": "correct-horse-1", "full_name": "Test User"})
    if consent:
        for purpose in ("image_processing", "specialist_review"):
            client.post("/consent", json={"purpose": purpose})


def upload(client, case_id, data, name="a.jpg", modality="oral_photo", ctype="image/jpeg"):
    return client.post(f"/cases/{case_id}/images", files={"file": (name, data, ctype)}, data={"modality": modality})
