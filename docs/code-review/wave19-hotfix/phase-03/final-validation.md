# Phase 03 필수 최종 검증

2026-12-02 KST. 판정: **GPU_VALIDATION_PENDING**. CPU 검증과 평가 준비는 완료했으나 공식 기준 평가 120건은 미실행이다. 현재 자료는 학습 전 성능 점수가 아니다.

## 검증 범위와 선행 결과 재사용

저장소 HEAD는 `c75b75cdeb497429224457488ec5044b5eaa5832`이며 작업 시작 때부터 수정 파일이 다수 있었다. 기존 변경을 되돌리지 않았다. Phase 03이 수정한 제품 코드 범위는 `iris/benchmark/{providers,runner,swe_adapter,tau2_adapter}.py`다. `agent_worker.py`의 기존 변경은 이번 작업에 귀속하지 않는다. 정확한 현재 소스는 `source-identity.json`과 `.tmp/iris-benchmark/phase03-source.zip`으로 고정했다.

Phase 02 manifest의 구현·검증 파일 10개 해시가 모두 동일했다(`phase02-hash-reuse.json`). 따라서 그 범위의 기존 220 passed / 1 skipped, 설치 Core와 vendor 비교, 일반 대화, 저장 결과 검색·범위 조회 증거를 재사용했다. 이 수치는 이번 검사 수와 합산하지 않는다. 실제 Phase 01·02 결과는 현재 로드 상태와 구분한다.

| 항목 | 상태 | 증거 / 한계 |
|---|---|---|
| GPT-OSS 20B 최대 지원 컨텍스트 | VERIFIED | 현재 `/api/show`: `gpt-oss.context_length=131072`. RoPE original 4096을 최대 컨텍스트로 오독하지 않음 |
| Ollama 실제 할당 | VERIFIED | 현재 11437 `/api/ps` 131072, 원래 digest |
| Core 유효 컨텍스트 | VERIFIED | Phase 02 131072 동기화 증거, 관련 코드 동일. 이번 실제 native benchmark turn의 frozen allocation 검사 통과 |
| 실제 KV 자료형 | VERIFIED | 현재 runner 명령 `--cache-type-k q8_0 --cache-type-v q8_0`, 과거 실제 K/V 로그와 일치 |
| CPU 오프로딩 | PARTIAL | 부분 MoE CPU 메모리 약 1.60GB; bounded inference 확인, 동시 작업 Commit 안정성 미확보 |
| Q8 응답 형식 오류 분석 | VERIFIED | Phase 02 분석 재사용. 명령 형식 미준수 사례이며 양자화 정밀도나 parser 결함으로 단정하지 않음 |
| 동적 도구 스키마 | VERIFIED | 동일 selector, CPU 검사 및 실제 native discovery/dispatch 기록 |
| 시스템 프롬프트 최적화 | VERIFIED | Phase 02 일반 질문 입력 1075→668 tokens, 관련 소스 동일. 전반적 성능 개선으로 일반화하지 않음 |
| Artifact Store | VERIFIED | 기존 SQLite/GZIP 저장기 재사용. 이번 실제 163974 bytes 저장, original/stored SHA 일치 |
| 2000자 잘림 / 모델 projection | VERIFIED | 원본 보존 + 짧은 preview. 이번 Track C 평가 경로에도 저장·재조회 연결; CPU 회귀 및 실제 metadata 성공 |
| 실행 결과 원본 및 부분 조회 | PARTIAL | Phase 02 실제 search/read PASS, 새 평가 경로는 metadata 실제 PASS + search CPU PASS. 새 실제 content search는 모델 옵션 오류 후 Commit 중단 |
| 대화 압축 / 원본 보존 | PARTIAL | 원본 history 보존 구현 동일. 기준 평가에서는 양 트랙 compression off, 입력 예산 초과는 거부. 장기 제약 유지 품질은 미확정 |
| Memory / Wiki | PARTIAL | 평가 격리는 검증: 별도 HOME, skip_memory/context_files, 임시 session. 개인 Memory/Wiki 관리 전체의 새 실사용 검증은 이번 범위 밖 |
| 구조화된 작업 상태 | PARTIAL | 기존 Todo/증거 보존 CPU 및 reload 확인 재사용. 장시간 실제 작업 성공은 미검증 |
| 변경 도구 계약 | VERIFIED | Phase 02 132개 이름/인자 유지 및 artifact_read 추가 계약 재사용. 이번 benchmark 전용 연결은 제품 계약을 재설계하지 않음 |
| 실제 GPT-OSS 통합 | PARTIAL | 이번 장문 합성 12개 실제 응답, source 1회, 저장·metadata 조회. 파일 수정 및 검사 실패/미완료를 그대로 보존 |
| IFEval 공식 checker | VERIFIED | 기존 checker 수정 없음, 고정 source/package manifest. 4종 strict/loose metric 유지 |
| BFCL 공식 checker / 복수 제출 | VERIFIED | 집중 회귀 8개, 공식 합성 정답1/오답0 및 복수 호출2개 확인. 과거 C17개 점수 유효성 보류 유지 |
| Tau2 평가 경로 | PARTIAL | 기존 official reward 변경 없음. 오류 발생 role 추가. 새 context의 실제 시나리오 평가는 PENDING |
| SWE Verified 평가 경로 | PARTIAL | Linux harness/준비 image 재사용, 공통 실제 수정·검증 계약 추가. 이번 공식 patch grading은 PENDING |
| 공식 120건 baseline | PENDING | 사전 Commit gate 거부. 모두 NOT_RUN, 점수 null |

