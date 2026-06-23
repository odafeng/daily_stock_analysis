# -*- coding: utf-8 -*-
"""Tests for Traditional Chinese (zh-Hant) report output support."""

from src import report_language as rl
from src.services.traditional_chinese import (
    to_traditional,
    traditionalize_obj,
    traditionalize_output,
    is_traditional_output_configured,
)


def test_to_traditional_converts_with_taiwan_phrases() -> None:
    assert to_traditional("决策仪表盘") == "決策儀表盤"
    # s2twp applies Taiwan vocabulary, not just glyph conversion.
    assert to_traditional("软件") == "軟體"
    assert to_traditional("信息") == "資訊"
    # English / numbers pass through unchanged.
    assert to_traditional("AAPL 2330.TW +1.5%") == "AAPL 2330.TW +1.5%"


def test_normalize_zh_hant_and_aliases() -> None:
    assert rl.normalize_report_language("zh-Hant") == "zh-Hant"
    assert rl.normalize_report_language("zh-tw") == "zh-Hant"
    assert rl.normalize_report_language("zh_hant") == "zh-Hant"
    assert rl.normalize_report_language("traditional") == "zh-Hant"
    # Existing values unchanged.
    assert rl.normalize_report_language("zh") == "zh"
    assert rl.normalize_report_language("en") == "en"
    assert rl.is_supported_report_language_value("zh-Hant") is True


def test_generation_language_collapses_traditional_to_zh() -> None:
    # Content is generated in Simplified; Traditional is an output-layer concern.
    assert rl.normalize_generation_language("zh-Hant") == "zh"
    assert rl.normalize_generation_language("zh-tw") == "zh"
    assert rl.normalize_generation_language("zh") == "zh"
    assert rl.normalize_generation_language("en") == "en"


def test_report_labels_traditional_and_simplified_unaffected() -> None:
    hant = rl.get_report_labels("zh-Hant")
    assert hant["dashboard_title"] == "決策儀表盤"
    assert hant["buy_label"] == "買入"
    assert hant["risk_alerts_label"] == "風險警報"
    # Simplified labels remain Simplified (no regression).
    zh = rl.get_report_labels("zh")
    assert zh["dashboard_title"] == "决策仪表盘"
    # English unaffected.
    assert rl.get_report_labels("en")["dashboard_title"] == "Decision Dashboard"


def test_localize_helpers_traditional() -> None:
    assert rl.get_sentiment_label(70, "zh-Hant") == "樂觀"
    assert rl.get_sentiment_label(70, "zh") == "乐观"
    assert rl.get_sentiment_label(70, "en") == "Bullish"
    assert rl.localize_operation_advice("观望", "zh-Hant") == "觀望"
    assert rl.get_placeholder_text("zh-Hant") == "待補充"


def test_traditionalize_obj_recurses_and_keeps_keys() -> None:
    payload = {
        "operation_advice": "观望",
        "nested": {"reason": "缩量回调"},
        "items": ["风险警报", "AAPL"],
        "score": 65,
    }
    out = traditionalize_obj(payload)
    assert out["operation_advice"] == "觀望"
    assert out["nested"]["reason"] == "縮量回調"
    assert out["items"][0] == "風險警報"
    assert out["items"][1] == "AAPL"
    assert out["score"] == 65  # non-str untouched
    # Keys are canonical identifiers and must not change.
    assert set(out.keys()) == set(payload.keys())


def test_traditionalize_output_is_config_gated(monkeypatch) -> None:
    import src.config as config_module

    class _Cfg:
        report_language = "zh-Hant"

    monkeypatch.setattr(config_module, "get_config", lambda: _Cfg())
    assert is_traditional_output_configured() is True
    assert traditionalize_output("风险警报") == "風險警報"

    class _CfgZh:
        report_language = "zh"

    monkeypatch.setattr(config_module, "get_config", lambda: _CfgZh())
    assert is_traditional_output_configured() is False
    # Gated off: Simplified content passes through unchanged.
    assert traditionalize_output("风险警报") == "风险警报"
