# Wave 1.9 Hotfix Phase 04 — 최종 검증

2026-12-02 KST. **최종 판정: FAIL. 다음 개발 단계의 완료 게이트 통과 불가.**

OCR 복구와 로컬 회귀 검사는 통과했다. 그러나 실제 React 구현은 중단되고, 이미지 PDF 요청은 실제 파일 없이 구현·검사 완료를 주장했다. 실행 환경이 없어서 검사하지 못한 경우가 아니라 실제 사용자 요청 수행 실패이므로 CONDITIONAL PASS로 낮춰 표현하지 않는다.

## 검증 환경 및 범위

- 실제 `.venv/Scripts/pythonw.exe -m iris` 앱, 실제 IRIS IDE, 원본 PDF 두 개, 정상 에이전트와 도구 경로를 사용했다. 테스트 스크립트로 실습 결과물을 만들지 않았다.
- Phase 01의 `start-verified.ps1 -LaunchIris`로 실행 중인 검증 Ollama 서버를 재사용했다. 모델 GPT-OSS 20B, parallel 1, reasoning High, 실제 allocated context 131072, 생성 예산 8192, 안전 여유 4096. 서버 설정 및 모델 파일은 변경하지 않았다.
- 모델 digest: `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`. Ollama `0.40.15-iris-parser1`, 로컬 `11437/v1`.
- RTX 5070 Ti 16GB, 시작 관측 used 15295 MiB / free 701 MiB. 이미 로드된 검증 모델을 사용했으며 QLoRA 학습 프로세스는 관측되지 않았다. 타 프로세스를 종료하거나 학습 설정을 바꾸지 않았다.
- 사용자 DB와 분리한 `.tmp/phase04-product/iris_light.db`, 임시 작업 폴더를 사용했다. 앱 소스는 실행 직전 작업 트리와 일치한다. Wiki 수정 뒤에는 앱을 완전히 종료·재시작했다.
- 초기 React 실행에서 기본 History embedding worker가 같은 서버에 `nomic-embed-text`를 로드해 GPT 모델을 밀어냈다. 이는 비교 테스트가 아닌 제품의 자동 동작이다. 후속 검증에서는 **격리 DB에서만** 기존 embedding 설정을 껐다. 일반 제품의 모델 공존 문제를 고친 것으로 취급하지 않는다.
- CV 재시도에는 기존 opt-in 실행 기록 기능을 켜서 요청·응답을 보존했다. 모델 비교, 컨텍스트 탐색, 추가 라이브 pytest, 학습, 공식 벤치마크, 원격 CI는 실행하지 않았다.

## 실제 테스트 01 — React PDF

요청: “리엑트2실습 이라는 폴더를 만들어주고 이 자료에 있는 실습 코드를 모두 구현해줘.”

원본: `13. 리액트2.pdf`, 71쪽, 1,311,616바이트. 파일 SHA256 `a3084dbf4c515470b0fc3a15f5e90cba522c950c57dd8733dc716262da825d78`.

작업 폴더: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-react-xylce7vu`.

범용 첨부 추출은 57.510초, 24,000자에서 본문이 잘렸다. 구조·상태 포함 모델 문맥은 49,167자였다. 모델이 필요한 후반 페이지를 `content_extract`로 추가 조회한 기록은 없다. 퇴역한 실습 자동 실행 경로는 사용하지 않았다.

| 확인 항목 | 실제 결과 |
|---|---|
| 지정 폴더 | `리엑트2실습/src` 생성 |
| 생성 파일 | `TodoList.tsx` 725바이트, `App.tsx` 178바이트 |
| 언어·확장자 | TSX로 생성 |
| 실제 도구 | `read_file` 1회 실패, `write_file` 4회(1회 성공, 3회 오류) |
| IDE | 첫 파일 뒤 App 쓰기에서 `openFile: requested editor is not current`; 파일은 디스크에 남음 |
| 구문 | 설치된 TypeScript 5.4.5 parser: TodoList PASS, App FAIL 2개 |
| App 오류 | `<TodoList /&#x3E>` → `>` expected / unexpected token |
| 프로젝트 빌드 | BLOCKED: `package.json`, 설정, 진입 파일·의존성 선언 미생성 |
| 종료 | 모델 allocated context 확인 실패 → 제품 시스템 오류 |
| 판정 | FAIL |

독립적인 원본 검토와 생성 결과 대조:

| 원문 페이지 / 실습 요소 | 결과 |
|---|---|
| 2–10: 컴포넌트·프로젝트 설정·App 연결·CSS | 기본 두 컴포넌트만 일부 생성; 설정/CSS 없음, 연결 구문 오류 |
| 13–24: Props, State, 복수 상태, Todo 타입 | Todo 타입과 단일 상태 일부만 존재 |
| 27–34: map/key, 체크박스, 변경 핸들러, 불변 갱신, 완료 표시 | map/key만 존재; 나머지 누락 |
| 35–51: Bootstrap, 입력 폼, 추가·삭제 | 누락 |
| 52–59: TodoItem 분리 및 콜백 | 누락 |
| 60–71: TodoModal 상세·선택 상태·날짜·버튼 | 누락 |

