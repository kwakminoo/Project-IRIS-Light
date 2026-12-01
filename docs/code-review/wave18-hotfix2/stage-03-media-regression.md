# Stage 03 — Document and media regression

Date: 2026-12-01 KST. Command: `.venv\Scripts\python.exe -m pytest -q tests/test_wave18_document_reliability.py tests/test_attachment_pipeline.py tests/test_attachment_store.py tests/test_wave18_residual_product_paths.py tests/test_wave18_context_gui.py tests/test_wave18_voice_synthesis.py tests/test_voice_integration.py tests/test_call_voice.py tests/test_voice_profile.py --tb=line` → **137 passed, exit 0**, `.tmp/wave18-hotfix2/stage-03/media-pytest.log`.

| Feature | Current-source evidence | Status |
| --- | --- | --- |
| PDF | Page-range isolation, scanned PDF real OCR, mixed text/raster read, export cancellation and existing-target protection in full core suite. | PASS for tested local file paths |
| Attachment pipeline | Store/pipeline tests, conversation ownership, context budgeting, GUI attachment path. | PASS at contract/component layer |
| Vision | Authorized attachment reads and cross-conversation rejection; local reader is patched in these tests. | PARTIAL; real vision model/profile turn unverified |
| TTS | Approval, denial, WAV stream, mock-runtime rejection, failure/cancel partial-file cleanup, approved save path. | PASS at contract layer; live playback unverified |
| STT, Voice, media GUI | Voice integration/call/profile tests pass. `.venv-voice` and Windows microphone/speaker endpoints exist, but no microphone capture, STT transcription, speaker playback or user voice-profile acceptance was run. | PARTIAL / environment-specific acceptance UNVERIFIED |

An available audio endpoint or `.venv-voice` is not proof that the selected Profile, microphone permission, runtime model, output device, or playback works. Those are test-environment/consent prerequisites, not an observed product defect. No actual user audio or document was read. No current-source media test failed.
