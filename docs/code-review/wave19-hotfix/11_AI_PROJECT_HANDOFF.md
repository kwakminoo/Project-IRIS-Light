# Wave 1.9 Hotfix — 다음 작업 인계

2026-12-02 KST. **현재 제품 판정 FAIL. Hotfix 완료 또는 다음 개발 단계 진입 승인 상태가 아니다.**

## 전체 변경과 현재 상태

Phase 01은 특정 실습 전용 조기 종료와 문서 처리·검증 공백을 감사했다. Phase 02는 전용 lab parser/worker 및 노출 도구를 퇴역시키고 범용 문서 구조·페이지 상태·추가 조회·첨부 문맥 경로를 구축했다. Phase 03은 현재 유효 검사를 pytest 그룹으로 분리하고 기본 fast 실행기·CI·레거시 재도입 변이 검사·명시적 라이브 테스트 경계를 추가했다. 기존 결과는 345 PASS / OCR 1 FAIL / host symlink 1 SKIP이다.

Phase 04는 다음만 추가했다.

- 활성 `kor.traineddata`를 검증된 공식 fast 데이터로 교체해 기존 혼합 OCR 실패를 복구. 엔진·렌더링·Fixture·기대 문자열·설치/업데이트 코드는 변경하지 않았다.
- `iris/knowledge/wiki_save_intent.py`: 첨부의 코드 `import` 언급을 Wiki 저장으로 오분류하지 않도록 조건을 최소 수정.
- `tests/test_document_contracts.py`: 실제 실패 요청과 명시적 저장을 함께 확인하는 회귀 1개. 기존 OCR assertion 유지.
- 신규 Markdown은 요청된 09, 10, 11 세 보고서뿐이다. 상세 기계 증거는 `phase04-results/`에 있다. 기존 보고서·실패 기록·벤치마크 결과는 보존했다.

기준 HEAD는 `c75b75cdeb497429224457488ec5044b5eaa5832`다. 이미 변경이 많은 작업 트리였으며 다른 작업자의 변경을 되돌리지 않았다. 시작 시 파일 백업/해시는 `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-baseline-g5g48rr3`에 있다. 그 목록과 비교해 테스트 파일 외 `iris/benchmark/providers.py`에도 외부 변경이 관측됐으나 이 작업에서 편집하지 않았다. 새로 변경한 tracked Wiki 파일은 시작 시 dirty 파일 백업 목록에 없으므로 Git diff로 구분해야 한다. `phase04-baseline-delta.json`을 전체 저장소 변경 목록으로 오해하지 말 것.

## 검증 상태

| 항목 | 상태 |
|---|---|
| 원래 한영 OCR 실패 | 해결; 원본 검사 PASS |
| OCR 집중 | 9 PASS |
| Wiki/문서 집중 | 수정 후 52개 유효 PASS; 중간 테스트 작성 오류 기록 보존 |
| 최종 기본 회귀 | 79 PASS / 0 FAIL / 0 SKIP, 한 번 실행 |
| React 원본 실제 구현 | FAIL: 파일 2개, App 구문 오류, 설정·후반 실습 누락, IDE/context 오류 |
| 이미지 PDF 실제 구현 | FAIL: Wiki 오분기 수정 후에도 실제 파일 0개, 무실행 완료 주장, 9-9 누락 |
| 설치된 언어팩의 다른 호스트 재현성 | 해당 호스트에서 동일 해시/언어 상태 확인 필요 |
| symlink 보안 사례 | 기존 host SKIP, 현재 PASS 아님 |
| 원격 CI 및 공식 벤치마크 | 이번 Phase에서 미실행 |

실제 제품 검증은 GPT-OSS 20B, parallel 1, High, context 131072, 생성 8192로만 진행했다. 중복 추론을 막기 위해 CV의 두 번째 연속 토큰 한도 이후 자동 후속 요청을 취소했다. 실패 원인이 해결되지 않은 React 요청은 재실행하지 않았다. 최종 fast 이후 제품 소스는 수정하지 않았다.

## 남아 있는 필수 결함과 재개 순서

