import pytest

from app.core.errors import AppError
from app.services.images import validate_image
from tests.helpers import jpeg, png, poor_jpeg


def test_valid_jpeg_and_png():
    for data, ctype in ((jpeg(), "image/jpeg"), (png(), "image/png")):
        v = validate_image(data)
        assert v.content_type == ctype
        assert v.quality_status == "ok"
        assert (v.width, v.height) == (640, 640)


def test_rejects_non_image_by_content_not_name():
    with pytest.raises(AppError) as e:
        validate_image(b"MZ this is an executable pretending to be a photo")
    assert e.value.status_code == 415


def test_rejects_truncated_image():
    with pytest.raises(AppError) as e:
        validate_image(jpeg()[:200])
    assert e.value.status_code == 422


def test_small_flat_image_flagged_poor():
    v = validate_image(poor_jpeg())
    assert v.quality_status == "poor"
    assert v.quality_notes
