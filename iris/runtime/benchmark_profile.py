"""Frozen local Ollama benchmark conditions; adapters and evaluators belong to Wave 1.9."""

from __future__ import annotations

import json
import hashlib
import subprocess
import uuid
from pathlib import Path
from typing import Any

from iris.context_budget import generation_reserve, input_budget
from iris.engine.types import CancelToken, ChatTranscript, StatelessTurn
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget


def _code_version() -> str:
    root = Path(__file__).resolve().parents[2]
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True,
                                       stderr=subprocess.DEVNULL, timeout=2).strip()
        source_paths = ("iris", "vendor/iris-agent-core")
        diff = subprocess.check_output(["git", "diff", "HEAD", "--binary", "--", *source_paths], cwd=root,
                                       stderr=subprocess.DEVNULL, timeout=3)
        untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "--", *source_paths],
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
                    max_seconds: int, max_generation_tokens: int | None = None,
                    temperature: float | None = None,
                    seed: int | None = None, temperature_supported: bool | None = None,
                    seed_supported: bool | None = None, kv_cache_verified: bool = False,
                    concurrency_verified: bool = False,
                    compression_policy: str = "off", top_p: float | None = None,
                    top_p_status: str = "unverified", top_k_status: str = "unsupported_v1",
                    sampling_evidence: str | None = None,
                    max_total_generation_tokens: int | None = None) -> dict[str, Any]:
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
    generation = (generation_reserve(layers.effective_loaded)
                  if max_generation_tokens is None else max_generation_tokens)
    if type(generation) is not int or generation < 1 or not input_budget(
            layers.effective_loaded, generation_tokens=generation):
        raise ValueError("generation limit leaves no input budget")
    total_generation = (generation * max_model_calls if max_total_generation_tokens is None
                        else max_total_generation_tokens)
    if type(total_generation) is not int or total_generation < generation:
        raise ValueError("total generation budget must cover one model call")
    if top_p is not None and not 0 < top_p <= 1:
        raise ValueError("top_p must be between 0 and 1")
    if top_p_status not in {"unverified", "documented_unverified", "verified", "unsupported_v1"} or top_k_status != "unsupported_v1":
        raise ValueError("unsupported or unverified sampling policy")
    return {
        "profile_version": 2, "model": model, "model_tag": model.partition(":")[2],
        "model_digest": models[0].digest, "ollama_version": str(version),
        "quantization": str(quantization), "advertised_context": layers.advertised,
        "allocated_context": layers.effective_loaded,
        "requested_context": None, "requested_context_status": "Ollama /v1 has no per-request num_ctx",
        "kv_cache": kv_cache, "kv_cache_source": ("operator_verified" if kv_cache_verified
                                                 else "operator_declared_unverified"),
        "max_generation_tokens": generation,
        "max_total_generation_tokens": total_generation,
        "reasoning_effort": "high", "temperature": temperature,
        "temperature_supported": temperature_supported, "seed": seed,
        "seed_supported": seed_supported, "top_p": top_p,
        "seed_backend_verified": False,
        "top_p_status": top_p_status, "top_k": None, "top_k_status": top_k_status,
        "min_p": None, "frequency_penalty": None, "presence_penalty": None,
        "other_sampling_status": "unverified",
        "sampling_evidence": sampling_evidence,
        "concurrency": concurrency,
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
        max_seconds=profile["max_seconds"], max_generation_tokens=profile["max_generation_tokens"],
        temperature=profile["temperature"],
        seed=profile["seed"], temperature_supported=profile["temperature_supported"],
        seed_supported=profile["seed_supported"],
        compression_policy=profile["compression_policy"],
        top_p=profile.get("top_p"), top_p_status=profile.get("top_p_status", "unverified"),
        top_k_status=profile.get("top_k_status", "unsupported_v1"),
        sampling_evidence=profile.get("sampling_evidence"),
        max_total_generation_tokens=profile.get("max_total_generation_tokens"),
    )
    observed = ("model_digest", "ollama_version", "quantization", "advertised_context",
                "allocated_context", "max_generation_tokens", "max_total_generation_tokens",
                "iris_code_version", "seed_backend_verified", "other_sampling_status")
    changed = [key for key in observed if current[key] != profile.get(key)]
    if kv_cache is not None and kv_cache != profile.get("kv_cache"):
        changed.append("kv_cache")
    if concurrency is not None and concurrency != profile.get("concurrency"):
        changed.append("concurrency")
    if changed:
        raise RuntimeError("benchmark profile mismatch: " + ", ".join(changed))


