"""Upload validation and heuristic quality checks.

Quality thresholds below are rough, UNCALIBRATED heuristics (not clinically validated). They only
decide whether an image is worth sending for analysis; they never say anything about health."""
import io
from dataclasses import dataclass

from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

from app.core.config import get_settings
from app.core.errors import AppError

_SIGNATURES = {
    "image/jpeg": (b"\xff\xd8\xff", "jpg"),
    "image/png": (b"\x89PNG\r\n\x1a\n", "png"),
}
MIN_EDGE_VARIANCE = 8.0   # below this the image is probably blurry or flat
MIN_MEAN, MAX_MEAN = 15.0, 240.0  # extremely dark / blown-out


@dataclass
class ValidatedImage:
    content_type: str
    ext: str
    width: int
    height: int
    image_format: str
    has_exif: bool
    quality_status: str  # 'ok' | 'poor'
    quality_score: float
    quality_notes: str | None


def sniff(data: bytes) -> tuple[str, str] | None:
    for ctype, (magic, ext) in _SIGNATURES.items():
        if data.startswith(magic):
            return ctype, ext
    return None


def validate_image(data: bytes) -> ValidatedImage:
    s = get_settings()
    kind = sniff(data)
    if kind is None or kind[0] not in s.allowed_types:
        raise AppError("unsupported_type", "Only JPG and PNG images are supported.", 415)
    ctype, ext = kind
    try:
        with Image.open(io.BytesIO(data)) as im:
            w, h = im.size
            if w * h > s.max_image_pixels:
                raise AppError("image_too_large", "This image has too many pixels.", 422)
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            fmt = im.format or ext.upper()
            has_exif = bool(im.getexif())
            gray = im.convert("L")
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise AppError("invalid_image", "The file could not be read as an image.", 422)

    notes: list[str] = []
    if min(w, h) < s.min_image_side_px:
        notes.append(f"Resolution is low (shortest side under {s.min_image_side_px}px).")
    small = gray.copy()
    small.thumbnail((1024, 1024))
    mean = ImageStat.Stat(small).mean[0]
    if mean < MIN_MEAN:
        notes.append("The image is very dark.")
    elif mean > MAX_MEAN:
        notes.append("The image is very bright or washed out.")
    edge_var = ImageStat.Stat(small.filter(ImageFilter.FIND_EDGES)).var[0]
    if edge_var < MIN_EDGE_VARIANCE:
        notes.append("The image looks blurry or has very little detail.")
    return ValidatedImage(
        content_type=ctype, ext=ext, width=w, height=h, image_format=fmt, has_exif=has_exif,
        quality_status="poor" if notes else "ok", quality_score=round(edge_var, 2),
        quality_notes=" ".join(notes) or None,
    )
