# Wave 1.9 Hotfix — Phase 04 Final Recovery

2026-12-02 KST. 기준 HEAD `3855c74`의 기존 미커밋 변경을 보존했다. 최종 Python 소스 해시는 `9663ffa12f43f3357eb516553f4ecb20ca1b1e5167fcccfa796738d425f6f4d6`다. 전체 파일 해시와 로컬 재현 스냅샷은 [source-identity.json](source-identity.json)에 있다. 이전 결과는 [Phase 04 보고서](../10_FINAL_VALIDATION_REPORT.md), [Phase 03 인계](../phase-03/final-handoff.md)를 재사용한다.

**PRODUCT_READY=false / BASELINE_READY=false / Wave 2 통합 검증=BLOCKED / GPU_VALIDATION_PENDING=true.** CPU 계약 검사와 실제 소스 앱의 IDE 대표 경로는 통과했다. GPT-OSS를 사용하는 원본 PDF 두 시나리오 및 120건 평가는 이번 단계에서 실행하지 못했다. 이전 제품 실패를 성공으로 바꾸지 않는다.

## 1. IDE 파일 쓰기·열기 오류의 원인

파일 생성과 활성 편집기 확인을 하나의 성공으로 묶었던 호스트 처리가 디스크에 존재하는 결과까지 실패처럼 취급하고 재쓰기를 유발했다. `project.write_file`은 기존 `ok=false` 오류 계약을 유지하며 `result.status=partial`, `write_status`, `editor_status`, `retry_action`을 추가한다. 디스크 readback이 같은 파일은 다시 쓰지 않고 열기만 확인한다. overwrite 및 dirty editor 보호는 유지한다.

실제 MainWindow/소스 Theia 테스트에서 탭 전환 중 닫히는 Monaco editor의 `getPosition()`이 null인 예외가 `infoFromWidget → editorInfos → syncEditor`를 중단시켰다. 닫히는 위젯만 건너뛰도록 수정했다. Node 회귀는 수정 전 실패/수정 후 성공했고 실제 앱 재검사 로그에서 동일 예외가 사라졌다. 두 파일 연속 생성·열기와 기존 파일 수정·readback 모두 성공했다.

과거 `requested editor is not current` 자체는 현재 소스/격리 설정에서 재현되지 않았다. 따라서 위 예외가 과거 오류의 유일한 직접 원인이라고 단정하지 않는다. 설치본의 `plugins/vscode.typescript-language-features/extension/deps/typescript/lib/tsserver.js`는 실제 누락되어 있고 소스에는 존재한다. 이것이 활성화 오류의 직접 원인이라는 증거는 없다. 설치본 플러그인 복구와 수정 번들 반영은 별도 배포 작업으로 남겼으며 이번에는 설치·사용자 설정을 바꾸지 않았다.

근거: [최초 실제 앱 결과](ide-app-first-results.json), [수정 후 결과](ide-app-results.json), [이전 Theia 로그](ide-theia-before.log), [최종 로그](ide-theia-final.log), [설치본 비교](ide-installation-evidence.json), [편집 영역](ide-editor.png). `ide-app.png`의 검은 영역은 네이티브 자식 창이 Qt 부모 grab에 포함되지 않은 캡처 한계다. 편집기 자체 grab과 실제 데스크톱 캡처로 본문 표시를 확인했다.

## 2. History Embedding 충돌

이전 로그의 동일 Ollama/Max Loaded Models=1에서 nomic 로딩→GPT-OSS eviction→후속 context 확인 실패 경로를 대상으로 수정했다. endpoint별 프로세스 내 예약을 `Engine.run_turn` 전체와 직접 `stream_chat`에 적용한다. 도구 실행 사이에도 예약을 유지하고, 이미 실행 중인 embedding은 종료까지 기다리되 새 embedding은 보류한다. 취소·실패는 finally에서 해제한다. History Worker는 활성 run에서 시작하지 않고 종료 후 미처리 행을 다시 처리한다. 보류/오류는 기존 키워드 검색과 미임베딩 행을 유지한다.

CPU 검사에서 도구 전후 보류, in-flight 대기/취소 해제, 실패 해제, backlog drain을 확인했다. **GPU에서 GPT-OSS eviction이 실제 사라졌는지는 미검증**이다. Max Loaded Models, context 확인, History/Memory/Wiki 기능을 끄지 않았다. 예약은 프로세스 내부 범위다. 별도 사용자 앱이 같은 서버를 사용하면 보호할 수 없으므로 제품 검증에는 전용 11437 endpoint를 유지한다.

