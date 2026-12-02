# Phase 04 Final Recovery — handoff

최신 재확인: [2026-12-02 20:16 KST 자원 검사](resource-recheck-20261202-2016.md). Commit 여유19.81GiB, GPT-OSS unloaded이며 cold-load24GiB 보호로 재개가 차단됐다. PDF 두 건/120건 baseline은 계속 NOT_RUN이다.

2026-12-02 KST. **PRODUCT_READY=false, BASELINE_READY=false, WAVE2=BLOCKED, GPU_VALIDATION_PENDING=true.** 완료된 것은 소스 수정·CPU 계약 검사·실제 소스 앱의 IDE smoke·동일 평가 계획 재동결이다. 원본 두 PDF 제품 턴과 baseline 추론은 미실행이다. [질문 12개와 상세 근거](final-recovery-report.md), [검증 표](focused-validation-results.md)를 참조한다.

## 전달 상태

- HEAD `3855c74`, 최종 Python hash `9663ffa12f43f3357eb516553f4ecb20ca1b1e5167fcccfa796738d425f6f4d6`. 기존 사용자 변경을 유지하며 커밋·push하지 않았다.
- 마지막 fast 79 PASS. 새 회귀 13개와 기존 PDF 참조 캐시 검사까지 14 PASS. 실제 소스 Qt/IDE에서 파일 2개 연속 쓰기·열기 및 1개 수정/readback PASS. GPU 추론을 대체하는 결과는 아니다.
- IDE source bundle은 빌드했지만 설치본은 변경하지 않았다. 소스 테스트는 `runtime_install_dir=runtime_source_dir`와 별도 runtime state를 사용했다. 일반 앱을 재시작하는 것만으로 설치본에 새 번들이 반영된다고 가정하면 안 된다. 승인 없는 설치 복구는 수행하지 않았다.
- 시작 시 이미 dirty였던 phase-03 보고서/보조 파일 및 프로젝트 개요의 기존 변경을 보존했다. 이전 phase04-results와 원본 사용자 데이터/프로세스는 삭제·덮어쓰기하지 않았다.

## 자원 및 실제 제품 재개

최신 preflight JSON에 Windows/WSL 프로세스, nvidia-smi, RAM/Commit, 서버 환경 및 /api/ps가 있다. 모델이 unloaded인 상태에서 19.55GiB Commit은 cold-load 24GiB에 부족하다. 다른 사용자의 앱·서버를 종료하거나 기준을 낮추지 않는다.

저장소 루트 PowerShell에서 다음은 기존 보호 launcher다. `-LaunchIris`를 붙이지 않는다. 이 옵션은 사용자 기본 DB의 모델 설정을 바꾸므로 격리 검증에 부적합하다.

```powershell
./docs/code-review/wave19-hotfix/phase-01/start-verified.ps1
```

GPU 사용 직전에 Windows/WSL 학습 프로세스와 자원을 다시 확인한다. 학습 중이거나 guard 실패면 여기서 멈춘다. target은 전용 `http://127.0.0.1:11437`, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, MXFP4, 실제 131072/Q8_0, parallel1/high/no-cloud다. warm-start 10GiB, 추론 중 8GiB를 유지한다.

제품 재개 담당자는 `app_ide_probe.py`의 검증된 MainWindow/Database/IrisWiki/runtime 경계 격리 방식을 재사용해 **정상 모델 모드** 소스 앱을 시작한다. 시나리오마다 새 DB·첨부 로그·workspace·Wiki를 만들고 첫 결과를 독립 디렉터리에 보존한다. 이 파일의 `test_mode=True`와 수동 파일 쓰기 루프는 IDE smoke 전용이다. 그대로 실행한 결과를 acceptance로 세면 안 된다. 아직 실제 GPU 제품용 자동 실행 harness가 검증된 상태는 아니다.

