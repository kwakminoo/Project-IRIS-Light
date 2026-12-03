"""채팅 컨텍스트 사용량 추정·원형 게이지."""

from __future__ import annotations

from html import escape
from typing import Any

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from iris.ui.shared.theme_tokens import TOKENS
from iris.context_budget import input_budget, safety_margin

_RING_PX = 18
_RING_WIDTH = 2.2


def estimate_messages_tokens(messages: list[dict[str, Any]] | list[dict[str, str]]) -> int:
    """대략적 토큰 수. 한/영 혼용 기준 chars/3 (ponytail: 정확 카운터 없음)."""
    total_chars = 0
    for m in messages or []:
        if not isinstance(m, dict):
            continue
        content = m.get("content")
        if isinstance(content, str):
            total_chars += len(content)
        # role overhead
        total_chars += 8
    return max(0, total_chars // 3)


def format_context_pair(used: int, limit: int) -> str:
    def _n(n: int) -> str:
        n = max(0, int(n))
        if n >= 1_000_000:
            v = n / 1_000_000
            return f"{v:.1f}M".replace(".0M", "M")
        if n >= 10_000:
            return f"{n // 1000}k"
        if n >= 1000:
            v = n / 1000
            return f"{v:.1f}k".replace(".0k", "k")
        return str(n)

    return f"{_n(used)} / {_n(limit)}"


def context_segments(*, window: int, used: int, system: int | None,
                     conversation: int | None, summary: int, reserve: int) -> list[tuple[str, int, str]]:
    """Partition one context window into non-overlapping visible regions."""
    remaining = max(1, int(window))
    parts = []
    for name, amount, color in (
        ("시스템", system or 0, "#8B7CF6"),
        ("대화", conversation or 0, "#36C9E7"),
        ("압축 요약", summary, "#65D6A8"),
        ("기타 입력", max(0, used - (system or 0) - (conversation or 0) - summary), "#E4A956"),
        ("생성 예약", reserve, "#BD81E8"),
    ):
        size = min(remaining, max(0, int(amount)))
        if size:
            parts.append((name, size, color))
            remaining -= size
    if remaining:
        parts.append(("여유", remaining, "#374450"))
    return parts


def context_tooltip(*, model: str, effort: str, used: int, window: int,
                    advertised: int | None, requested: int | None, allocated: int | None,
                    reserve: int, summary: int, memory: int | None,
                    auto_compact: bool, compact_count: int,
                    request_status: str = "확인 불가",
                    system: int | None = None, protocol: int | None = None,
                    conversation: int | None = None, runtime: dict | None = None,
                    last_request: dict | None = None, current_user: int | None = None,
                    components: dict | None = None, optimization: dict | None = None) -> str:
    budget = input_budget(window, generation_tokens=reserve)
    value = lambda n: f"{n:,} 토큰 (추정)" if n is not None else "확인 불가"
    confirmed = lambda n: f"{n:,} 토큰" if n is not None else "확인 불가"
    segments = context_segments(window=window, used=used, system=system,
                                conversation=conversation, summary=summary, reserve=reserve)
    cells = "".join(
        f'<td width="{max(1, round(amount / max(1, window) * 360))}" bgcolor="{color}">&nbsp;</td>'
        for _, amount, color in segments
    )
    legend = " &nbsp; ".join(
        f'<font color="{color}">■</font> {escape(name)} {amount:,}'
        for name, amount, color in segments
    )
    runtime = runtime or {}
    lines = [
        f"모델: {model or '선택 안 됨'} · 추론: {effort}",
        f"Provider: {runtime.get('endpoint', 'UNKNOWN')} · 프로필: {runtime.get('profile', 'UNSUPPORTED')}",
        f"상태: {runtime.get('status', 'UNKNOWN')} · 검증: {runtime.get('verification', 'UNKNOWN')}",
        f"서버 설정 — KV Cache: {runtime.get('kv_cache', 'UNKNOWN')} · Flash Attention: {runtime.get('flash_attention', 'UNKNOWN')} · Parallel: {runtime.get('parallel', 'UNKNOWN')}",
        f"현재 요청 구성 추정 (전체 컨텍스트): {used / max(1, window):.0%} · {value(used)} / {window:,}",
        f"입력 예산: {used / max(1, budget):.0%} · 추가 입력 가능(스키마 전 상한) {value(max(0, budget-used))}",
        f"모델 최대 {confirmed(advertised)} · 설정 {confirmed(runtime.get('configured_context'))} · 요청 {confirmed(requested) if requested is not None else request_status}",
        f"실제 할당 {confirmed(allocated)} · IRIS 유효 {window:,}"
        + (" (추정/보수적)" if allocated is None else ""),
        f"Core 실행 프로토콜 {value(protocol)} · 도구 스키마 확인 불가 · Memory/Wiki 검색 {value(memory)}",
        f"시스템 및 Identity {value(system)} · 현재 사용자 입력 {value(current_user)} (대화에 포함)",
        f"이전/현재 대화 {value(conversation)} · 압축된 문맥 {value(summary)} · 첨부 자료 확인 불가 · 도구 결과 확인 불가",
        f"생성 예약 {confirmed(reserve)} · 안전 여유 {confirmed(safety_margin(window))}",
        f"자동 압축 {'켜짐' if auto_compact else '꺼짐'} · 이 세션 압축 {compact_count}회 · 우클릭: 문맥 설정",
    ]
    if components is not None:
        lines[9:11] = [
            f"시스템 및 Identity {value(components.get('system'))} · 현재 요청 {value(components.get('user'))}",
            f"최근 대화 {value(components.get('history'))} · 압축/활성 작업 상태 {value(components.get('task_state'))}",
            f"첨부 자료 {value(components.get('attachment'))} · 도구 결과/참조 {value(components.get('result'))} · Memory/Wiki {value(components.get('memory'))}",
        ]
    if optimization:
        lines.append(f"문맥 보호: {optimization.get('status', 'UNKNOWN')} · 직전 압축 {value(optimization.get('before_tokens'))} → {value(optimization.get('after_tokens'))}")
        lines.append(f"참조 전환 {optimization.get('references', 0)} · 별도 요약 호출 {optimization.get('summary_calls', 0)}")
    if runtime.get('detail'):
        lines.append(str(runtime['detail']))
    if last_request:
        lines.append(f"직전 Provider 실제 Usage: 입력 {confirmed(last_request.get('input_tokens'))} · 생성 {confirmed(last_request.get('generated_tokens'))}")
        estimate = last_request.get('context_estimate', {})
        if estimate:
            lines.append(f"직전 요청 구성 추정 (현재 입력과 별도): 도구 스키마 {value(estimate.get('schema'))} · 전체 {value(estimate.get('total'))}")
            sources = estimate.get('sources', {})
            lines.append(f"직전 Core 실행 프로토콜 {value(sources.get('protocol'))} · 시스템/Identity {value(sources.get('system'))} · 대화 {value(sources.get('history'))}")
            lines.append(f"직전 첨부 {value(sources.get('attachment'))} · Memory/Wiki {value(sources.get('memory'))} · 도구 결과 {value(sources.get('result'))}")
            lines.append(f"직전 현재 요청 {value(sources.get('user'))} · 작업 상태 {value(sources.get('task_state'))}")
        lines.append(f"직전 Reasoning Effort 전송: {last_request.get('reasoning_effort', 'UNKNOWN')} · Provider 내부 적용 UNKNOWN")
    return (
        '<div style="color:#E8F0F5; background:#17222A; padding:8px;">'
        '<b>컨텍스트 구성</b><br/>'
        '<table width="360" cellspacing="0" cellpadding="0" border="0"><tr>'
        + cells + '</tr></table>'
        + '<div style="font-size:9pt;">' + legend + '</div><br/>'
        + '<br/>'.join(escape(line) for line in lines) + '</div>'
    )


class ContextRingWidget(QWidget):
    """Cursor 스타일 원형 컨텍스트 게이지."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ContextRing")
        self._ratio = 0.0
        self.setFixedSize(_RING_PX, _RING_PX)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.setToolTip("Context 0%")

    def set_usage(self, used: int, limit: int, *, advertised: int | None = None,
                  status: str = "", details: str = "") -> None:
        lim = max(1, int(limit))
        u = max(0, int(used))
        self._ratio = max(0.0, min(1.0, u / lim))
        pct = self._ratio * 100.0
        tip = f"Context {format_context_pair(u, lim)} ({pct:.0f}%)"
        if advertised is not None and int(advertised) != lim:
            tip += f"\nAdvertised {int(advertised):,}; usable {lim:,}"
        if status:
            tip += f"\n{status}"
        self.setToolTip(details or tip)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        side = min(self.width(), self.height())
        if side <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        margin = _RING_WIDTH / 2 + 0.5
        rect = QRectF(margin, margin, side - 2 * margin, side - 2 * margin)

        track = QColor(TOKENS.text_muted)
        track.setAlpha(90)
        painter.setPen(QPen(track, _RING_WIDTH, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect)

        if self._ratio <= 0.001:
            painter.end()
            return

        # 사용량에 따라 색: 여유→시안, 높음→경고
        if self._ratio >= 0.9:
            fill = QColor(TOKENS.error)
        elif self._ratio >= 0.7:
            fill = QColor(TOKENS.warning)
        else:
            fill = QColor(TOKENS.neon_cyan)
        painter.setPen(QPen(fill, _RING_WIDTH, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        # Qt: 3시 기준, 반시계. Cursor처럼 12시부터 시계방향 ≈ start 90°, span -360*ratio
        span = -360.0 * self._ratio
        painter.drawArc(rect, int(90 * 16), int(span * 16))
        painter.end()


if __name__ == "__main__":
    assert estimate_messages_tokens([{"role": "user", "content": "abcd" * 30}]) > 0
    assert format_context_pair(1200, 262144) == "1.2k / 262k"
    print("context_ring self-check ok")
