# Wave 1.8 baseline (W18-00)

## Reproducible starting point

| Item | Observed on 2026-11-28 |
| --- | --- |
| HEAD / branch / worktree | `98a029803bfae2fa5c34ef0d1568f38f2f3fa61d` / `main` / clean before this wave |
| Source fingerprint | `b15f5ef9050b383e715a15299b820be6c567a9ccee4f29f41d0407a2814c3f9d` (4,140 files, `validate_wave17 inventory`) |
| Product / Owned Python | 3.13.7 / 3.14.7 |
| Active / previous Core | `iris-agent.slot-272facc0f5fd4b6f` / `iris-agent.slot-e38f3ea761714c36` |
| Owned package / MCP SDK | `iris-agent-core 0.1.2+iris.a382af23` / `mcp 2.3.0` |
| Upstream PIN / reference HEAD | `a382af23f4c067d23463b5781958684c2cda82bc` / same |
| Ollama / local model under test | 0.40.15 / `gpt-oss:20b` |
| Product action catalog | 183 entries in `iris/ui/control_actions/action_catalog.json`; exposed model schemas and live binding counts need per-turn measurement |
| Migration | `legacy_migration_approved=false` in vendor source manifest |
| Baseline first-party pytest | 1,298 passed, 2 skipped, 199 subtests passed (`python -m pytest tests -q`, 135.24 s) |

`vendor/iris-agent-core/SOURCE_MANIFEST.json` identifies the same PIN, and its recorded `uv.lock` SHA-256 matches the current file. A raw-byte manifest sweep found two differences (`LICENSE` and `.iris-agent-baseline`) caused by CRLF checkout; normalizing CRLF to LF gives the recorded hashes. The active slot has the same bytes as vendor for these files. The legacy `~/.iris-light/agent/hermes-agent` reference checkout is present and has the same HEAD, but its worktree has local modifications; pinned-source claims must use `git show HEAD:path`. It remains user data and must be preserved. The product's active Core selection points to the Owned slot. The isolated GUI harness selects installed `gpt-oss:20b`; its choice does not establish the current user's selected model.

## Failure reproduction

Command: `.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-tools --out .tmp/wave18/baseline/gui-tools` with `QT_QPA_PLATFORM=windows` and `PYTHON_DOTENV_DISABLED=1`. The harness creates an isolated profile, uses the real Desktop `MainWindow`, Owned sidecar and Ollama, then checks Native search/read, MCP, mixed and Shell calls. The ordinary chat, streaming, conversation switch and transcript restoration passed. The Native file task returned an answer without `local.search_files` or `local.read_file` host results and without the file marker. The assistant said the attached `.ffcdata` file was unsupported; it did not falsely claim to have read it. MCP and mixed passed this attempt. Shell included the command marker in a request for permission, without calling the approval UI or `shell.run`. The harness's `grounded=true` is therefore only a substring match on the repeated command, not proof of fabricated stdout. This reproduces two MASTER 08 product non-execution classes; the earlier fake-success wording is not independently reproduced here. Full run details and the SQLite responses are in `.tmp/wave18/baseline/gui-tools/`.

The earlier MASTER 08 record observed requested 64,000 versus loaded 4,096 and GUI tool bundle 0/2 success. The current GUI logs again report `PROVIDER_REQUEST num_ctx=64000` and `PROVIDER_RESPONSE loaded_after=4096`, while a concurrent `ollama ps` showed a 64,000-context runner in `Stopping...` state. The query timing and runner identity must be correlated before deciding which number describes the responding request. A requested window is not evidence of an effective loaded window.

## Initial defects and scope

| Priority | Defect / evidence | Next stage |
| --- | --- | --- |
| P1 | GUI can finish a requested Native read with no actual search/read and no grounded answer. | W18-02 |
| P1 | GUI asks for permission in prose instead of invoking the existing Shell approval workflow; no execution occurs. | W18-02 |
| P1 | Requested Ollama context and effective loaded context differ in MASTER 08; no new effective window measurement yet. | W18-03 |
| P1 | Todo, Clarify, Delegate have domain checks but lack demonstrated full product/model flows. | W18-05 |
| P1 | Agent TTS synthesis is status-only in the action catalog (`voice.tts_status`). | W18-04 |
| P2 | Clean Windows installer and first run require a separate OS or VM. | W18-08 |

The existing `.tmp/master08/` evidence is a comparison baseline, not a PASS inherited by Wave 1.8.

Baseline test evidence is `.tmp/wave18/baseline/pytest.log` and `.tmp/wave18/baseline/pytest.xml`. This run did not set `IRIS_WAVE17_LIVE=1`, so it is not an L4 model suite. Its two skips must not be promoted to PASS.
