# Wave 1.9 Hotfix — Phase 01 결과

2026-12-02 KST. 기준 커밋 `c75b75c` (`wave1.8_bench`). **이 PC에서 GPT-OSS 20B의 131,072 컨텍스트를 실제 확보했다. 선택 설정은 Q8 K/V + Flash Attention + Parallel 1이다.** 최대 106,014 입력 토큰의 실제 IRIS Core 도구 작업과 반복 언로드/재로딩을 통과했다. 장시간 무중단 운영이나 모든 장문 문제의 정답을 보장하는 결과는 아니다.

검증된 서버는 `http://127.0.0.1:11437`, OpenAI 호환 주소는 `/v1`이다. 기존 11434 원본 서버, 11436 복구 서버와 모델 가중치를 보존했다. **기존 일반 실행의 기본 주소 11434 및 기본 모델 gemma4:e2b를 전역 변경하지 않았다.** 아래 전용 실행 명령을 사용해야 이 검증된 서버를 이용한다.

## 1. 최종 계약

| 구분 | 최종 확인 |
|---|---|
| 모델 / 양자화 | `gpt-oss:20b` / 가중치 MXFP4, 변경 없음 |
| 모델 digest | `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe` |
| `/api/show` 모델 최대 | **131,072** |
| 서버 설정 / `/api/ps` 할당 | **131,072 / 131,072** |
| runner | `llamacpp`, `n_ctx=131072`, `n_seq_max=1`, 슬롯 1 |
| 실제 K/V / FA | **K q8_0, V q8_0 / enabled** |
| IRIS Core / Agent 유효값 | **131,072 / 131,072**; Core compressor 실제 객체 확인 |
| UI | 실제 할당 **131,072**, IRIS 유효 **131,072**, 광고 최대와 별도 표시 |
| 추론 / 벤치마크 생성 예약 | High / **16,384** — reasoning·본문·도구 인자 전체 |
| 안전 여유 / 입력 예산 | **4,096 / 110,592**; system·schema·history·tool results 포함 |
| 일반 채팅 | 기존 생성 예약 8,192 유지, 스키마 전 입력 상한 118,784 |
| Parallel / Max Loaded Models | 1 / 1 |
| Cloud fallback | 실험 경로 OFF, 서버 `OLLAMA_NO_CLOUD=1`; 외부 네트워크 없는 Core worker |
| CUDA | 서버와 실제 runner의 `CUDA_MODULE_LOADING=EAGER` 확인 |
| CPU 오프로딩 | **있음**. Q8 자동 배치에서 일부 MoE 텐서가 시스템 메모리로 이동 |

[최종 프로필](verified-profile.json), [최종 서버·runner 환경변수](process-environment-final.json), [최종 상태](environment-after.json), [최종 runner 로그](final-runtime/server.stderr.log), [Core 객체](core-state.json), [UI 증거](131072-q8_0/context-tooltip.png).

## 2. 32K의 최초 원인과 64,000의 역할

이력의 순서는 다음과 같다. 새 실측과 과거 기록을 구분한다.

1. 초기에는 사용자 `OLLAMA_NUM_PARALLEL=5`, context 환경변수 없음, 과거 실측 4,096이었다.
2. Wave 1.8 Hotfix 3에서 Parallel 1 / 65,536으로 올렸으나 두 번의 CUDA warmup에서 `MUL_MAT failed` / `shared object initialization failed`가 발생했다. 25/25 레이어·F16 KV 할당 로그 이후 실패했다.
3. 당시 32,768로 낮추자 짧은 응답과 Sidecar READY가 성공하여 복구 기준값으로 선택됐다. **32K는 최대 지원값이나 현재 하드웨어 한계가 아니라, 당시 초기화 실패에 대한 보수적 fallback이다.** 당시 실패를 컨텍스트 메모리 자체의 확정 원인으로 소급 단정하지 않는다.
4. 이후 EAGER 실행·Harmony 파서 복구·사용자의 페이지 파일 설정 후에도 복구 서버와 벤치마크를 동결하기 위해 32K가 유지됐다.

근거: [당시 최초 변경 기록](../../wave18-hotfix3/final-patch-phase01-runtime-token.md), [복구 2차](../../wave19/recovery-02/README.md), [복구 5차 인수인계](../../wave19/recovery-05/final-handoff.md).

64,000은 서로 다른 의미로 사용됐다.