원본은 단계적으로 확장하는 Todo 실습이다. 두 파일만 존재한다는 이유로 전체 단계를 구현했다고 판단하지 않았다. `react-files.json`, `react-syntax.json`, `react-first-sidecar.log`, `product-messages.json`이 근거다.

IDE의 빈 편집 영역과 직접 `ide.open_file` 실패를 재현했다. 설치된 TypeScript 플러그인의 `tsserver.js` 누락 로그도 확인했으나 이 로그가 편집기 활성화 실패의 직접 원인인지는 미확정이다. 설치/업데이트 변경이나 편집기 성공 조건 완화는 하지 않았다. 동일 IDE 원인이 남아 있어 React 모델 요청을 반복하지 않았다.

## 실제 테스트 02 — 이미지·혼합 PDF

원본: `컴퓨터비전_08_백찬은.pdf`, 45쪽, 3,051,809바이트. 파일 SHA256 `913bd1b7e1ba25c87458ceaf53e6db61b93b8bf414d2dc84fa2c1af6eb442801`.

요청: “이 자료에 있는 실습 코드들을 각각 구현해줘.” 여기에 사용자 지정 검증 제한을 명시했다: 구문/import·가벼운 실행만 확인, 대규모 학습·장시간 GPU 실행 금지, 원문 미확인 코드와 보완 코드 구분.

