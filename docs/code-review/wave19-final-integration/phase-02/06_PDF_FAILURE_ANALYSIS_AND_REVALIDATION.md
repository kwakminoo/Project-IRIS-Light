# PDF 미완료 원인 분석 및 재검증

2026-12-03 KST. 이전 `partial`/`unverified`를 성공으로 바꾸지 않고, 실제 입력·도구·디스크·완료 이벤트를 추적했다. 확인된 시스템 결함 3건을 수정했으나, 동일 원본 PDF와 동일 요청으로 각 1회 재검증한 두 실행 모두 도구를 사용하지 않아 제품 수용 기준은 여전히 FAIL이다. 이번 결과만으로 모델의 일반적인 성공률이나 변경의 평균 효과를 판단하지 않는다.

## React PDF 원인

이전 `product-react-extraction.json`은 71쪽을 추출했지만 모델에게는 16쪽 완전 전달, 1쪽 부분 전달, 55쪽 추가 조회 필요 상태였다. 모델은 범위 조회 없이 Todo 목록 중심의 TSX/CSS 4파일만 저장했다. package.json/index.html/프로젝트 설정과 전체 실습 구현·검증 증거가 없었다. Host의 `partial`은 파일 생성만 확인했다는 뜻이며 전체 요청 성공을 뜻하지 않는다. 기존 Engine은 파일 작업 증거만으로 일반적인 구현 완전성을 판정하지 않고 보수적으로 partial을 기록한다.

문서 전체를 한 번에 전달하지 않는 것은 의도된 예산 정책이다. 문제는 이 요청문에 `PDF`/`content_extract`가 없어서 도구 선택기가 첨부 존재를 고려하지 않고 문서 조회 도구를 deferred로 남겼다는 점이다. 조회 자체가 금지된 것은 아니며 tool_search/describe 경로는 존재했다. 모델은 그 경로도 사용하지 않았다.

## 컴퓨터비전 PDF 원인

이전 `product-computer_vision.json`에서는 44쪽을 전달하고 45쪽을 VISION_FAILED로 기록했다. 원본 SHA256을 확인하고 마지막 페이지를 직접 렌더링한 결과, 텍스트·이미지는 없고 흰 배경 도형만 있는 순백색 페이지였다(`cv-last-page.png`). 추출기는 도형이 있다는 이유로 OCR/vision을 시도하고 빈 출력을 실패로 기록했다. 누락된 실습 코드가 있다는 증거는 없었다.

파일 0개·도구 호출 0회였다는 문제는 빈 페이지와 별개다. 모델이 Python 코드 블록을 출력했을 뿐 host 파일 작성 증거가 없으므로 `unverified` 판정은 올바르다. 당시 입력은 20,233토큰, 생성은 5,944토큰, finish_reason=stop이었다. 컨텍스트 초과, 출력 잘림, 승인 거부 또는 파일 쓰기 도구 오류로 중단된 실행이 아니다.

## 확인된 시스템 결함과 수정

1. **첨부 존재가 도구 선택에서 빠짐**: `tool_surface.assemble_iris_model_tools()`에 내부 선택 힌트를 추가하고 Sidecar가 기존 첨부 문맥 표식을 전달한다. `content_extract`를 예산 범위 안에서 우선 노출한다. 첨부 본문에 들어 있는 도구 이름은 선택 키워드로 사용하지 않는다. 기존 allowed_actions가 제외한 도구를 노출하거나 권한을 추가하지 않는다. PDF 이름이나 특정 수업에 의존하지 않는다.
2. **실행 지침 전달 누락**: 범용 document-workflow 지침은 `iris_agent_memory_nudge.py`의 Memory에 있었지만 현재 Sidecar는 `skip_memory=True`이고 Ollama의 간결한 시스템 프롬프트는 이를 포함하지 않았다. 파일을 실제로 작성해야 한다는 구체적인 안내는 출력 길이 복구 경로에만 있었다. 기존 `requires_file_execution()`이 인식하는 현재 구현 요청에 한해 최초 시스템 지침에 파일 작업·누락 범위 조회·안전한 검증·미완료 보고 조건을 전달한다. 일반 설명 요청, 첨부에만 들어 있는 명령, benchmark에는 이 조건부 지침을 넣지 않는다. 전체 Memory를 다시 자동 주입하지 않는다.
3. **순백색 페이지 오분류**: 기존 PNG 렌더 결과에서 추출 텍스트가 없고 모든 RGB 픽셀이 정확히 255일 때만 `kind=blank`와 명시적인 빈 페이지 설명을 전달한다. 해당 페이지의 OCR/vision 재시도를 생략한다. 근사 임계값을 쓰지 않으며 한 픽셀이라도 254면 빈 페이지로 처리하지 않는다. 판정 범위는 기존 130 DPI/최대 4096px 렌더 결과다. 일반적인 이미지·도형을 읽었다거나 의미를 이해했다고 판정하는 기능은 아니다.

변경 코드: `iris/engine/_sidecar_main.py`, `iris/engine/tool_surface.py`, `iris/knowledge/content_extract.py`. 회귀 검사는 기존 `tests/test_wave19_final_recovery.py`, `tests/test_wave19_document_intelligence.py`에 추가했다. 새 의존성·문서 전용 파서·외부 저장소를 추가하지 않았다. 도구 이름/파라미터/승인 계약과 완료 증거 판정은 유지한다. `page_status.kind=blank`는 선택 메타데이터 확장이며 추후 학습 계약 인계 대상이다. IRIS-Model은 수정하지 않았다.

## CPU 및 Core 검증

