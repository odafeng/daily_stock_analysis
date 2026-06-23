# -*- coding: utf-8 -*-
"""Simplified -> Traditional Chinese (Taiwan) conversion for report output.

The analysis pipeline and hardcoded labels are authored in Simplified Chinese.
To support a Traditional Chinese (``zh-Hant``) report language we convert text at
the output boundary with OpenCC ``s2twp`` (Taiwan standard, with idiom/phrase
localisation, e.g. 软件→軟體, 信息→資訊). Conversion happens only when the report
language is Traditional; stored ``raw_result`` stays Simplified (canonical) so the
existing decision/backtest/dedup logic is unaffected.

The dependency is imported lazily and failures degrade gracefully (the original
text is returned) so a missing ``opencc`` install never breaks report output.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)

_CONVERTER = None
_CONVERTER_FAILED = False


def _get_converter():
    """Return a cached OpenCC s2twp converter, or None if unavailable."""
    global _CONVERTER, _CONVERTER_FAILED
    if _CONVERTER is not None or _CONVERTER_FAILED:
        return _CONVERTER
    try:
        import opencc  # lazy: only needed for Traditional output

        _CONVERTER = opencc.OpenCC("s2twp")
    except Exception as exc:  # pragma: no cover - depends on environment
        _CONVERTER_FAILED = True
        logger.warning(
            "opencc unavailable; Traditional Chinese conversion disabled (%s). "
            "Install with: pip install opencc",
            exc,
        )
        _CONVERTER = None
    return _CONVERTER


@lru_cache(maxsize=8192)
def to_traditional(text: str) -> str:
    """Convert a Simplified Chinese string to Traditional (Taiwan).

    Non-Chinese text (English, numbers, symbols) passes through unchanged, and
    conversion is near-idempotent on already-Traditional text, so callers may
    apply this without strict guards. Returns the input unchanged when OpenCC is
    unavailable or on any conversion error.
    """
    if not text or not isinstance(text, str):
        return text
    converter = _get_converter()
    if converter is None:
        return text
    try:
        return converter.convert(text)
    except Exception:  # pragma: no cover - defensive
        return text


def is_traditional_output_configured() -> bool:
    """Return True when the effective REPORT_LANGUAGE is Traditional Chinese."""
    try:
        from src.config import get_config
        from src.report_language import (
            normalize_report_language,
            TRADITIONAL_REPORT_LANGUAGE,
        )

        effective = normalize_report_language(
            getattr(get_config(), "report_language", "zh")
        )
        return effective == TRADITIONAL_REPORT_LANGUAGE
    except Exception:  # pragma: no cover - defensive
        return False


def traditionalize_output(value: Any) -> Any:
    """Convert text/payload to Traditional only when REPORT_LANGUAGE=zh-Hant.

    Shared output-boundary helper for surfaces that emit stored (Simplified)
    report content directly — API responses, Markdown reports, bot replies.
    """
    if not is_traditional_output_configured():
        return value
    if isinstance(value, str):
        return to_traditional(value)
    return traditionalize_obj(value)


def traditionalize_obj(obj: Any) -> Any:
    """Recursively convert all string values in a dict/list/str to Traditional.

    Dict keys are left untouched (they are canonical field identifiers). Used to
    convert free-text report payloads (e.g. the dashboard dict) at the API
    output boundary without mutating the stored Simplified record.
    """
    if isinstance(obj, str):
        return to_traditional(obj)
    if isinstance(obj, dict):
        return {key: traditionalize_obj(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [traditionalize_obj(item) for item in obj]
    if isinstance(obj, tuple):
        return tuple(traditionalize_obj(item) for item in obj)
    return obj
