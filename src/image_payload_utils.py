"""Helpers for preparing image payloads for LLM uploads."""

from __future__ import annotations

import base64
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

IMAGE_UPLOAD_LIMIT_BYTES = 5 * 1024 * 1024
SAFE_IMAGE_UPLOAD_BYTES = IMAGE_UPLOAD_LIMIT_BYTES - 256 * 1024

_MIME_BY_EXTENSION = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
}

_MIME_BY_FORMAT = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "WEBP": "image/webp",
    "GIF": "image/gif",
    "BMP": "image/bmp",
}


def guess_mime_type(image_path: str) -> str:
    ext = image_path.lower()
    for suffix, mime_type in _MIME_BY_EXTENSION.items():
        if ext.endswith(suffix):
            return mime_type
    return "image/jpeg"


def image_bytes_to_data_uri(image_bytes: bytes, mime_type: str) -> str:
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{b64}"


def prepare_image_for_upload(
    image_path: str,
    max_bytes: int = IMAGE_UPLOAD_LIMIT_BYTES,
    target_bytes: int = SAFE_IMAGE_UPLOAD_BYTES,
    max_width: int | None = None,
    max_height: int | None = None,
) -> tuple[bytes, str]:
    with open(image_path, "rb") as f:
        raw_bytes = f.read()

    original_mime = guess_mime_type(image_path)
    needs_dimension_check = max_width is not None or max_height is not None
    if len(raw_bytes) <= target_bytes and not needs_dimension_check:
        return raw_bytes, original_mime

    try:
        with Image.open(BytesIO(raw_bytes)) as opened_image:
            original_format = (opened_image.format or "").upper()
            detected_mime = _MIME_BY_FORMAT.get(original_format)
            if detected_mime:
                original_mime = detected_mime
            normalized_image = ImageOps.exif_transpose(opened_image).copy()
    except (UnidentifiedImageError, OSError) as exc:
        if len(raw_bytes) <= max_bytes and not needs_dimension_check:
            return raw_bytes, original_mime
        raise ValueError(
            f"Image could not be inspected or re-encoded for upload: {image_path}"
        ) from exc

    initial_scale = _calculate_dimension_scale(
        normalized_image,
        max_width=max_width,
        max_height=max_height,
    )
    if len(raw_bytes) <= target_bytes and initial_scale >= 0.999:
        return raw_bytes, original_mime

    best_bytes = raw_bytes if initial_scale >= 0.999 else b""
    best_mime = original_mime
    scale = initial_scale

    while True:
        working_image = _resize_image(normalized_image, scale)
        for encoded_bytes, mime_type in _iter_encoded_variants(working_image, original_format):
            if len(encoded_bytes) < len(best_bytes):
                best_bytes = encoded_bytes
                best_mime = mime_type
            if len(encoded_bytes) <= target_bytes:
                return encoded_bytes, mime_type

        if scale <= 0.12:
            break

        current_size = max(len(best_bytes), 1)
        projected_scale = scale * ((target_bytes / current_size) ** 0.5) * 0.95
        next_scale = min(scale * 0.85, projected_scale)
        if next_scale >= scale:
            next_scale = scale * 0.85
        scale = max(next_scale, 0.12)

    if len(best_bytes) <= max_bytes:
        return best_bytes, best_mime

    raise ValueError(
        f"Unable to shrink image under {max_bytes} bytes for upload: {image_path}"
    )


def _resize_image(image: Image.Image, scale: float) -> Image.Image:
    if scale >= 0.999:
        return image.copy()

    width = max(1, int(image.width * scale))
    height = max(1, int(image.height * scale))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def _calculate_dimension_scale(
    image: Image.Image,
    max_width: int | None,
    max_height: int | None,
) -> float:
    scale = 1.0

    if max_width is not None and image.width > max_width:
        scale = min(scale, max_width / image.width)
    if max_height is not None and image.height > max_height:
        scale = min(scale, max_height / image.height)

    return max(scale, 0.01)


def _iter_encoded_variants(
    image: Image.Image,
    original_format: str,
) -> list[tuple[bytes, str]]:
    variants: list[tuple[bytes, str]] = []

    if original_format == "PNG":
        variants.append(_encode_png(image))

    variants.extend(
        _encode_jpeg(image, quality=quality)
        for quality in (95, 90, 85, 80, 75, 70)
    )

    if original_format != "PNG":
        variants.append(_encode_png(image))

    return variants


def _encode_png(image: Image.Image) -> tuple[bytes, str]:
    prepared = _prepare_for_png(image)
    buffer = BytesIO()
    prepared.save(buffer, format="PNG", optimize=True, compress_level=9)
    return buffer.getvalue(), "image/png"


def _encode_jpeg(image: Image.Image, quality: int) -> tuple[bytes, str]:
    prepared = _prepare_for_jpeg(image)
    buffer = BytesIO()
    prepared.save(
        buffer,
        format="JPEG",
        quality=quality,
        optimize=True,
        progressive=True,
    )
    return buffer.getvalue(), "image/jpeg"


def _prepare_for_png(image: Image.Image) -> Image.Image:
    if image.mode == "P" and "transparency" in image.info:
        return image.convert("RGBA")
    if image.mode in {"1", "L", "P", "RGB", "RGBA", "LA"}:
        return image.copy()
    if _has_alpha(image):
        return image.convert("RGBA")
    return image.convert("RGB")


def _prepare_for_jpeg(image: Image.Image) -> Image.Image:
    if _has_alpha(image):
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(background, rgba).convert("RGB")

    if image.mode == "RGB":
        return image.copy()
    return image.convert("RGB")


def _has_alpha(image: Image.Image) -> bool:
    if image.mode in {"RGBA", "LA"}:
        return True
    if image.mode == "P":
        return "transparency" in image.info
    return False
