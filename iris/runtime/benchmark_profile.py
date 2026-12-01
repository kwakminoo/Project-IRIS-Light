"""Frozen local Ollama benchmark conditions; adapters and evaluators belong to Wave 1.9."""

from __future__ import annotations

import json
import hashlib
import subprocess
import uuid
from pathlib import Path
from typing import Any

from iris.context_budget import generation_reserve
from iris.engine.types import CancelToken, ChatTranscript, StatelessTurn
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget


def _code_version() -> str:
    root = Path(__file__).resolve().parents[2]
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True,
                                       stderr=subprocess.DEVNULL, timeout=2).strip()
        diff = subprocess.check_output(["git", "diff", "HEAD", "--binary"], cwd=root,
                                       stderr=subprocess.DEVNULL, timeout=3)
        untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "--", "iris"],
                                            cwd=root, text=True, stderr=subprocess.DEVNULL, timeout=3).splitlines()
        digest = hashlib.sha256(diff)
        for rel in sorted(untracked):
            digest.update(rel.encode("utf-8"))
            digest.update((root / rel).read_bytes())
        return head + ("+diff:" + digest.hexdigest() if diff or untracked else "")
    except (OSError, subprocess.SubprocessError):
        return (root / "REVISION").read_text(encoding="utf-8").strip() + "+git-unavailable"


def capture_profile(client: Any, *, model: str, kv_cache: str | None,
                    concurrency: int, max_model_calls: int, max_tool_calls: int,
                    max_seconds: int, temperature: float | None = None,
                    seed: int | None = None, temperature_supported: bool | None = None,
                    seed_supported: bool | None = None, kv_cache_verified: bool = False,
                    concurrency_verified: bool = False,
                    compression_policy: str = "off") -> dict[str, Any]:
    """Capture provider facts and label settings that Ollama cannot report via HTTP."""
    if not model.lower().startswith("gpt-oss:"):
        raise ValueError("benchmark profile requires local GPT-OSS")
    if concurrency < 1 or max_model_calls < 1 or max_tool_calls < 0 or max_seconds < 1:
        raise ValueError("benchmark limits must be positive")
    if compression_policy not in {"off", "fixed"}:
        raise ValueError("compression policy must be off or fixed")
    version = client._get_json("/api/version").get("version")
    models = [row for row in client.list_models() if row.name == model]
    metadata = client.show_model(model)
    layers = client.context_window_layers(model, metadata=metadata) if metadata else None
    quantization = (metadata.get("details") or {}).get("quantization_level") if metadata else None
    if not version or len(models) != 1 or not models[0].digest or not quantization or layers is None:
        raise RuntimeError("benchmark profile metadata lookup incomplete")
    if layers.effective_loaded is None or layers.effective_loaded != layers.safe_usable_budget:
        raise RuntimeError("allocated_context unavailable or silently reduced")
    return {
        "profile_version": 1, "model": model, "model_tag": model.partition(":")[2],
        "model_digest": models[0].digest, "ollama_version": str(version),
        "quantization": str(quantization), "advertised_context": layers.advertised,
        "allocated_context": layers.effective_loaded,
        "requested_context": None, "requested_context_status": "Ollama /v1 has no per-request num_ctx",
        "kv_cache": kv_cache, "kv_cache_source": ("operator_verified" if kv_cache_verified
                                                 else "operator_declared_unverified"),
        "max_generation_tokens": generation_reserve(layers.effective_loaded),
        "reasoning_effort": "high", "temperature": temperature,
        "temperature_supported": temperature_supported, "seed": seed,
        "seed_supported": seed_supported, "concurrency": concurrency,
        "concurrency_source": ("operator_verified" if concurrency_verified
                               else "operator_declared_unverified"),
        "max_model_calls": max_model_calls, "max_tool_calls": max_tool_calls,
        "max_seconds": max_seconds, "compression_policy": compression_policy,
        "run_budget_source": "planned_adapter_limits",
        "iris_code_version": _code_version(),
    }


def verify_profile(client: Any, profile: dict[str, Any], *, kv_cache: str | None = None,
                   concurrency: int | None = None) -> None:
    """Fail closed on observed drift; operator-only settings need fresh supplied evidence."""
    current = capture_profile(
        client, model=profile["model"], kv_cache=kv_cache,
        concurrency=profile["concurrency"] if concurrency is None else concurrency,
        max_model_calls=profile["max_model_calls"], max_tool_calls=profile["max_tool_calls"],
        max_seconds=profile["max_seconds"], temperature=profile["temperature"],
        seed=profile["seed"], temperature_supported=profile["temperature_supported"],
        seed_supported=profile["seed_supported"],
        compression_policy=profile["compression_policy"],
    )
    observed = ("model_digest", "ollama_version", "quantization", "advertised_context",
                "allocated_context", "max_generation_tokens", "iris_code_version")
    changed = [key for key in observed if current[key] != profile.get(key)]
    if kv_cache is not None and kv_cache != profile.get("kv_cache"):
        changed.append("kv_cache")
    if concurrency is not None and concurrency != profile.get("concurrency"):
        changed.append("concurrency")
    if changed:
        raise RuntimeError("benchmark profile mismatch: " + ", ".join(changed))


