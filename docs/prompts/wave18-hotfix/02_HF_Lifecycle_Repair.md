# 02 — HF Unified Lifecycle & Qt Teardown Repair

**Mode:** Debug (가능한 경우 실제 런타임 계측/최소 재현) → Agent (수정/회귀). Debug 기능이 없으면 Agent에서 동일 절차를 수행한다. 원본 HF-03. `00_MASTER_Common_Contract.md`, 실행 계획, tracker, `wave18-hotfix-stage-01-handoff.md`를 읽는다. 이 단계만 수행.

## 1. 결함 및 조사
Memory SIP `0xC0000005`, Routine `0xC0000005`, Delegate `0xC0000409`. 기존 작업 성공 후 crash와 test harness crash를 분리한다. 세 오류가 동일 원인이라고 가정하지 않는다. 최소 재현, 로그, Windows Event/가능한 crash evidence, Python 환경 차이, 프로세스 exit code를 보존한다.

실제 MainWindow.closeEvent, QApplication, Qt object ownership/thread affinity, SIP lifetime, QThread/Worker, QTimer, signal-slot, deleteLater, WebEngine, asyncio task, IPC, Sidecar, Delegate child, Voice Runtime, MCP subprocess, Routine Scheduler, approval callback을 조사한다. 이전 close cleanup의 broad exception이 후속 audio/voice 정리를 생략하는지도 검토한다. 순서/수명/경합 근거를 제시한 뒤 red-first 테스트 작성. Debug 세션의 임시 계측은 필요한 수준만 남기고 최종 수정에서 제거하거나 안전한 diagnostics로 전환한다.

## 2. 실제 수정
기존 lifecycle 정본에서 closing 상태 및 신규 작업 차단, Agent/Tool 취소, 승인·Clarify 대기 해제, 자식 프로세스 종료/회수, Worker/QThread join, Timer/signal 정리, late callback 차단, 소유권 기반 Qt 객체 파괴, 정상 종료를 정리한다. 실제 의존관계와 Qt affinity에 따라 순서를 정한다. 중복 close에 안전, 각 단계 예외가 후속 정리를 막지 않게 한다. 종료 timeout 및 강제 종료는 실제 계약과 필요한 근거 하에 관리하며 정상 exit를 위장하지 않는다. 사용자 소유의 다른 Ollama/외부 프로세스는 종료하지 않는다. 기존 기능 재구현 금지.

## 3. 검증
Memory/Routine/Delegate 작업 후 새 프로세스 최소 각각 10회 종료 검사, scripted 및 live 분리, 기존 실제 모델 충돌 경로 포함. 정상 결과뿐 아니라 모델 실패 후 종료. 일반 Chat, streaming, approval pending, Shell, MCP, OCR, TTS/STT, Delegate 진행 중 종료 및 취소도 실행. IDE, Wiki/Browser, Clarify 관련 경로는 기존 테스트 및 영향 범위로 확인하고 미검증은 06에 인계. 프로세스 exit 0, native crash 0, 소유 child 잔존 0, QThread/worker 정리, 대기 해제, 취소 후 무단 부작용 0, 데이터 손상 0. 작업 결과와 종료 결과 별도 집계. 단일 PASS로 간헐 오류 종결 금지. 최초 실패 보존, 수정 후 반복 및 영향을 받는 pytest/FPR 실행.

## 4. 산출물
`docs/code-review/wave18-hotfix-lifecycle-report.md`, tracker/root-cause matrix 갱신, `.tmp/wave18-hotfix/02/` crash/실행/exit 증거, `wave18-hotfix-stage-02-handoff.md` (수정 파일, 실제 원인, 반복 분모, 잔여 위험, source fingerprint, 03 의존성). 세 결함 ID를 각각 분류. 근본 원인 미확정이면 UNRESOLVED/PARTIAL 유지하고 완화 근거 명시. 다음 단계 자동 실행 금지.