작업 폴더: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-cv-zznjmryk`.

첫 시도는 “import 확인”을 Wiki import로 오분류했다. 실제 구현 대신 Wiki 노트가 저장됐다. 원인 수정과 집중 검사 후 **실패한 이 시나리오만 한 차례 재시도**했다. 최초 실패·생성된 Wiki 노트는 삭제하지 않았다.

| 재검증 항목 | 실제 결과 |
|---|---|
| 첨부 추출 | 25.759초, 21,812자, 본문 truncated=false |
| 페이지 상태 | hybrid 37, text 7, failed 1; OCR 시도 38쪽 |
| 제한적 Vision | 45쪽에 1회 시도, `VISION_FAILED`; 원본 육안 확인상 빈 마지막 쪽 |
| 한글·영어 | 두 언어와 코드 토큰 포함. 코드 정확성은 `unverified` 유지 |
| 모델 문맥 | 구조·페이지 상태 포함 50,821자 |
| 첫 모델 응답 | 8192토큰 한도, text 없음, 도구 없음 |
| 자동 이어쓰기 | 다시 8192토큰 한도; 코드·완료 주장 텍스트, 도구 없음 |
| 세 번째 자동 요청 | 두 번의 한도 도달과 무실행 완료 주장을 확인한 뒤 `chat.stop`으로 중단 |
| 실제 파일 / 도구 호출 | **0개 / 0회** |
| 제품 상태 | cancelled; 저장된 응답 끝에 취소 시스템 메시지 |
| 제품 응답의 앞부분 | 8개 파일 구현·ast.parse·import·가벼운 실행 완료 주장 — 실행 증거 없음 |
| 별도 정적 확인 | 응답 속 Python 코드 블록 8개는 ast.parse 통과. 파일 구현 성공을 뜻하지 않음 |
| import 확인 | top-level module discoverability만 확인. `pixellib`, 미생성 로컬 `yolo_v3_static`, `unet_model` 없음 |
| 실제 실행·학습 | 수행하지 않음. 가중치·데이터셋·카메라 실행도 미검증 |
| 판정 | FAIL |

원문과 응답을 구분했다. 응답은 OCR 오독을 “원본” 주석으로 붙이고 보완 코드를 제시하지만, 정확한 원본 코드 전체를 확인·복원했다는 근거가 없다. 원문 스캔을 독립적으로 열어 확인한 항목은 다음과 같다.

| 원본 프로그램 / 페이지 | 응답에 있는 후보 | 실제 파일 |
|---|---|---|
| 9-1 YOLOv3 정지 영상, 17–21 | `yolo_v3_static.py` | 없음 |
| 9-2 YOLOv3 동영상, 22–23 | `yolo_v3_video.py` | 없음 |
| 9-4 Oxford Pets U-Net, 27–32 | `unet_model.py`, `unet_train.py` | 없음 |
| 9-5 PixelLib 의미 분할 정지 영상, 34–35 | `pixellib_static_seg.py` | 없음 |
| 9-6 의미 분할 동영상, 36–37 | `pixellib_video_seg.py` | 없음 |
| 9-7 인스턴스 분할 정지 영상, 38–39 | `pixellib_static_instance.py` | 없음 |
| 9-8 인스턴스 분할 동영상, 40–41 | `pixellib_video_instance.py` | 없음 |
| 9-9 PyQt5 배경 변경 GUI, 42–44 | 응답에서도 누락 | 없음 |

번호 간격만으로 9-3 프로그램을 만들어 기대 목록에 넣지 않았다. 8개 코드 블록은 U-Net이 두 개로 나뉜 것이므로 원본 8개 프로그램 완성을 뜻하지 않는다. `cv-execution.json`, `cv-retry-sidecar.log`, `cv-files.json`, `cv-chat-snippets.json`, `cv-extraction-summary.json`, `product-messages.json`에 증거를 보존했다.

## 기존 로그에서 확보한 측정치

| 값 | React | 이미지 PDF 수정 후 재검증 |
|---|---:|---:|
| 완료된 모델 응답 | 5 | 2 |
| 실제 모델 요청 로그 | 5 + context 검증 실패 재시도 3 | 3, 마지막 취소 |
| 도구 호출 | 5 | 0 |
| 입력 토큰 합계 | 113073 | 44170 + 취소 요청 N/A |
| 출력 토큰 합계 | 4670 | 16384 + 취소 요청 N/A |
| 완료 응답 모델 시간 합계 | 48.831초 | 160.798초 |
| 첨부 제출→종료 | 약154.3초 | 약226.5초 |

토큰은 매 API 응답 사용량 합계이며 중복 문맥을 포함한다. React context 검증 오류를 성공한 모델 응답으로 더하지 않았다. CV 최초 Wiki 오분기 중 내부 GPT 요약 호출도 있었지만 별도 구현 테스트로 집계하지 않는다. 그 경로의 정확한 전체 API/token 합계는 N/A다. 수치 확보를 위한 재실행은 하지 않았다.

## 최종 기본 회귀 및 이전 결과 재사용

모든 코드 수정을 끝낸 뒤 기본 실행기를 **한 번** 실행했다.

```powershell
& scripts/run_core_smoke.ps1 -ResultDirectory docs/code-review/wave19-hotfix/phase04-results/final
```

| 범위 | PASS | FAIL | SKIP | 시간 |
|---|---:|---:|---:|---:|
| Phase 03 여러 그룹의 기존 고유 합계 | 345 | 1 | 1 | 기존 보고서 참조 |
| Phase 03 기본 fast | 78 | 0 | 0 | 6.45초 |
| Phase 04 최종 기본 fast | **79** | **0** | **0** | pytest 4.87초; 프로세스 6.14초 |
| Phase 04 OCR 집중 | 9 | 0 | 0 | pytest 1.25초 |
| Wiki/문서 집중 최종 유효 상태 | 52 | 0 | 0 | 51개 통과 보존 + 수정 후 3개 재검사 |

최종 기본 실행에서 1637개가 deselected 됐다. 전체 345개를 재실행한 결과로 **346 PASS** 같은 합산을 보고하지 않는다. 기본 검사 내 BLOCKED=0, UNVERIFIED=0이며, 제품 검증의 빌드 BLOCKED와 의미 정확성 UNVERIFIED는 별개다. OCR/Wiki 집중 결과는 testcase ID로 중복을 제거하고 수정 후 결과를 반영하면 **56 PASS / 0 FAIL**이다(`final-audit.json`). 신규 테스트는 Wiki 오분기 1개이며 `fast`에 포함됐다. `datetime.utcnow` 기존 deprecation warning 2개는 실패가 아니다.

기존 SKIP은 `test_wiki_symlink_cannot_redirect_writes`의 Windows symlink 생성 불허다. 소스에서 OSError 시 skip하는 조건과 Phase 03 기록을 확인했다. 이번 기본 fast에는 포함되지 않았고 새 PASS로 바꾸지 않았다. symlink 허용 환경의 보안 검증은 여전히 미검증이다.

Phase 03 대비 `content_extract.py`, `attachment_context.py`, `_sidecar_main.py` 및 관련 hotfix 검사 일부의 해시 일치를 `phase03-hash-reuse.json`에 기록했다. 반면 `runtime.py`, `tool_surface.py`, 일부 테스트는 다른 기존 변경으로 해시가 달랐다. 따라서 Phase 03의 에이전트 런타임 결과 전체를 현재 트리에 그대로 인증하지 않는다. 실제 두 제품 턴과 최종 fast가 이번에 실행한 범위다. 문서 경로 수정으로 영향을 받는 레거시 재도입 변이 검사는 집중 실행에서 통과했다.

## 최종 감사: 남은 필수 작업

1. P1: IRIS IDE 파일 열기·활성 편집기 확인 오류와 빈 편집 영역 원인 해결. 설치 플러그인 누락과의 인과관계도 분리 확인.
2. P1: 기본 History embedding과 대형 생성 모델이 같은 Ollama 서버에서 서로 밀어내는 동작 해결. 컨텍스트 검증을 우회하지 말 것.
3. P1: 실제 파일·도구 실행이 없는 구현/검사 완료 보고 방지. 토큰 한도 후 이어쓰기의 완료 판정과 실습 누락 검증 필요.
4. 위 원인 수정 후 실패한 두 실제 시나리오에서 원문 대비 누락, 구문, 빌드·가벼운 실행을 다시 확인해야 한다.

이 결함들은 OCR 언어팩 교체 또는 `import` 오분기 수정만으로 해결되지 않는다. 이번 범위에서 설치/업데이트 변경, 범용 모델 실행 프로필 개발, 생성 예산 변경으로 확대하지 않았다. 보안·권한 검사를 완화하지 않았고 원격 CI·공식 벤치마크는 미실행으로 남겼다.