1. **IDE 쓰기 후 열기 실패**: `openFile: requested editor is not current`와 빈 편집 영역을 재현 가능한 계약 검사로 먼저 고친다. `tsserver.js` 누락은 별도 관측이며 원인 확정이 아니다. 성공 조건을 지우는 방식은 금지한다.
2. **생성 모델/임베딩 공존**: 기본 History embedding이 같은 서버에서 GPT-OSS를 밀어내며 allocated context 검증 오류를 발생시킨다. 이번에는 격리 테스트 DB의 embedding만 껐으며 제품 결함은 남아 있다.
3. **산출물 없는 완료 보고**: 이미지 PDF 응답이 구현·ast.parse·import·실행 완료를 주장했지만 도구 0회, 파일 0개다. 취소된 응답이라는 사실과 완료 주장 모두 기록돼 있다. 토큰 한도 후 텍스트 이어쓰기를 완료의 증거로 쓰지 말 것.
4. **문서 충실성**: React TodoItem/TodoModal 등, CV 9-9 배경 변경 GUI 누락을 독립 원본 목록과 대조해야 한다. 컴파일 또는 코드 블록 개수만으로 전체 실습 완료 판정을 내리지 말 것.

이 필수 결함을 고친 뒤 영향받은 집중 검사와 실패한 실제 시나리오만 우선 재검증한다. 범위와 예산을 바꾸는 모델 실행 프로필·설치 변경을 이번 OCR 수정에 섞지 않았다. IRIS 고유 실행 프로토콜, 학습 프로토콜, IRIS-Model은 변경하지 않았다.

## 보존된 실행 환경과 결과

- OCR 이전 데이터 백업: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-baseline-g5g48rr3\ocr-language\kor.traineddata`.
- 활성 새 데이터 SHA256: `6b85e11d9bbf07863b97b3523b1b112844c43e713df8b66418a081fd1060b3b2`. 다른 호스트 배포 자동화는 추가하지 않았다. 새 앱 세션으로 기존 추출 캐시 재사용을 피했다.
- 격리 DB/첨부 로그/실행 기록: `.tmp/phase04-product/`. 정상 제품 모드로 검증했으며 이 DB의 History embedding만 off, 실행 기록은 on이다. 검증용 IRIS와 IDE는 마지막에 정상 종료했고 pythonw 프로세스가 남지 않은 것을 확인했다.
- React 결과: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-react-xylce7vu`.
- CV 결과 폴더: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-cv-zznjmryk` — 파일 없음.
- 초기 Wiki 오분기로 사용자 Wiki의 `user/inbox/컴퓨터비전_08_백찬은.md`가 생성/저장됐다. 기존 데이터 삭제 금지에 따라 삭제하지 않았다. 프로젝트 열기와 실행 기록 기능이 만든 Wiki 상태도 임의 삭제하지 않았다.
- 원래 사용자 DB는 사용하지 않았다. 앱 프로젝트 선택 상태에는 검증 임시 폴더가 남을 수 있다. 기존 Ollama 서버나 사용자의 다른 앱은 종료하지 않았다.

## 기존 벤치마크에 미치는 영향

기존 공식 BFCL V4, Tau2, IFEval, SWE-Bench 결과는 보존됐으며 새 결과로 갱신하지 않았다. 이번 언어팩 변경은 OCR/PDF 입력 결과, Wiki 조건 변경은 첨부 요청의 라우팅에 영향을 준다. 해당 경로를 사용하는 기존 측정은 새 환경에서 다시 측정해야 현재 성능으로 주장할 수 있다. 파일 작업 완료·모델 공존 결함이 고쳐지기 전 문서 기반 에이전트 성공률을 향상된 것으로 보고하지 않는다.

모델·런타임을 광범위하게 바꾸지 않았으므로 모든 공식 벤치마크의 일괄 재측정을 요구하지 않는다. 다른 작업자의 `providers.py` 변경 영향은 그 작업의 검증 범위이며 이번 OCR 보고서로 인증하지 않는다.

최종 판단의 원자료와 세부 수치는 `09_OCR_RECOVERY_REPORT.md`, `10_FINAL_VALIDATION_REPORT.md`를 참조한다. OCR 복구 완료와 제품 전체 완료를 분리해서 인계한다.