def assert_profile_runtime(profile: dict[str, Any]) -> None:
    """Shared runtime bounds; each entry point separately controls its tool grants."""
    if profile.get("profile_version") != 2 or any(
            not profile.get(key) for key in ("model_digest", "ollama_version", "quantization", "iris_code_version")):
        raise RuntimeError("benchmark model or code identity is incomplete")
    if not profile.get("kv_cache") or profile.get("kv_cache_source") != "operator_verified":
        raise RuntimeError("KV Cache setting has no verified Ollama-daemon evidence")
    if profile.get("concurrency_source") != "operator_verified":
        raise RuntimeError("concurrent inference setting has no verified Ollama-daemon evidence")
    if profile.get("concurrency") != 1:
        raise RuntimeError("benchmark Parallel must be 1")
    if profile.get("compression_policy") != "off":
        raise RuntimeError("benchmark compression must be off")
    if type(profile.get("max_tool_calls")) is not int or profile["max_tool_calls"] < 0:
        raise RuntimeError("benchmark tool limit is incomplete")
    if profile.get("reasoning_effort") != "high" or not profile.get("allocated_context"):
        raise RuntimeError("benchmark context or reasoning effort is not fixed")
    if (type(profile.get("max_model_calls")) is not int or profile["max_model_calls"] < 1
            or type(profile.get("max_seconds")) is not int or profile["max_seconds"] < 1):
        raise RuntimeError("benchmark task limits are incomplete")
    generation = profile.get("max_generation_tokens")
    if type(generation) is not int or generation < 1 or not input_budget(
            profile["allocated_context"], generation_tokens=generation):
        raise RuntimeError("generation reserve leaves no input budget")
    total = profile.get("max_total_generation_tokens")
    if type(total) is not int or total < generation:
        raise RuntimeError("total generation budget is missing")


def assert_profile_observable(profile: dict[str, Any]) -> None:
    """Permit isolated synthetic observations with verified runtime bounds."""
    assert_profile_runtime(profile)
    if profile.get("max_tool_calls") != 0:
        raise RuntimeError("synthetic observation requires isolated, tool-free turns")


def assert_sampling_ready(profile: dict[str, Any]) -> None:
    """Block formal use while sampling evidence is unknown."""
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
    if (profile.get("top_p_status") != "verified" or profile.get("top_p") is None
            or profile.get("top_k_status") != "unsupported_v1"
            or profile.get("other_sampling_status") != "verified"
            or not profile.get("sampling_evidence")
            or (profile.get("seed_supported") is not False
                and not profile.get("seed_backend_verified"))):
        raise RuntimeError("sampling and seed backend application are unverified")
    if profile.get("run_budget_source") != "enforced_adapter":
        raise RuntimeError("formal benchmark adapter does not enforce task limits")


def assert_profile_ready(profile: dict[str, Any]) -> None:
    assert_profile_observable(profile)
    assert_sampling_ready(profile)


def assert_profile_for_turn(profile: dict[str, Any]) -> None:
    if profile.get("run_budget_source") == "planned_adapter_limits":
        assert_profile_observable(profile)
    else:
        assert_profile_ready(profile)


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
    assert_profile_for_turn(profile)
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
    parser.add_argument("--max-generation-tokens", type=int)
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--temperature-supported", choices=("yes", "no", "unknown"), default="unknown")
    parser.add_argument("--seed-supported", choices=("yes", "no", "unknown"), default="unknown")
    parser.add_argument("--top-p", type=float)
    parser.add_argument("--top-p-status", choices=("unverified", "documented_unverified", "verified", "unsupported_v1"), default="unverified")
    parser.add_argument("--sampling-evidence")
    parser.add_argument("--max-total-generation-tokens", type=int)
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
            max_seconds=args.max_seconds, max_generation_tokens=args.max_generation_tokens,
            temperature=args.temperature, seed=args.seed,
            temperature_supported=known(args.temperature_supported),
            seed_supported=known(args.seed_supported),
            top_p=args.top_p, top_p_status=args.top_p_status,
            sampling_evidence=args.sampling_evidence,
            max_total_generation_tokens=args.max_total_generation_tokens,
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