- `setup_protocol.HERMES_MIN_OLLAMA_NUM_CTX`와 guard는 Core 초기화/최소 컨텍스트 검사에 필요한 설정을 보장한다. 설치된 현재 config의 `model.ollama_num_ctx=64000`은 다른 기본 모델(gemma4:e2b)의 설정이며 **실제 서버 할당 증거가 아니다**.
- Core는 이 설정으로 compressor를 64,000에 clamp할 수 있다. 현재 Sidecar는 `/api/ps`를 보고 131,072로 재설정한다. 실제 객체에서 threshold가 **54,400 → 98,304**, window가 **64,000 → 131,072**로 갱신됐다.
- 기존 `/api/chat` 직접 경로의 `OLLAMA_CHAT_CONTEXT_CAP=64000`은 실제 `options.num_ctx`를 강제하여 큰 runner를 다시 작게 만들 수 있었다. 이번 수정은 **로컬의 정확한 `gpt-oss:20b`만** 실제 관측값을 사용한다.
- 일반 Sidecar 도구 선택의 8,192는 도구 설명 노출 예산이다. 서버 context 상한이 아니다. Native Gateway의 64,000은 이력 문자 수 제한이다.
- `/v1/chat/completions`는 요청별 `num_ctx`를 보장하지 않는다. Sidecar는 무효한 num_ctx 주입을 계속 제거하며, 서버 설정과 실제 관측값을 분리한다.

