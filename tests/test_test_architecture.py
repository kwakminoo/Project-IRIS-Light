"""The normal gate must collect retirement contracts without starting a model."""
from pathlib import Path


def test_default_runner_is_pytest_fast_gate():
    root = Path(__file__).resolve().parents[1]
    runner = (root / "scripts/run_core_smoke.ps1").read_text(encoding="utf-8")
    assert '[string]$Group = "fast"' in runner
    assert '-m pytest' in runner
    assert '$LASTEXITCODE' in runner
    assert '"live"' in runner


def test_required_regressions_are_in_default_group():
    import subprocess
    import sys
    result = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m", "pytest", "--collect-only",
                             "-m", "fast", "-q", "-p", "no:cacheprovider"],
                            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "test_lab_interceptor_and_parser_are_retired" in result.stdout
    assert "test_attachment_worker_routes_lab_request" in result.stdout
    assert "::test_live_local_model" not in result.stdout
    assert "::test_live_gateway" not in result.stdout
