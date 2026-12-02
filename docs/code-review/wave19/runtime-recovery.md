# Wave 1.8 Runtime Recovery — 2026-12-02 KST

> 후속 복구는 [recovery-02](recovery-02/README.md), 최신 실행과 범위는 [recovery-04](recovery-04/README.md)에 있다. 아래는 원래 서버에서 실패를 조사한 당시 기록이며 현재 복구 프로필의 상태와 구분한다.

## 결론

**PARTIAL.** 원래 11434 서버의 모델 재로딩에서 CUDA 오류를 재현했다. `CUDA_MODULE_LOADING=EAGER`를 적용한 별도 진단 서버 11435에서는 두 차례 unload/reload와 실제 High 추론이 성공했고, 이를 관측 프로필의 순차 pilot에 사용했다. 영구 복구 또는 목표 프로필 전체 적용을 입증한 것은 아니다.

기준 HEAD는 `1ef693859ad9ab3f2c124ea03bc56102953b68fa`. 시작 작업 트리는 깨끗했다. 기존 Phase 01/02/03 문서와 Obsidian 기록을 검토했고 기존 수정은 재구현하지 않았다. 환경 원본은 [environment-before.json](environment-before.json), 이전 실패 증거는 [runtime-log-before.txt](runtime-log-before.txt)다.

## 관측과 원인 구분