Ollama도 context 설정과 실제 `ollama ps` 할당/오프로딩 확인을 구분한다. [공식 context 문서](https://docs.ollama.com/context-length). 환경변수 변경은 이미 실행 중인 프로세스에 소급 적용되지 않는다. [공식 FAQ](https://docs.ollama.com/faq).

## 3. 현재 하드웨어와 메모리 실측

작업 시작 관측 시점은 약 15:29 KST다. 과거 보고서 수치를 현재 상태로 재사용하지 않았다.

| 항목 | 현재 측정 |
|---|---|
| GPU | RTX 5070 Ti, 총 16,303 MiB, 시작 사용량 약 1,798 MiB |
| 드라이버 / CUDA 드라이버 지원 | 610.88 / 13.3, CUDA compute 12.0, 설치 payload `cuda_v13` |
| CPU / RAM | Ryzen 7 9700X, 24 GiB × 2 DIMM; OS usable 약 47.06 GiB |
| 시작 가용 RAM | 약 21.54 GiB |
| 시작 Commit / Limit / 여유 | 49.79 / 79.06 / **29.27 GiB** |
| 페이지 파일 | 현재 할당 32 GiB, 설정 초기 32768 MiB / 최대 49152 MiB |
| 시작 C: 여유 | 약 191.29 GiB |
| WSL | 실행 배포판 docker-desktop, 약 903 MiB used, 542 MiB buff/cache, swap 사용 0 |
| Docker | 기존 forecity 4개 컨테이너만 관측. 합계 약 298 MiB. 중지하지 않음 |
| IRIS-Model 학습 | Windows 프로세스, GPU 목록, 실행 WSL/Docker에서 실제 학습 프로세스가 관측되지 않음 |
| 종료 자원 snapshot (16:07 KST) | 가용 RAM 약 19.42 GiB, Commit 여유 약 **12.29 GiB**, 디스크 약 191.26 GiB |

[시작 snapshot](environment-before.json), [하드웨어·페이지 파일·사용자 환경](hardware-config.json), [종료 snapshot](environment-after.json). WDDM에서 프로세스별 GPU 메모리는 N/A인 경우가 있어 Peak VRAM은 GPU 전체 사용량의 약 1초 간격 표본이다. 1초보다 짧은 호출은 가까운 표본을 포함하므로 정밀 계측기의 절대 peak와 같다고 주장하지 않는다.

사용자 프로세스, WSL, Docker, 학습 작업을 종료하지 않았다. 이 작업에서 생성한 실험 서버만 PID·실행 파일을 대조한 뒤 정상 API 언로드와 서버 정리를 수행했다. 페이지 파일·드라이버·시스템 메모리 설정을 변경하지 않았다.

## 4. 백엔드 지원과 실행 증거

복구 Go 서버 `0.40.15-iris-parser1`를 그대로 사용했다. 서버 SHA256은 `5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987`, 기반 소스 commit은 `02480ca2a47153e1f9c31cbe1e05536da97ce1ba`다. Harmony patch를 수정하거나 우회하지 않았다.

로컬 소스 `.tmp/iris-benchmark/ollama-recovery-source/llm/server.go`의 `NewLlamaServer`가 `KvCacheType()`을 읽고, `llm/llama_server.go`가 `--cache-type-k/v`와 Flash Attention 인자를 실제 runner에 전달한다. 모델 metadata의 최대 context를 넘는 요청은 소스에서 clamp한다.

실제 native payload는 `FA_QUANTS=q4_0-q4_0,q8_0-q8_0,f16-f16,bf16-bf16`, `BLACKWELL_NATIVE_FP4=1`을 출력했다. 지원 검사를 제거하지 않았다. [native payload hash가 기존 복구와 동일함](native-payloads.json).

| 로그 항목 | 128K Q4 | 128K Q8 |
|---|---:|---:|
| n_ctx / n_seq_max | 131072 / 1 | 131072 / 1 |
| K / V | q4_0 / q4_0 | q8_0 / q8_0 |
| main KV | 864 MiB | 1,632 MiB |
| sliding-window 보조 KV | 5.06 MiB | 9.56 MiB |
| Flash Attention | enabled | enabled |
| 레이어 로그 | 25/25 GPU | 25/25 GPU |
| 세부 배치 | MoE CPU overflow 없음; host buffer는 존재 | 2개 레이어의 일부 MoE overflow, CPU 사용 |
| 대표 `/api/ps` size / size_vram | 13,070,908,782 / 동일 bytes | 14,393,330,889 / 12,792,511,854 bytes |

Q8의 `25/25 layers`는 모든 텐서가 GPU에 있다는 뜻이 아니다. 자동 fit 로그의 overflowing 부분과 `/api/ps`의 약 1.49 GiB CPU 차이를 함께 기록한다. [Q4 로그](131072-q4_0/server.stderr.log), [Q8 로그](131072-q8_0/server.stderr.log).

F16의 128K main KV 예상은 3,072 MiB로 Q8보다 약 1.41 GiB 크다. Core 장문 검사 중 Commit 여유가 7.13 GiB까지 내려갔으므로 추가 오프로딩·prompt-cache 증가를 고려한 안전 여유가 충분하다고 판정하지 않았다. **F16은 실행하지 않았으며 OOM으로 실패했다고 기록하지 않는다.** 128K가 성공하여 96K/64K fallback 실험도 불필요했다.

## 5. 실제 추론과 품질 비교

공식 벤치마크 문항을 사용하지 않은 독립 SHA256 합성 레코드 3,316개에 시작·중간·끝의 서로 다른 값을 넣었다. [합성 데이터 manifest](synthetic-104000-manifest.json). 동일 텍스트, seed 123, temperature 1, top_p 1, High, 생성 한도 16,384를 Q4/Q8에 사용했다. seed 결정론이나 통계적 우열까지 입증한 것은 아니다.

활성 llama-server의 실제 `/tokenize`로 원문 **104,046 tokens**를 측정하고 framing·schema 여유를 먼저 확인했다. 실제 전송 후 Ollama usage의 prompt count도 입력 예산 110,592 이내인지 검사했다. 128K 입력을 그대로 보내지 않았다.

| 검사 | Q4 | Q8 |
|---|---|---|
| 짧은 한국어 산술 대화 | 성공, 90 input / 213 output, 3.35초 | 성공, 90 / 198, 2.89초 |
| 장문 시작·중간·끝 검색 | 세 값이 응답에 모두 존재 | 세 값 정확 |
| JSON-only·키 순서·합계·flag 제약 | **실패**: JSON 앞에 설명이 붙음 | **통과** |
| 장문 검색 요청 tokens / 시간 | 104,165 / 629, 33.02초 | 104,165 / 362, 31.02초 |
| 장문 이후 실제 도구 호출 | **실패**: tool-like JSON만 content로 반환 | **실제 호출 성공**, 인자 3개 정확 |
| 도구 요청 tokens / finish | 104,203 / 1,029, stop | 104,203 / 654, tool_calls |
| 도구 반환 후 추론 | 호출이 없어 실행 안 함 | 104,270 / 18, stop; receipt 정확히 포함 |
| 도구 반환 후 정확한 bare-string 형식 | 미실행 | **실패**: receipt를 JSON으로 감쌈 |
| unload/reload + 산술 | 2회 성공 | 2회 성공; 이후 cold home·최종 서버 재기동도 성공 |
| 장문 검색 Peak VRAM | 15,781 MiB | 15,785 MiB |
| 장문 검색 최소 Commit 여유 / RAM 여유 | 11.05 / 18.63 GiB | 10.53 / 17.89 GiB |

Q4는 할당·추론 자체는 성공했지만 이 장문 도구 문제에는 적합하지 않았다. Q8을 선택하되 형식 오류를 숨기지 않는다. 각 문제를 한 번 비교했으므로 일반 품질 점수나 속도 우열로 확대하지 않는다. JSON의 개별 `status=PASS`는 HTTP 추론 완료 검사이며, 품질 판정은 `*-quality.json`에 별도 기록했다. [비교 JSON](comparison.json), [21개 호출 계측 CSV](metrics.csv).

### 실제 설치된 IRIS Core 파일·명령 작업

Q8에서 독립 작업 디렉터리의 invoice를 읽고 total을 계산·저장한 뒤, 세 archive 값과 파일에서 읽은 receipt를 report.txt에 저장했다. 마지막으로 실제 Python subprocess가 두 저장 파일을 독립 검증했다.

- 실제 입력 **104,869–106,014 tokens**, 모델 **7회**, 업무 도구 **5회**, 약 **48.45초**.
- 도구 순서: `read_invoice → write_total → write_report → write_report → verify_invoice`. report 재작성 한 번도 원본 기록에 포함했다.
- 모든 모델 요청의 생성 상한 16,384. 개별 generated tokens / finish reason / 시간 / Peak VRAM / RAM·Commit은 [core-live.json](131072-q8_0/core-live.json)에 있다.
- 실제 두 파일과 검증 명령 결과 PASS. 최소 Commit 여유 **7.13 GiB**. 모델의 “DONE” 텍스트만으로 성공 판정하지 않았다.
- 모델에게 허용된 도구는 이 독립 디렉터리의 고정 작업뿐이었다. 새 agent/추론 엔진을 만들지 않고 설치된 Core·기존 benchmark worker·native tool dispatch를 사용했다.

일반 home와 IDE Sidecar도 실제 모델 응답을 받았다(각 470/83, 626/173 input/output). Native `/api/chat`은 79/48이며 131,072 할당을 유지했다. [surface 결과](131072-q8_0/surfaces-live.json). 전체 IDE 화면에서 복잡한 편집 UX를 자동 조작한 결과와는 구분한다.

## 6. 최소 구현 변경

1. `iris/infrastructure/ollama_client.py`: 서버 기본값으로 preload한 뒤 `/api/ps`를 관측하는 공유 메서드. 로컬 GPT-OSS 20B 직접 채팅은 관측값을 유지하고 기존 일반 생성 예약을 적용한다. 다른 모델의 64,000 정책은 유지한다.
2. `iris/engine/_sidecar_main.py`: 일반 로컬 GPT-OSS cold load를 context snapshot보다 먼저 수행한다. 도구 후속 호출을 포함해 매 요청 직전에 할당 변경/관측 실패를 검사한다. 확인된 로컬 GPT-OSS에서만 Core 초기화에 공개 dummy 식별자 `ollama`를 전달하여 클라우드 자격증명 의존을 없앤다.
3. `iris/benchmark/providers.py`: worker의 preflight와 실제 token usage 검사에 공통 `input_budget()`을 사용한다. 고정 1,024 margin이 128K에서 과소 예약하던 문제를 수정했다. 32K 기존 산술은 동일하다.
4. `iris/benchmark/agent_worker.py`: 초기 Core 설정을 동결 profile의 할당값에 맞춘다. Core의 64K 초기화 floor는 유지하며, 유효값은 이후 실제 서버 관측으로 정한다.
5. `tests/test_wave19_hotfix_phase01.py`: 새 계약 검사 10개. GPU 실험·재실행·UI 검증 스크립트와 결과는 이 디렉터리 안에만 추가했다.

Core vendor/설치 파일 변경은 필요하지 않았다. 조사한 Core 초기화·metadata·compressor·custom provider 파일은 설치본과 vendor SHA256이 일치한다. [Core 설치 감사](core-installation.json). 설치용 Setup Protocol을 시스템 프롬프트에 넣지 않았으며 기존 compact product prompt 경로를 유지했다.

최초 작업 트리에 이미 있던 execution-history 변경은 보존했다. [시작 상태](pre-existing-status.txt), 원본 diff 백업 `.tmp/iris-benchmark/wave19-hotfix-pre-existing-worktree.patch`.

## 7. 단계별 회귀와 UI 검증

- 단계 1: [128K 미관측 실패 계약](stage1-before.json) → Q4/Q8 실제 allocation·추론·reload 검사.
- 단계 2: [7 failed / 1 passed](stage2-before.txt) → [34 passed](stage2-after.txt), [관련 Core 60 passed](core-checks.txt), 실제 Core 장문 파일/명령 PASS.
- 실제 일반 cold-turn에서 키 없는 Core 초기화 실패 발견 → [실패 계약](local-credentials-before.txt) → [19 passed](local-credentials-after.txt) → 실제 home/IDE PASS.
- 최종 관련 provider [32 passed](final-provider-checks.txt), context/기존 execution capture [39 passed](final-context-checks.txt). 실행한 관련 검사 합집합은 **102개**, 중복 실행 횟수를 더하지 않았다. [수집 목록](test-inventory.txt).
- [Core smoke](core-smoke.txt): **5 ran / 0 failed**. 단 legacy MCP 진단에 `OSError 22`, `mcp_tools=null` 경고가 있어 이를 MCP 전체 정상 판정으로 사용하지 않는다. 실제 native 도구 작업은 위 별도 live 검사로 검증했다.
- `git diff --check` 통과. 과거 Wave 1.9 / Wave 1.8 Hotfix 3 / vendor 추적 파일에 신규 변경 없음. [235개 파일 hash 기준선](historical-results-hashes.json) 중 234개가 동일하며, 실행 중인 recovery-02 서버 stdout 로그 한 파일에는 상태 조회 접근 기록만 추가됐다. 원본 내용이 그대로인 prefix임을 해시로 검증했다. **기존 benchmark 결과는 변경 없음.** [보존 검사](historical-results-verification.json).
- 실제 MainWindow의 context gauge 경로를 현재 `/api/ps`와 연결한 격리 test-mode GUI에서 검증했다. [UI 실행 결과](131072-q8_0/ui-live.json), [HTML](131072-q8_0/context-tooltip.html), [이미지](131072-q8_0/context-tooltip.png). 숫자만 하드코딩한 UI 대체물이 아니다.
- UI 보조 스크립트의 `QApplication([])` 초기화 문제를 `QApplication(sys.argv)`로 해결했다. 앱 자체 startup smoke는 통과했다. 보조 스크립트 serialization/import 초기 실패를 모델 장애로 집계하지 않았다.

## 8. 재실행

프로젝트 루트의 PowerShell에서:

```powershell
# 검증된 전용 서버 시작 또는 검증 후 재사용
& .\docs\code-review\wave19-hotfix\phase-01\start-verified.ps1

# 이 주소를 사용하는 GPT-OSS 전용 IRIS 세션 시작
& .\docs\code-review\wave19-hotfix\phase-01\start-verified.ps1 -LaunchIris
```

서버 script는 binary/native payload hash, live process 환경, 실제 model digest/context, Q8 K/V·FA 로그를 확인한다. 소유하지 않은 포트나 다른 서버의 모델이 발견되면 종료/강제 unload하지 않고 실패한다. 기존 사용자·시스템 환경변수를 128K로 덮어쓰지 않는다. [cold server 재기동 검증](verified-launcher-cold.txt), [재기동 후 실추론](final-runtime/verified-short.json).

`-LaunchIris`는 현재 fallback chain이 없거나 꺼져 있는지 확인하고, GPT-OSS 선택/High만 저장한 뒤 해당 프로세스의 Ollama 주소를 11437로 지정한다. **이 세션은 GPT-OSS 전용으로 사용한다.** 다른 모델은 기존 일반 실행/서버를 사용한다. 전체 UI 앱 실행 분기는 이번 작업에서 실제 사용자 앱으로 띄우지 않았으며, 서버 재기동과 동일 주소의 Core/UI 경로를 따로 검증했다. 기존 기본 실행 파일만 다시 열면 11434 설정을 쓰므로 자동으로 128K가 적용된다고 주장하지 않는다.

## 9. 남은 문제와 제한

[별도 잔여 감사](remaining-work.md), [기계 판독 감사](final-audit.json)를 참고한다. 주요 제한은 Q8의 bare-string 형식 오류, 일부 CPU 오프로딩, 최대 106,014 입력까지의 표본 검증, 좁은 VRAM 여유, 장시간 stress 및 전체 IDE GUI 업무 미검증이다. 이 결과로 공식 benchmark readiness를 해제하지 않는다.