## 3. 생성 토큰 예산

128K 제품 경로에서 호출당 생성 상한은 **16,384**, 입력 최대 **110,592**, 안전 여유 **4,096**이다. 도구 schema 비용은 입력에서 추가 차감하고 기존 더 작은 호출 설정은 존중한다. 32K는 기존 8,192를 유지한다. 일반 채팅 native 옵션과 IDE/Core Sidecar 요청이 동일 예산을 사용하도록 기존 함수를 재사용했다. 새 제품 턴 한도는 총 생성 131,072/최대 모델 호출 32회이며 기존 시간·도구·승인 한도도 유지한다. Benchmark의 기존 개별 호출·총량·시간 예산은 변경하지 않았다.

16,384는 기존 검증된 128K 프로필의 여유 및 benchmark 예산과 일치시키는 선택이다. 코드/요청 계측 검사에서 확인했지만 새 설정의 실제 GPT-OSS 품질·latency 개선은 주장하지 않는다.

## 4. 길이 한도 이후 반복

도구 결과 진전 없이 `length`가 두 번 연속 발생하면 세 번째 추론 요청 전에 중단한다. 첫 복구는 파일 재작성 대신 실제 결과 확인·필요 페이지 조회·미완료 작업 처리를 지시한다. 실제 사용자 요청은 덮어쓰지 않고 Core가 삽입한 이어쓰기 문구만 바꾼다. 진전이 있어도 총 생성량/모델 호출 한도가 적용된다. 종료 시 truncated를 성공으로 바꾸지 않는다.

설치 Core를 실제 실행하되 로컬 scripted HTTP provider를 사용한 검사에서 요청 2회, 세 번째 요청 없음, `MODEL_OUTPUT_LIMIT` 종료를 확인했다. 이는 실제 LLM 추론 또는 PDF 제품 테스트가 아니다.

## 5. 실행 없는 완료 주장

명시적인 파일 구현 요청은 Home/IDE 모두 host의 파일 작업 결과, 디스크 존재, readback 일치를 요구한다. 명령/검증 요청은 실제 `project.run` 또는 `shell.run` 성공과 종료 코드 0을 요구한다. 도구 호출 수, 채팅 코드 블록, 모델의 “완료” 문구만으로 성공하지 않는다. 증거가 없으면 `COMPLETION_UNVERIFIED`, 파일 증거가 있어도 전체 요청/문서 구현 완전성을 확인하지 못하면 `partial`이다. Worker→Execution History에도 partial/unverified를 전달한다. 일반 설명·코드 예시 요청은 도구를 강제하지 않는다.

의도 인식은 보수적인 한영 명령 표현이다. 모든 자연어 변형이나 요구사항별 의미 검증을 해결한 것은 아니다. 단일 파일 작업도 현재는 보수적으로 partial로 남을 수 있다. 실제 도구 증거는 확인하지만 문서 전체 구현의 정확성은 독립 검토가 필요하다. 기존 Artifact/Todo 구조를 다시 만들지 않았다.

## 6. 긴 문서 범위

첨부 metadata에 전체/추출/본문 제공 전체 페이지·부분 페이지·실패 페이지·추가 조회 페이지 및 full_read를 전달한다. 24,000자 초기 문맥이 문서 전체를 뜻하지 않는다. 기존 content_extract page_from/page_to와 Artifact 부분 조회를 유지한다. 후속 대화의 PDF 참조는 본문 제공 상태를 none으로 바꾸고 파생 coverage를 다시 계산한다. 최종 fast에서 발견한 파생 metadata 캐시 복원 TypeError도 동일 단계에서 수정했다.

페이지 상태와 누락을 시스템이 노출하며, 필요한 추가 조회의 선택과 원문 코드/보완 코드 구분은 모델 책임으로 남는다. 전용 실습 파서·정답 프롬프트·새 PDF fixture는 추가하지 않았다.

## 7–8. React 및 컴퓨터비전 실제 결과

