"""
Provider detection and default model helpers.

The project started with Gemini-specific naming, but some flows now also work
through OpenAI-compatible providers such as ModelScope.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse


OFFICIAL_DEFAULT_TEXT_MODEL = "gemini-3.1-pro-preview"
OPENAI_COMPAT_DEFAULT_TEXT_MODEL = "gpt-4o"
MODELSCOPE_DEFAULT_TEXT_MODEL = "moonshotai/Kimi-K2.5"

OFFICIAL_DEFAULT_IMAGE_EDIT_MODEL = "gemini-3.1-flash-image-preview"
OPENAI_COMPAT_DEFAULT_IMAGE_EDIT_MODEL = "gemini-3.1-flash-image-preview"
MODELSCOPE_DEFAULT_IMAGE_EDIT_MODEL = "FireRedTeam/FireRed-Image-Edit-1.1"


def normalize_base_url(base_url: str | None = None) -> str:
    """
    Return a normalized base URL from the explicit value or environment.
    """
    if base_url is None:
        base_url = os.getenv("GEMINI_BASE_URL", "")
    return str(base_url or "").strip().rstrip("/")


def detect_provider(base_url: str | None = None) -> str:
    """
    Detect the backend provider for the current configuration.

    Returns one of:
      - "gemini_native": Google Gemini native SDK
      - "modelscope": ModelScope OpenAI-compatible inference
      - "openai_compat": other OpenAI-compatible proxy
    """
    normalized = normalize_base_url(base_url)
    if not normalized:
        return "gemini_native"

    host = urlparse(normalized).netloc.lower()
    if "modelscope.cn" in host:
        return "modelscope"
    return "openai_compat"


def is_modelscope_base_url(base_url: str | None = None) -> bool:
    return detect_provider(base_url) == "modelscope"


def get_provider_label(base_url: str | None = None) -> str:
    provider = detect_provider(base_url)
    if provider == "gemini_native":
        return "Google Gemini"
    if provider == "modelscope":
        return "ModelScope"
    return "OpenAI-compatible proxy"


def resolve_default_text_model(base_url: str | None = None) -> str:
    override = os.getenv("TEXT_ANALYSIS_MODEL_DEFAULT", "").strip()
    if override:
        return override

    provider = detect_provider(base_url)
    if provider == "gemini_native":
        return OFFICIAL_DEFAULT_TEXT_MODEL
    if provider == "modelscope":
        return MODELSCOPE_DEFAULT_TEXT_MODEL
    return OPENAI_COMPAT_DEFAULT_TEXT_MODEL


def resolve_default_image_edit_model(base_url: str | None = None) -> str:
    override = os.getenv("IMAGE_EDIT_MODEL_DEFAULT", "").strip()
    if override:
        return override

    provider = detect_provider(base_url)
    if provider == "modelscope":
        return MODELSCOPE_DEFAULT_IMAGE_EDIT_MODEL
    if provider == "gemini_native":
        return OFFICIAL_DEFAULT_IMAGE_EDIT_MODEL
    return OPENAI_COMPAT_DEFAULT_IMAGE_EDIT_MODEL
