# Wave 1.9 Hotfix Phase 04 — OCR 복구

검증일: 2026-12-02 KST. 기준 HEAD: `c75b75cdeb497429224457488ec5044b5eaa5832` 및 기존 미커밋 작업 트리. Phase 01~03 보고서는 보존했다.

## 결론과 원인

기존 한영 혼합 OCR 실패는 이 호스트의 **한글 traineddata 문제**였다. 같은 원본 이미지, 렌더링, Tesseract 실행 파일, `kor+eng` 설정에서 한글 언어 파일만 교체하자 기대 문자열을 보존했다. 이미지·기대값·제품 OCR 소스는 수정하지 않았다. 따라서 저장소 코드만 다른 컴퓨터에 배포하면 자동으로 복구되는 변경은 아니다.

| 항목 | 복구 전 | 복구 후 |
|---|---|---|
| 기대 문자열 | `검증 CODE 7284` | 동일 |
| 추출 결과(공백 제거) | `[쪽1]4SCODE7284` | `[쪽1]검증CODE7284` |
| 원래 혼합 OCR 검사 | FAIL | PASS |
| 동일 pytest 사례 소요 시간 | 0.207초 | 0.150초 |
| 영어 사례 | PASS | PASS |

시간은 JUnit의 동일 사례 단회 측정이며 성능 벤치마크나 통계적 개선 주장이 아니다. 영어 첫 실행에는 초기화 비용이 포함될 수 있다. 직접 실행 진단의 0.120초는 위 pytest 시간과 측정 범위가 다르다.

## 재현과 환경

- 실패 위치: `tests/test_document_contracts.py::test_real_ocr_matches_synthetic_image_tokens[검증 CODE 7284-True-검증CODE7284]`.
- 원본 Fixture: Malgun 80px, 1200×260 이미지 → 650×250 PDF의 이미지 영역 → 130 DPI, 1174×452 렌더. 원본 글자는 육안으로 분명하다. 합성 PDF와 렌더 이미지는 `phase04-results/ocr-original-*`에 보존했다.
- Tesseract: `C:\Program Files\Tesseract-OCR\tesseract.exe`, `5.4.0.20240606`.
- 실제 데이터 디렉터리: `C:\Users\kwakm\AppData\Local\iris\tesseract\tessdata`.
- 기존 kor: 15,317,715바이트, SHA256 `9520bfe9e3cfc38d4a808e036b0287c88a1d37fb80b9a0a23928ddccdd20595b`.
- eng: 4,113,088바이트, SHA256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. 변경 없음.
- 기존 kor 실행은 요청하지 않은 `chi_tra` 로딩 실패도 출력했다. OEM 1 및 사전 비활성화만으로 해결되지 않았다. 기존 파일의 정확한 배포 버전·손상 원인은 확인하지 못했다.

## 최소 수정

공식 [tessdata_fast의 kor.traineddata](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/kor.traineddata)를 별도 임시 디렉터리에서 검증한 후 활성 kor 파일을 원자적으로 교체했다. [Tesseract 공식 설명](https://tesseract-ocr.github.io/tessdoc/Data-Files.html)은 fast 데이터를 LSTM 기반 실사용 데이터로 안내한다. 새 파일의 크기와 해시를 고정 기록해 이동 가능한 URL에만 의존하지 않는다.

- 새 kor: 1,677,415바이트, SHA256 `6b85e11d9bbf07863b97b3523b1b112844c43e713df8b66418a081fd1060b3b2`.
- 이전 파일 백업: `C:\Users\kwakm\AppData\Local\Temp\iris-phase04-baseline-g5g48rr3\ocr-language\kor.traineddata`.
- `phase04-results/language-diagnostic.json`: 동일 이미지의 정상 출력·파일 해시·진단 시간.
- 엔진, 설치/업데이트 기능, Fixture, 정답, 후처리, OCR 정책은 변경하지 않았다. 정답 치환이나 문서별 분기는 추가하지 않았다. 원인 확인 후 조합 탐색을 중단했다.

`content_extract.py`의 130 DPI, 긴 변 4096 제한, `kor+eng`, 기본 PSM→비어 있으면 PSM 6, 취소/시간 예산, 페이지 상태 및 기존 Vision 경로를 그대로 유지했다. 불확실한 OCR의 `quality=unverified`도 유지한다. 추출 정책 변경이 없으므로 캐시 형식은 바꾸지 않았다. 실제 검증은 새 프로세스·새 첨부 저장소로 수행해 이전 프로세스의 추출 캐시를 재사용하지 않았다. 다른 실행 중인 세션의 기존 OCR 캐시는 자동 갱신되지 않는다.

## 집중 검증

| 단계 | 결과 | 증거 |
|---|---|---|
| 기존 실패 재현 | 1 PASS / 1 FAIL, 0.806초 | `ocr-before.xml` |
| OCR·스캔·혼합·회전·취소·부분 실패 | 9 PASS / 0 FAIL / 0 SKIP, 1.222초 | `ocr-focused.xml` |
| 실제 요청에서 발견한 Wiki 오분기 재현 | 1 FAIL | `wiki-route-before.xml` |
| 문서/Wiki 관련 집중 검사 | 51 PASS / 1 FAIL, 4.726초 | `wiki-route-focused.xml` |
| 신규 회귀와 원래 OCR 2개 최종 재검사 | 3 PASS, 0.503초 | `wiki-route-final.xml` |

Wiki 집중 실행의 1 FAIL은 새 테스트 작성 중 기존 `quality` assertion을 잘못 옮겨 생긴 NameError였다. 즉시 원래 OCR 검사로 돌려놓고 영향받은 3개만 재실행했다. 실패 XML도 삭제하지 않았다. 기존 안전·권한 및 레거시 차단/변이 검사 결과는 집중 실행에 포함되어 통과했다.

## 실제 제품 검증 중 발견해 수정한 문서 경로 회귀

첨부 요청의 “필요한 import 확인”을 `wiki_save_intent.py`가 Wiki 저장 명령으로 해석해 구현을 시작하지 않았다. `import` 단어는 명시적인 Wiki 목적지가 있을 때만 저장 의도로 처리하도록 한 줄을 수정했다. 실제 한국어 요청·영어 코드 import 설명은 일반 첨부 경로로, 명시적 Wiki import와 한국어 첨부 저장은 기존 경로로 보내는 회귀 1개를 추가했다. 별도 기능이나 의도 분류 추상화는 만들지 않았다.

이 수정 후 최신 소스로 실제 앱을 재시작했다. 같은 이미지 PDF 요청이 Wiki 저장 대신 첨부 추출 및 GPT-OSS 에이전트 호출로 진행함을 확인했다. 전체 구현 성공 여부는 `10_FINAL_VALIDATION_REPORT.md`에서 별도로 판정한다.