def assert_profile_ready(profile: dict[str, Any]) -> None:
    """Block formal use while daemon-only facts or sampling support are unknown."""
    if not profile.get("kv_cache") or profile.get("kv_cache_source") != "operator_verified":
        raise RuntimeError("KV Cache setting has no verified Ollama-daemon evidence")
    if profile.get("concurrency_source") != "operator_verified":
        raise RuntimeError("concurrent inference setting has no verified Ollama-daemon evidence")
    if profile.get("temperature_supported") is None or profile.get("seed_supported") is None:
        raise RuntimeError("temperature/seed support is unverified")
    if profile.get("temperature_supported") and profile.get("temperature") is None:
        raise RuntimeError("temperature setting is missing")
    if profile.get("temperature_supported") is False and profile.get("temperature") is not None:
        raise RuntimeError("temperature is set although unsupported")
    if profile.get("seed_supported") and profile.get("seed") is None:
        raise RuntimeError("seed setting is missing")
    if profile.get("seed_supported") is False and profile.get("seed") is not None:
        raise RuntimeError("seed is set although unsupported")
    if profile.get("compression_policy") != "off":
        raise RuntimeError("benchmark compression policy must be off until an adapter fixes it")
    if profile.get("reasoning_effort") != "high" or not profile.get("allocated_context"):
        raise RuntimeError("benchmark context or reasoning effort is not fixed")
    if profile.get("max_tool_calls") != 0:
        raise RuntimeError("this isolated benchmark profile permits no external tools")
    if profile.get("max_generation_tokens", 0) > generation_reserve(profile["allocated_context"]):
        raise RuntimeError("generation reserve exceeds the allocated context budget")


def write_profile(path: Path, profile: dict[str, Any]) -> None:
    """Atomically save the same contract for raw Ollama and IRIS runs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(profile, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    temp.replace(path)


def isolated_turn(problem: str, target: IrisAgentInferenceTarget,
                  profile: dict[str, Any] | None = None) -> StatelessTurn:
    """One problem, one session, no previous transcript, personal memory or tools."""
    if not problem.strip() or not target.is_local_ollama or not target.model.lower().startswith("gpt-oss:"):
        raise ValueError("benchmark turn needs a local GPT-OSS model and one problem")
    if profile is None:
        raise RuntimeError("benchmark turn needs a verified profile")
    assert_profile_ready(profile)
    if target.model != profile.get("model"):
        raise RuntimeError("benchmark model does not match profile")
    return StatelessTurn(
        transcript=ChatTranscript.parse([{"role": "user", "content": problem}]),
        model=target, cancel=CancelToken(), session_id="benchmark-" + uuid.uuid4().hex,
        allowed_actions=frozenset(), reasoning_effort="high", benchmark=True,
        benchmark_profile=profile,
    )


if __name__ == "__main__":
    import argparse
    from iris.infrastructure.ollama_client import OllamaClient

    parser = argparse.ArgumentParser(description="Capture or verify local GPT-OSS benchmark conditions")
    parser.add_argument("action", choices=("capture", "verify"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="gpt-oss:20b")
    parser.add_argument("--kv-cache")
    parser.add_argument("--kv-cache-verified", action="store_true")
    parser.add_argument("--concurrency", type=int)
    parser.add_argument("--concurrency-verified", action="store_true")
    parser.add_argument("--max-model-calls", type=int, default=8)
    parser.add_argument("--max-tool-calls", type=int, default=0)
    parser.add_argument("--max-seconds", type=int, default=120)
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--temperature-supported", choices=("yes", "no", "unknown"), default="unknown")
    parser.add_argument("--seed-supported", choices=("yes", "no", "unknown"), default="unknown")
    args = parser.parse_args()
    client = OllamaClient(args.base_url)
    if args.action == "capture":
        known = lambda value: {"yes": True, "no": False, "unknown": None}[value]
        profile = capture_profile(
            client, model=args.model, kv_cache=args.kv_cache,
            kv_cache_verified=args.kv_cache_verified,
            concurrency=1 if args.concurrency is None else args.concurrency,
            concurrency_verified=args.concurrency_verified,
            max_model_calls=args.max_model_calls, max_tool_calls=args.max_tool_calls,
            max_seconds=args.max_seconds, temperature=args.temperature, seed=args.seed,
            temperature_supported=known(args.temperature_supported),
            seed_supported=known(args.seed_supported),
        )
        write_profile(args.path, profile)
        try:
            assert_profile_ready(profile)
            print(f"captured complete settings (Wave 1.9 runner still required): {args.path}")
        except RuntimeError as exc:
            print(f"captured incomplete profile: {args.path} ({exc})")
    else:
        profile = json.loads(args.path.read_text(encoding="utf-8"))
        assert_profile_ready(profile)
        if args.kv_cache is None or args.concurrency is None:
            raise SystemExit("verification needs current Ollama-daemon --kv-cache and --concurrency values")
        verify_profile(client, profile, kv_cache=args.kv_cache, concurrency=args.concurrency)
        print("profile matches observed Ollama runtime; operator settings must be rechecked before each run")