두 원본 SHA256은 이전 기록과 일치한다. [product-acceptance.json](product-acceptance.json)에 정확한 원본 경로·요청·hash를 보존했다. **각 시나리오 이번 실행 0회, NOT_RUN**이다. 이전 React의 잘못된 TSX/누락 및 CV의 파일 0개/무실행 완료 주장은 기존 실패로 유지한다. IDE smoke의 수동 TSX 두 파일을 모델 산출물로 세지 않는다. 이번 PDF 산출물 AST/TypeScript 구문·import·build·가벼운 실행은 모두 NOT_RUN이다.

초기 상태에서 11434 embedding이 로딩되어 launcher가 거부했다. 최종 19:31 KST 관측에서는 다른 로딩이 사라졌지만 GPT-OSS가 unloaded이고 Commit 여유는 약 **19.55GiB**였다. 기존 cold-load 보호는 **24GiB**이므로 실제 launcher가 다시 거부했다. warm-start 10GiB/추론 중 8GiB와 cold-load 기준은 별개이며 어느 것도 낮추지 않았다. Windows/WSL 검사에서 학습 증거는 없었고, 일반 IRIS Python/Docker 서비스를 학습으로 단정하지 않았다. 프로세스 강제 종료·메모리 설정 변경은 하지 않았다. [preflight 로그](baseline-preflight.log), [launcher 오류](gpu-launch-guard.log), 날짜별 preflight JSON 참조.

## 9. 도구·학습 계약 호환성

기존 action 이름·인수·approval·`ok/error` 외곽 계약은 유지한다. 파일 결과와 첨부 metadata에는 필드가 추가된다. 내부 TurnFinished 및 Execution History terminal status에 partial/unverified가 추가되어 관련 UI/보관 경로를 함께 검사했다. 학습 데이터 또는 vendor Core는 수정하지 않았다. 기존 consumer는 알 수 없는 metadata를 무시할 수 있어야 하고 성공으로만 학습하던 consumer는 partial/unverified를 실패/미검증 증거로 보존해야 한다.

기존 stale catalog 검사 1개는 Phase 02의 engine-only `artifact.read`가 UI catalog에 없다는 실제 계약에 맞췄다. 이를 통과시키려고 UI에 권한 없는 도구를 추가하지 않았다. 기존 128K 예산 assertion 2개만 새 정책으로 갱신했다.

## 10. 남은 시스템·모델 책임

- 시스템: 과거 IDE 활성화 오류의 직접 재현, 설치본 플러그인 누락 복구 범위, 새 runtime의 실제 GPU 공존/후속 추론 검증이 남았다.
- 모델: 기존 실습 누락, 도구 선택 실패, 코드 정확도, 원문/보완 구분은 학습 개선 후보다. 이번 실제 턴이 없으므로 모든 잔여 실패를 모델 탓으로 확정하지 않는다.
- 구현 검증: 변경한 계약은 집중 검사와 fast에서 통과했다. 실제 원본 PDF에서 계약이 효과적으로 작동하는지 및 요청 완전성은 보류다.

## 11. 학습 전 Baseline

이전 `wave19-hotfix03-essential-01`의 120 NOT_RUN을 보존했다. 소스가 바뀌었으므로 새 `wave19-hotfix04-final-essential-01`로 동결했다. selection은 byte-identical이며 IFEval10/BFCL30/Tau2 15/SWE5 × B/C=120건이다. 기존 runner·평가기·SWE 이미지·프로필을 재사용하고 source hash만 갱신했다. 시간 상한 14,400초, 미실행 점수 null, 완료 0건이다. [baseline-freeze.json](baseline-freeze.json), [baseline-status.json](baseline-status.json), [재개 안내](final-handoff.md) 참조.

## 12. Wave 2 판정 및 별도 잔여 작업

제품 실제 검증과 학습 전 기준이 미완료이므로 Wave 1 종료 및 Wave 2 모델 통합 검증은 **BLOCKED**다. 낮은 모델 점수를 이유로 독립 IRIS-Model 학습 자체를 막는 판정은 아니다. 해당 프로젝트의 자원·데이터 정책은 별도로 충족해야 하며 이 작업에서는 학습·가중치·IRIS-Model 파일을 변경하지 않았다.

남은 순서: 자원 확보 후 보호 launcher → 격리 소스 앱에서 두 원본 시나리오 최초 실행 보존 → 시스템 결함일 때만 해당 시나리오 1회 재검증 → 제품 시스템 게이트 판정 → 동결 baseline 재개. 소스 변경 시 현재 run을 덮어쓰지 않고 새 ID를 사용한다.
