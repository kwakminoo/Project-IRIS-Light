# 자원 재확인 및 재개 판정 — 2026-12-02 20:16 KST

사용자의 재확인 요청에 따라 기존 preflight와 보호 launcher를 다시 실행했다. **cold-load 조건 미충족으로 실제 PDF 두 시나리오와 baseline은 재개하지 않았다.**

## 현재 자원 검사

관측 원본: [preflight-20261202-201633.json](preflight-20261202-201633.json).

| 항목 | 관측 |
|---|---|
| Windows Commit 여유 | 21,269,295,104 bytes = 약19.81GiB |
| RAM 여유 | 13,711,032,320 bytes = 약12.77GiB |
| GPU | RTX5070Ti, 1,001/16,303MiB 사용, 이용률18% |
| Windows/WSL 학습 프로세스 | 기존 검사 및 명령 확인 범위에서 관측되지 않음 |
| Ollama 11434/11436/11437 | 모두 로딩 모델 없음 |
| 전용11437 | provider0.40.15-iris-parser1, 설정131072/Q8_0/parallel1/max-loaded1/no-cloud 유지 |
| 최종 소스·동결 조건 | 기존 preflight에서 source/profile/selection/provider binary 불일치 없음 |

WSL의 unattended-upgrades 및 Docker celery/uvicorn 프로세스는 확인한 명령상 학습 프로세스가 아니다. 사용자 프로세스를 종료하거나 서버를 내리지 않았다.

## PDF 두 시나리오 재개 검사

GPT-OSS가 unloaded이므로 warm-start10GiB가 아니라 기존 **cold-load24GiB** 기준이 적용된다. 관측값은 약4.19GiB 부족하다. `phase-01/start-verified.ps1`을 `-LaunchIris` 없이 실행했고 `Need 24 GiB commit headroom for cold load`로 실제 중단했다. 모델 로딩 요청 이전의 보호 중단이며 사용자 DB 모델 설정도 바꾸지 않았다.

근거: [보호 launcher 로그](gpu-launch-guard-20261202-2016.log). React/CV는 모두 NOT_RUN, 이번 모델 턴 시도0회다. 새로운 첫 실행이나 재시도 슬롯을 소비하지 않았다.

## Baseline 재개 검사

동결 run `wave19-hotfix04-final-essential-01`을 유지한다. 실제 제품 검증 및 로딩된 Q8/128K runner가 없으므로 PENDING, 120 NOT_RUN, score=null이다. 평가를 실행하거나 문제·해시·예산을 바꾸지 않았다. cold-load24GiB/warm-start10GiB/추론 중8GiB 보호를 모두 유지한다.

**PRODUCT_READY=false / BASELINE_READY=false / Wave2 통합 BLOCKED / GPU_VALIDATION_PENDING=true.** 자원 검사 기록과 baseline 상태만 갱신했으며 제품 코드·설치 환경·사용자 프로세스는 변경하지 않았다. 재개 절차는 [final-handoff.md](final-handoff.md)를 유지한다.