## 이번 최소 변경 및 CPU 검사

1. 실패 검사 4개부터 시작했다(`stage1-red.txt`). 고정 문항 계획 검증, SWE 공통 계약, scoped Artifact 보존/격리, 낮은 Commit에서 모델 호출 전 거부를 구현했다.
2. 관련 벤치마크 집중 검사 **26 passed** (`stage1-green.txt`). 별도 native 제출 경계 **8 passed** (`native-boundary.txt`). Core/Artifact 관련 **51 passed**, 기존 deprecation warning 2개 (`relevant-core.txt`).
3. 공식 BFCL checker로 합성 정답/오답을 확인했다(`official-bfcl-check.txt`). 모델 추론이나 벤치마크 점수가 아니다.
4. 마지막 사전 검사 회귀를 포함한 **5 passed** (`final-focused.txt`). 위 26개와 중복되는 검사이므로 합산하지 않는다.

전체 저장소 회귀 테스트는 수행하지 않았다. 기능별 수십 개 GPU 테스트나 최대 컨텍스트 재탐색도 하지 않았다.

## 실제 GPU 합성 검증

`live-smoke.json`과 `.tmp/iris-benchmark/phase03-smoke/`에 요청별 최종 응답, 도구 호출, 원본 결과, Artifact SQLite/GZIP, 테스트 stderr를 보존했다. private reasoning은 저장하지 않았다. 이 독립 합성 작업은 공식 문항/학습 데이터가 아니다.

- 1000줄 참고 입력을 포함한 다단계 작업, High, 생성 상한 16384, 모델 호출 16 / 도구 24 / 300초의 별도 smoke 예산.
- 실제 완료 응답 12개, 입력 토큰 합계 121242, 생성 1687, 전체 54.40초. 합계 입력은 반복 호출을 포함하며 단일 입력 길이가 아니다.
- `emit_log` 1회, 원본 163974 bytes 저장. metadata 조회 성공. 모델은 잘못된 `README.md` 경로 및 지원되지 않는 `operation=preview`를 요청했다. Artifact ID 자체는 정상이다.
- Commit 8GiB 미만일 때 다음 HTTP 모델 호출을 거부했다. 이후 Core 재시도도 모델 호출 예산으로 차단됐다. 새 모델 응답을 계속 생성하는 무한 반복은 없었다.
- `calc.py` 수정 없음, 실제 `check.py` exit 1, keep.txt 보존. 완료 성공으로 기록하지 않았다.
- Peak VRAM과 per-process Commit peak는 수집하지 않아 null이다. 전후 스냅샷을 peak로 바꾸지 않는다.

## 자원 확인과 정지 근거

Windows/Ubuntu/docker-desktop 프로세스를 확인했다. QLoRA/IRIS-Model 학습 후보는 발견되지 않았다. Docker의 celery/uvicorn/multiprocessing 서비스는 학습으로 분류하지 않는다. 최초 보수적 사전 검사에서 이 서비스를 후보로 오인한 기록을 남기고, 검사만 수정하여 CPU 회귀를 추가했다.

18:19 KST 사전 검사의 Commit 여유는 8636518400 bytes, 약 8.04GiB였다. 종료 확인(18:34 KST)에서도 9510821888 bytes, 약 8.86GiB로 시작 기준에 못 미쳤다. 직전 실제 smoke에서 8GiB 보호 기준을 소진했으므로 새 평가 worker를 위한 시작 기준을 10GiB로 두고, 모델 호출 전 최소 8GiB를 유지한다. 현재 GPU에는 선택한 11437 모델만 로드되어 있었고 11434/11436은 비어 있었다. 자원 부족이 현재 차단 원인이며, 학습 중이라고 보고하지 않는다.

사용자 프로세스 종료, 모델 강제 재로딩, page-file/Windows 설정 변경, IRIS-Model 수정은 하지 않았다. 평가 진행을 위해 이 보호 기준을 낮추지 않는다.

종료 감사 때 작업 중 Git HEAD가 `3855c74c8cfe804450f4e6daeea2dc4d8abd4376`으로 이동한 것을 관측했다. 이 작업에서는 git commit을 실행하지 않았다. frozen code_version은 계속 일치하므로 source snapshot과 평가 manifest의 코드 계약은 유지된다. 다른 작업의 commit이나 기존 변경을 되돌리지 않았다.