- Ollama 0.40.15, RTX 5070 Ti 16,303 MiB, NVIDIA 610.88/CUDA 13.3, GPT-OSS 20B MXFP4.
- 모델 digest: `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`.
- 시작 시 약 48 GB RAM 중 약 18 GB 가용. Windows Commit은 67,676,418,048 / 68,839,923,712 bytes로 여유가 약 1.16 GB였다. pagefile 할당 17,465 MiB. 실제 RAM 여유와 Commit 여유는 다르다.
- 초기 짧은 High 응답은 성공했지만 메인 서버 unload 후 reload가 HTTP 500으로 실패했다. `MUL_MAT failed` 및 `shared object initialization failed`는 모델 추론 점수가 아닌 Provider 실패다.
- 실패 로드의 CPU host buffer와 성공 로드의 CUDA_Host pinned buffer 차이를 확인했다. Commit 부족과 CUDA 초기화의 연관성은 의심되지만 단일 원인으로 입증하지 않았다.
- EAGER 서버의 최초 GPU discovery는 약 94초. 이후 두 번의 unload/reload + `READY`는 각각 약 9.10초, 8.12초였다. 원본은 [runtime-probes.jsonl](runtime-probes.jsonl).
- [Ollama 공식 이슈 #17380](https://github.com/ollama/ollama/issues/17380)에 유사 오류와 EAGER 우회 관측이 있다. 이는 이 PC의 원인 확정이나 영구 해결 보증이 아니다.

## 실제 프로필과 목표 차이

| 항목 | 실제 관측 | 목표 충족 |
|---|---|---|
| context | `/api/ps` 32,768, runner `-c 32768` | 예 |
| Parallel | 로그/runner 1 | 예 |
| KV cache | f16 | 예 |
| reasoning / generation | High / 호출당 16,384 | 예 |
| compression | off | 예 |
| max loaded models | 서버 설정 0(auto), 실행 중 `/api/ps` 정확히 한 모델 | **아니오: 명시적 1 미적용** |
| keep alive | daemon 기본 5m, native preload 후 실제 expiry는 약 30m로 관측. 기본 설정과 load override를 구분 | 부분 충족 |
| sampling | 로그 temp 1, top-p 1, top-k 40, min-p 0, penalties 0 | 일부 입증 |
| seed | API에 123 전달, 동일 request hash의 smoke에서도 출력이 달라짐 | **백엔드 결정론 미검증** |

[Ollama OpenAI 호환 문서](https://docs.ollama.com/api/openai-compatibility)는 seed와 reasoning effort를 지원하지만 v1에는 요청별 context 설정이 없다. API 수용과 백엔드 적용·결정론은 별개다. [runtime-log-sampling.txt](runtime-log-sampling.txt), [pilot-profile.json](pilot-profile.json)을 함께 확인한다.

별도 서버 재시작 및 새 설정으로 진단 서버를 추가하는 조치는 자동 승인 검토에서 `blocked by policy`로 거부됐다. 거부 후 우회하지 않았다. 기존 사용자 프로세스를 종료하거나 시스템 설정·드라이버·모델 파일을 변경하지 않았다. 진단 서버는 남아 있으며 영구 서비스로 설치하지 않았다.

공식 도구 smoke에서 CUDA와 별개인 HTTP 500 `error parsing tool call`도 두 차례 관측했다(`###TRANSFER###` 및 잘못된 JSON escape). 해당 문제는 Provider 실패로 보존했고 재응답시키지 않았다. 각 중지 뒤 별도 `READY` control probe와 동일 digest/context를 확인하고 다른 문제로 재개했다. [parser-health.json](parser-health.json), [parser-health-02.json](parser-health-02.json), [seed-observation.json](seed-observation.json)을 참고한다. 이는 도구 평가의 백엔드 신뢰성 한계이며 공식 전체 평가 준비 완료 근거가 아니다.

초기 평가에서도 BFCL format 진단 응답의 JSON tool-call 파싱 HTTP 500이 다시 발생했다. 서버 로그는 `harmony parser: no reverse mapping found for function name`을 함께 기록했다. 짧은 control 성공이 이 실패를 해결한 것은 아니므로 **PILOT_READY=BLOCKED로 정정하고 추가 추론을 중단했다**. 최초 CUDA 문제와 도구 파서 문제를 구분하며, 모델이 잘못된 형식을 생성했더라도 HTTP 500으로 공식 응답을 받지 못한 이 실행의 점수는 null이다. Provider를 바꾸거나 프롬프트를 문제별로 수정해 회피하지 않았다.

종료 관측 [environment-after.json](environment-after.json): GPU 47°C, VRAM 14,770/16,303 MiB, Commit 여유 2,001,833,984 bytes(약 1.86 GiB), 디스크 약 223 GiB. 11434는 모델 없음, 11435는 동일 digest/context 한 모델과 04:52 KST expiry를 보고했다. 기존 Docker 컨테이너 6개(실행 4개)는 그대로다. 시간 상한 때문이 아니라 Provider gate와 자원 부족 때문에 멈췄다.

## 장문 및 64,000 출처

[long-probe.json](long-probe.json): 실제 입력 5,481, 생성 16,384, 112.58초, `finish_reason=length`, 최종 답변 없음. 파일의 `status=PASS`는 HTTP 추론 경로 성공만 의미한다. **문제 해결은 실패 / 생성 예산 소진**이다. 145.53 tokens/s는 요청 전체 시간으로 나눈 처리율이며 순수 decode 속도가 아니다.

`iris/system/iris_agent_ollama_guard.py:sync_model_ollama_num_ctx`와 setup 경로의 64,000 최소값이 IRIS 설정에 64,000을 쓰는 코드 출처다. `IrisAgentClient.set_model`의 동기화 경로에서 도달한다. 과거 로그의 실제 `-c 64000` 요청을 특정 클라이언트와 일대일로 연결할 요청 ID는 없어 마지막 발신자는 확정하지 못했다. 설정값, 광고 최대값, 현재 할당값을 구분했다. 이번 runner는 호출마다 실제 `/api/ps`의 digest·context와 Ollama 버전을 확인한다.

## 사용자 조치가 필요한 부분

Commit 여유를 확보한 뒤 사용자 소유 Ollama 서버에 Parallel=1, max-loaded=1, context=32768, KV=f16, keep-alive=30m를 적용하고 재로딩을 검증해야 한다. 자동 승인 거부를 우회하는 종료 명령은 제공하지 않는다. EAGER가 필요한지도 동일 조건에서 다시 확인해야 한다. 현재 pilot 결과를 이 변경 후 결과와 같은 run ID로 혼합하면 안 된다.