- `pdf-contract-red-collected.xml`: 최초 Provider 입력의 조회 도구/구현 지침 누락을 4개 사례에서 재현.
- `pdf-blank-red.xml`: 동일 원본 PDF의 빈 45쪽에서 불필요한 OCR 호출을 재현.
- `pdf-contract-fixed.xml`: 관련 검사 **94 통과, 기존 opt-in 2 skip**. 실제 Core/Sidecar와 scripted Provider를 연결해 최초 wire, 권한 제한, 설명 요청 구분, 거짓 완료 차단을 확인했다.
- `pdf-core-fixed.xml`: **81 통과, 범위 밖 10 제외**. 마지막으로 추가한 한 픽셀 254의 부정 사례도 포함한다. calendar의 기존 datetime.utcnow 경고 2개만 있었다.
- `git diff --check`: 통과. 전체 저장소 테스트는 실행하지 않았다.

첫 `pdf-contract-red.xml`은 pytest의 예약 이름 request를 매개변수로 쓴 수집 오류다. 중간 `pdf-contract-green.xml`의 3개 실패는 검사 harness에 host execution_context/tool_handler를 연결하지 않아 제품 완료 gate를 활성화하지 못한 오류였다. 이를 정상 제품 조건으로 수정했으며 런타임 완료 gate를 완화하지 않았다. 실패 산출물도 보존했다.

## 실제 모델 재검증 조건

`pdf-recheck-resources.json`과 각 product JSON에서 학습 프로세스 없음, GPU/Windows Commit 조건 충족을 확인했다. 기존 GPT-OSS 20B 프로필(131072 context, Q8 KV, Flash Attention, parallel=1, high)을 사용했다. 각 실행의 selection은 VERIFIED다. 원본 PDF SHA256과 기존 사용자 요청은 그대로 유지했고, 임시 DB/Wiki/Core home/workspace의 정상 Qt → Engine → Core → Provider 경로를 사용했다.

각 시나리오 1회, 실제 모델 호출 총 2회다. A/B와 다른 모델은 재실행하지 않았다. 프롬프트를 바꿔 성공할 때까지 반복하거나 정답 파일을 대신 만들어 제품 성공으로 처리하지 않았다.

| 항목 | React 재검증 | 컴퓨터비전 재검증 |
|---|---|---|
| 실행 기록 | product-react-context-fixed.json | product-computer_vision-context-fixed.json |
| 실제 모델 호출 | 1 | 1 |
| Provider 입력 토큰 | 18,056 | 20,278 |
| 생성 토큰 | 4,323 | 5,023 |
| 종료 이유 | stop; 한도 초과 없음 | stop; 한도 초과 없음 |
| 최초 content_extract / write_file 노출 | 확인 | 확인 |
| 조건부 시스템 실행 지침 | 확인 | 확인 |
| 추가 문서 범위 조회 | 0 | 0 (실패/누락 페이지 없음) |
| 실제 도구 호출 / 생성 파일 | 0 / 0 | 0 / 0 |
| Host 최종 상태 | unverified | unverified |
| 제품 수용 기준 | FAIL | FAIL |

React의 최초 발췌 범위는 이전과 같고 추가 조회가 필요한 상태다. 모델은 파일을 만들었다고 답했으나 코드 블록만 반환했다. **이전 partial보다 나아졌다고 주장할 수 없다.** 이번 실행의 상태는 unverified이며 이전 파일 4개를 이번 실행 증거로 재사용하지 않는다. 제품 생성 파일이 없어 파일 기반 typecheck/build는 NOT_RUN이다.

컴퓨터비전은 45쪽 모두 전달되고 failed_pages/additional_read_pages가 비었다. 마지막 페이지는 명시적인 blank이며 OCR/vision 실패가 아니다. 모델은 여전히 도구 호출 없이 8개 Python 코드 블록과 파일 생성 완료 주장을 출력했다. 코드 블록 AST 구문은 통과했지만 실제 파일 생성·실행 증거는 아니다. 학습·가중치 다운로드·카메라 실행은 하지 않았다.

공통적으로 Provider가 반환한 tool_calls가 빈 목록이고 finish_reason=stop이다. 요청된 도구 호출이 host 라우팅이나 승인 단계에서 사라진 기록은 없다. 따라서 이번 재검증의 잔여 증상은 **노출된 도구와 실행 지침을 모델이 사용하지 않은 지침 준수/도구 선택 실패**로 분류한다. 한 번의 관측을 모델 전체 능력의 한계로 일반화하거나 시스템 전체에 결함이 없다는 증명으로 사용하지 않는다. Host의 완료 차단은 정상 작동했다.

검토 근거: `react-context-fixed-validation.json`, `computer-vision-context-fixed-validation.json`. 최종 `pdf-recheck-final.json`에 코드 SHA256과 자원 상태를 기록했다. GPT 모델은 MODEL_UNLOADED, 학습 프로세스 없음, Commit 여유 약 56.2GiB였다.

## 남은 일 및 판정

시스템 연결 결함 3건은 수정·회귀 검증했다. 두 PDF의 사용자 작업 자체는 아직 미완료다. React는 빠진 문서 범위 조회, 전체 실습 파일 및 실행 구성 작성과 빌드 증거가 필요하다. 컴퓨터비전은 실제 파일 작성과 자원 조건을 존중하는 검증 증거가 필요하다. 현재 실패를 GPU_VALIDATION_PENDING으로 바꾸지 않는다.

PRODUCT_READY=false, WAVE2_INTEGRATION_READY=false를 유지한다. 이번 변경으로 모델 학습 준비 전체나 공식 Baseline 완료를 주장하지 않는다. 동일 모델의 자동 재시도 루프, 채팅 코드의 자동 파일 저장, 강제 성공 판정은 추가하지 않았다. 커밋·푸시는 하지 않았다.