1. `product-acceptance.json`의 원본 hash를 다시 확인하고 정확히 기록된 사용자 요청만 전달한다. React/CV 기대 항목 목록은 모델에 넣지 않는다.
2. React: 지정 폴더, 문서 전체 범위 및 추가 조회, TSX/CSS/설정/진입 파일, 원문 실습과 산출물, 실제 TypeScript 구문 검사, 준비된 의존성 범위에서 build/가벼운 실행을 검토한다.
3. CV: Wiki 오분기 없음, 전체 범위·추가 조회, Python AST/import/가벼운 실행, 원문 코드와 보완 코드, 미설치·미검증 항목을 기록한다. GPU 학습/카메라/대규모 데이터·가중치 다운로드 금지. 원문에 없는 9-3을 만들지 않는다.
4. History embedding을 끄지 않고 생성→도구→후속 추론 동안 GPT-OSS/context가 유지되는지 /api/ps와 provider 로그로 확인한다. 종료 후 backlog가 처리되는지도 확인한다. 별도 앱과 전용 endpoint를 공유하지 않는다.
5. 각 첫 실행을 보존한다. 확인된 시스템 결함을 수정한 경우에만 해당 실패 시나리오를 최대 1회 추가 실행한다. 모델 오답을 반복해 좋은 결과만 고르지 않는다.

원문 대조와 실행 증거가 없으면 제품 성공으로 올리지 않는다. 모델의 정상적인 능력 실패가 남더라도 시스템 게이트가 실제 확인되었는지 별도로 판단하고 baseline 진행 가능 여부를 근거와 함께 기록한다.

## Baseline 재개 명령

`wave19-hotfix03-essential-01`은 보존했다. 새 run은 `wave19-hotfix04-final-essential-01`, 동일 selection SHA256은 `bf75c6acfd05398d1ecb29af1ca5495b8e49c093f3ad68707dc46d6ed573c2ad`다. IFEval10/BFCL30/Tau2 15/SWE5 × B/C, 총120건, 현재 모두 NOT_RUN/score=null이다. 새로운 문제 선정·평가 시스템·이미지 빌드는 없다.

```powershell
# 읽기 전용 자원/프로필/동결 소스/제품 gate 확인. PENDING은 exit 2.
.venv/Scripts/python.exe -X utf8 docs/code-review/wave19-hotfix/phase-04-final/resume.py

# 위 제품 검증을 실제 수행하고 그 근거로 product-acceptance.json의
# baseline_allowed를 판정한 후에만 실행된다. false를 단순 우회하지 말 것.
.venv/Scripts/python.exe -X utf8 docs/code-review/wave19-hotfix/phase-04-final/resume.py --execute
```

`resume.py`는 기존 Phase03 환경 검사와 benchmark runner를 사용한다. source/profile/selection/provider binary hash 및 실시간 자원/runner 환경을 확인하고 하나라도 불일치하면 추론하지 않는다. `--freeze`는 이미 완료했고 재호출은 거부한다. 누적 14,400초 및 유효 완료 문항 재실행 금지를 기존 runner가 적용한다. 실행 후 canonical `.tmp/iris-benchmark/runs/wave19-hotfix04-final-essential-01` 결과와 보고서를 갱신해야 한다.

제품 수정으로 Python hash가 다시 바뀌면 이 run을 재사용하지 않는다. 기존 run·manifest를 남기고 새 ID로 같은 selection을 동결한다. source-identity에는 IDE TS/bundle 비교도 있으므로 frontend 변경을 Python hash만으로 무시하지 않는다.

## 별도 잔여 작업과 책임

- 필수 미검증: 실제 GPU embedding 공존, 두 원본 PDF 구현·검증, baseline120건. 통합 Wave2는 아직 BLOCKED.
- 설치 이슈: 설치본 tsserver 누락과 새 frontend bundle 미반영. 직접 인과를 확정하지 않은 채 재설치하지 않는다.
- 모델 학습 후보: 도구 선택·누락 페이지 추가 읽기·코드 정확도·전체 구현 범위·원문/보완 구분. 모델 점수가 낮다는 이유만으로 독립 IRIS-Model 학습을 금지하지 않는다.
- 알려진 한계: 프로세스 내 endpoint 예약, 보수적인 자연어 의도 인식 및 partial 판정. 전역 GPU scheduler나 의미적 요구사항 검증기를 만들지 않았다.
- 미실행: 원격 CI, 전체 OCR matrix, 다른 모델/정밀도, 장시간 stress, QLoRA/QAT, 가중치 병합. 기존 symlink SKIP 유지.
