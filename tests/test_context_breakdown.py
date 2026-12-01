"""Context hover is a single proportional gauge and chat state stays local."""

from iris.ui.widgets.context_ring import context_segments, context_tooltip


def test_context_segments_fill_one_window_without_double_counting():
    segments = context_segments(window=1000, used=450, system=100,
                                conversation=250, summary=50, reserve=200)
    assert [(name, amount) for name, amount, _ in segments] == [
        ("시스템", 100), ("대화", 250), ("압축 요약", 50),
        ("기타 입력", 50), ("생성 예약", 200), ("여유", 350),
    ]
    assert sum(amount for _, amount, _ in segments) == 1000


def test_hover_has_colored_proportional_bar_and_accessible_labels():
    tip = context_tooltip(model="gpt-oss:20b", effort="medium", used=450,
                          window=1000, advertised=None, requested=None,
                          allocated=None, reserve=200, summary=50, memory=None,
                          auto_compact=True, compact_count=0, system=100,
                          conversation=250)
    assert '<table' in tip and 'bgcolor=' in tip
    assert '시스템' in tip and '대화' in tip and '압축 요약' in tip
    assert '생성 예약' in tip and '여유' in tip
