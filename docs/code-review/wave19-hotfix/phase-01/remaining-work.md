# Phase 01 잔여 감사

## 확보한 범위

131072 allocation / 실제 Q8 K/V / Flash Attention / 단일 슬롯 / 동일 모델 digest / 실제 Core 유효값 / 실제 UI 값 일치. 104K synthetic retrieval·constraints, 106014-token Core file/command 작업, ordinary home/IDE·native chat, 반복 reload, 최종 서버 cold start·실추론을 확인했다. 관련 회귀 102개를 단계별로 통과했다.

## 남은 품질·운영 제한

- Q4 장문 JSON-only와 실제 tool call은 실패했다. Q8도 tool receipt를 정확한 bare string 대신 JSON으로 반환했다. 원본 실패를 수정하거나 성공으로 재채점하지 않는다.
- Q8은 일부 MoE CPU offload를 사용한다. GPU layer count만으로 100% GPU라고 표시/해석하지 않는다. 관측된 VRAM peak는 **15,823 MiB**로 총 16,303 MiB에 가까운 순간이 있다. 다른 GPU 작업과 동시 사용을 검증하지 않았다.
- 검증한 최대 입력은 106014 tokens다. 입력 예산 110592 전 구간, 16384-token 실제 장출력, 며칠간 연속 세션을 stress 검증하지 않았다. 16384는 실제 요청에 적용한 최대 생성 예약이지 모든 검사에서 생성한 길이가 아니다.
- Peak VRAM은 nvidia-smi 약 1초 sampling으로 GPU 전체를 관측한 값이다. 짧은 호출·모델 로딩의 순간 peak를 완전히 포착했다고 주장하지 않는다.
- 실제 installed Core의 두 파일 수정/명령 검증과 IDE surface 추론은 통과했으나, 전체 IDE 화면에서의 대규모 편집·상호작용 UX는 미검증이다.
- UI는 실제 할당값을 관측하되 사용 토큰·schema 전 여유는 기존 rough estimate다. 모델 unloaded/관측 실패 시 보수적 budget으로 돌아가며, UI에는 최대 5초 metadata cache가 있다.
- 현재 일반 사용자 실행은 여전히 기본 주소 11434와 기존 기본 모델 설정을 사용한다. 검증한 128K는 전용 11437 실행 경로다. 전용 launcher의 `-LaunchIris`가 아닌 기본 실행에도 자동 적용된다고 해석하지 않는다.
- Core smoke의 legacy MCP 조사에 OSError 22 / mcp_tools null 경고가 있다. 이는 이번 작업의 native 도구 live 검증과 구분하며 별도 기존 진단 경로 점검 대상이다.

## 의도적으로 실행하지 않은 범위

F16은 Q8 장문 실행의 최소 Commit 여유 약 7.13 GiB를 고려해 추가 메모리 안전 여유를 확인하지 못하여 생략했다. 128K가 가능하여 96K/64K fallback도 생략했다. 기존 Wave 1.9 결과, 전체 공식 평가, QLoRA/QAT/모델 병합, 범용 실행 프로필, 동적 parallel, 자동 하드웨어 최적화, vLLM은 수행하지 않았다.

## 복구·되돌리기

기존 11434와 11436, 모델 digest, 사용자/시스템 환경변수, Core 설치본/vendor를 변경하지 않았다. 전용 서버는 `/api/generate` keep_alive=0으로 unload할 수 있다. 이 작업이 만든 서버를 종료할 때는 `.tmp/iris-benchmark/gpt-oss-128k-runtime.json`의 evidence directory 안 `server.pid`와 실행 파일을 먼저 대조한다. 사용자 프로세스 전체를 이름으로 종료하지 않는다.

`-LaunchIris`를 실행한 경우 앱의 GPT-OSS 선택/High preference는 남는다. 일반 모델 설정은 기존 UI에서 다시 선택하면 된다. 시스템 메모리 설정을 되돌릴 변경은 없다.
