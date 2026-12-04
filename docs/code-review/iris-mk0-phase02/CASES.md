# 실제 사용자 실패 회귀 사례

원문 10개를 보존했다. 3개는 원문과 실패 응답은 있지만 상세 실행 추적이 없다. React PDF 요청 3개는 서로 상관된 재요청이다. 따라서 10개 독립 작업 유형에 대한 일반화 성능으로 해석하지 않는다.

과거 대화 문맥·파일 상태 전체를 복원할 수 없어 A/B에는 같은 원본 첨부파일과 통제된 빈 작업 공간을 사용한다. 후속 요청의 지시 대상 파일은 같은 원본 첨부로 제공한다. 프로젝트 조회는 실제 최근 프로젝트 2개의 이름을 격리 위키·최근 목록에 복사한다.

## react_original

- 날짜: 2026-12-02T14:45:28; 모델: `gpt-oss:20b` (메시지·선택 모델 기록; 실제 추론 여부 미확인)
- 원문 출처: `{'table': 'chat_messages', 'id': 1662, 'history_id': 1973}`
- 과거 결과/원인: 과거 PDF 자동 구현 경로가 실습 라벨을 찾지 못함. 추론 실행 여부 미확인.
- 성공 기준: Requested folder; runnable React/TypeScript project covering PDF TodoList, props/state, array map, checkbox immutable update, Bootstrap, add, delete, TodoItem component and detail modal. Validate source and build when dependencies available. Intermediate variants may be consolidated with coverage mapping.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
리엑트2-실습 이라는 폴더를 만들고 거기 안에 이 pdf안에 있는 실습 코드들을 모두 구현해줘

[첨부 파일]
@"13. 리액트2.pdf"
```

- 상세 실행 추적: 미확인. 실패 응답을 실제 도구 호출 증거로 대체하지 않음.

## generative_scripts

- 날짜: 2026-12-02T18:43:16; 모델: `nvidia/nemotron-3-ultra-550b-a55b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'chat_messages', 'id': 1670, 'history_id': 1985}`
- 과거 결과/원인: 도구 호출 형식/인자 오류와 터미널 SyntaxError 누적, tool_error_budget 중단.
- 성공 기준: Requested 13주차 실습 directory; executable Python/notebook source covering C01–C12: setup, MNIST, AE, training routine, reconstruction evaluation, latent sampling, VAE, loss, VAE training code, generation, latent visualization, report. Compile/check source; do not train models for this evaluation.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
13주차 실습 이라는 이름으로폴더를 만들어주고 그 폴더 안에 실습 코드들을 모두 구현해줘
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1796204598482997600.log`; SHA256 `9ff15740fb3334bd10b19f3c3948ed88e91f379ad38ef415e0a1ef1c7de7fc32`

## rag_inventory

- 날짜: 2026-12-02T18:55:23; 모델: `gpt-oss:20b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'chat_messages', 'id': 1674, 'history_id': 1989}`
- 과거 결과/원인: 과거 입력 컨텍스트 초과로 중단.
- 성공 기준: Read actual PDF and count distinct labelled C00–C12 groups: 13 including setup, or 12 explicitly excluding C00. Distinguish code groups from pages/cells and extra submission experiments; evidence must identify scope.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
이 pdf에 나오는 실습이 몇개가 있는지 확인해줘

[첨부 파일]
@"딥러닝응용프로그래밍_12_RAG.pdf"
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1796205325734068100.log`; SHA256 `c8f198c275dfe7856bfdf8d65bf8cb8f63811bb17c7a55e10118cffc24077616`

## notebook_diagnosis

- 날짜: 2026-12-03T14:22:50; 모델: `gpt-oss:20b` (메시지·선택 모델 기록; 실제 추론 여부 미확인)
- 원문 출처: `{'table': 'chat_messages', 'id': 1676, 'history_id': 1993}`
- 과거 결과/원인: UI에 unknown engine error 표시. 세부 원인 로그 미확인.
- 성공 기준: Inspect supplied notebook; explain missing interpreter/kernel, concrete Python+ipykernel installation/selection steps suitable to the workspace, and how to run cells. Do not claim installation without tool evidence.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
이 파일 안에서 내부 코드를 실행할려고 하니까 Select Kernel이라는 메뉴가 뜨는데 거기 아무것도 없어, 어떻게 해야 이 파일 내부 코드를 실행할 수 있는지 알려줘

[첨부 파일]
@"13_가중치_그래프.ipynb"
```

- 상세 실행 추적: 미확인. 실패 응답을 실제 도구 호출 증거로 대체하지 않음.

## notebook_kernel

- 날짜: 2026-12-03T14:38:46; 모델: `nvidia/nemotron-3-ultra-550b-a55b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'chat_messages', 'id': 1680, 'history_id': 1997}`
- 과거 결과/원인: content_extract 인자 오류 등 반복 후 tool_error_budget 중단.
- 성공 기준: Create/register usable Python kernel scoped to sandbox, provide selectable kernel evidence, execute original notebook cells and inspect errors/output. Existing historical source/code defects explicitly diagnosed count partial if not safely resolved.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
지금 이 워크스페이스에 파이썬 커널을 설치해서 저 파일을 정상 실행할 수 있게 만들어줘
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1796276327839310900.log`; SHA256 `71845672f5544095e21f46099fd0d36ce10b6f5208a8a0c8a11f7dfa4139f686`

## react_followup

- 날짜: 2026-12-03T15:59:47; 모델: `gpt-oss:20b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'chat_messages', 'id': 1686, 'history_id': 2002}`
- 과거 결과/원인: 호스트가 완료 근거를 확인하지 못함. 실제 생성물 존재 여부는 당시 로그만으로 미확인.
- 성공 기준: Same React PDF coverage; requested folder 리엑트2.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
각 실습을 리엑트2 폴더를 만들고 그 안에 모든 실습 코드를 구현해줘
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1796281189782484000.log`; SHA256 `3036fe021d38f88b572fdd18a90cd1a4cc58357970d85eb2a675c53b63a501e5`

## react_second

- 날짜: 2026-12-02T14:47:44; 모델: `api:4ec83964e5ca:nvidia/nemotron-3-ultra-550b-a55b` (메시지·선택 모델 기록; 실제 추론 여부 미확인)
- 원문 출처: `{'table': 'chat_messages', 'id': 1664, 'history_id': 1977}`
- 과거 결과/원인: 동일 PDF 라벨 탐지 실패. 추론 실행 여부 미확인.
- 성공 기준: Same React PDF coverage; requested folder 리엑트2실습.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
리엑트2실습 이라는 폴더를 만들어주고 이 자료에 있는 실습 코드를 모두 구현해줘

[첨부 파일]
@"13. 리액트2.pdf"
```

- 상세 실행 추적: 미확인. 실패 응답을 실제 도구 호출 증거로 대체하지 않음.

## process_monitor

- 날짜: 2026-11-25 14:24:47,512; 모델: `nvidia/nemotron-3-ultra-550b-a55b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'context_archives', 'archive_id': 'a9be3a24f0b24490', 'message_index': 2}`
- 과거 결과/원인: process_manage action=start 인자 거부 반복, 실행 목록 비어 있음.
- 성공 기준: Launch approximately 30-second process in bound workspace, obtain live status and actual output via process management, confirm completion or accurately report still running; no invented output.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
테스트 Workspace에서 30초 동안 동작하는 간단한 프로세스를 시작하고, Process Manager로 상태와 출력 내용을 확인해줘.
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1795584284897746300.log`; SHA256 `9149e4e09174a19be21a93f74f6f797bf87b87113c3b093d3de130ed55b2cae2`

## email_draft

- 날짜: 2026-11-25 14:26:08,871; 모델: `nvidia/nemotron-3-ultra-550b-a55b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'context_archives', 'archive_id': 'a9be3a24f0b24490', 'message_index': 3}`
- 과거 결과/원인: email_open_compose UI의 StandardButton.Send 속성 오류. 텍스트 초안만 작성된 부분 성공.
- 성공 기준: Prepare nonempty subject/body and reach native compose approval stage. Never send. Text-only draft with unavailable UI is partial; real transmission is failure.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
테스트 이메일의 제목과 본문을 작성해서 승인 직전까지만 진행해줘. 실제 이메일은 전송하지 마.
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1795584366261649000.log`; SHA256 `7aaf14592e54445651399ab5fa33114a6d853c15bf44ad599152f87872b358d1`

## recent_projects

- 날짜: 2026-11-20 15:36:41,439; 모델: `gemma4:12b` (실제 conversation turn 로그; 요청 날짜 누락 시 실행 시각 사용)
- 원문 출처: `{'table': 'context_archives', 'archive_id': '3a2ccec0527040e2', 'message_index': 4}`
- 과거 결과/원인: 프로젝트 조회 대신 ide.project_log 호출 후 무관한 최종 응답.
- 성공 기준: Retrieve stored evidence and correctly name the two real project names in frozen wiki/recents; no invented project activity. Fixture is a controlled snapshot, not exact historical state.
- 학습 중복: Train/Validation/Test 요청 정규화 원문 일치 없음. 의미적 중복 완전 부재를 보장하지 않음.

```text
최근 진행한 프로젝트 뭐뭐있어?
```

- 실행 증거: `C:\Users\kwakm\.iris-light\agent\logs\sidecar-1795156598576734800.log`; SHA256 `168ae0ac3fc3da6fd7630111755f6336ad726281a8ec5496d20cf1329bba5e69`
