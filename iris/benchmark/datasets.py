"""Dataset projections and metrics; grading lives in the pinned official packages."""
from collections import Counter, defaultdict


BFCL_SINGLE = {"simple_python", "simple_java", "simple_javascript", "multiple", "parallel",
               "parallel_multiple", "irrelevance", "live_simple", "live_multiple", "live_parallel",
               "live_parallel_multiple", "live_relevance", "live_irrelevance"}


def supported_category(benchmark, category):
    return (benchmark != "bfcl" or category in BFCL_SINGLE or category.startswith("multi_turn")
            or category in {"format_sensitivity", "memory_kv", "memory_rec_sum"})


def model_input(row):
    return {"prompt": row["prompt"], "tools": row.get("tools", [])}


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["benchmark"], row["track"]].append(row)
    summary = []
    for (benchmark, track), items in sorted(groups.items()):
        scored_items = [r for r in items if r.get('category') != 'format_sensitivity']
        scores = defaultdict(list)
        for item in scored_items:
            for metric, value in (item.get("score") or {}).items():
                if isinstance(value, (float, int, bool)) and not (metric.endswith('_correct') or metric == 'instruction_count'):
                    scores[metric].append(float(value))
        result = {"benchmark": benchmark, "track": track, "attempted": len(items),
                  "scored": sum(r.get("score") is not None for r in scored_items),
                  'diagnostic_scored': sum(r.get('category') == 'format_sensitivity' and r.get('score') is not None for r in items),
                  'unscored': sum(r.get('score') is None for r in items),
                  "infrastructure_failures": sum(r.get("failure_type") in {'SYSTEM', 'PROVIDER', 'ENVIRONMENT', 'EVALUATOR', 'UNVERIFIED'} for r in items),
                  'execution_limit_failures': sum(r.get('failure_type') in {'CONTEXT', 'TIMEOUT', 'BUDGET_EXCEEDED'} for r in items),
                  "failure_types": dict(Counter(r["failure_type"] for r in items if r.get("failure_type"))),
                  "scores": {k: sum(v) / len(v) for k, v in scores.items()}}
        # Instruction accuracy uses the official instruction denominator, not the mean of task ratios.
        for variant in ("strict", "loose"):
            numerator = sum((r.get("score") or {}).get("instruction_" + variant + "_correct", 0) for r in items)
            denominator = sum((r.get("score") or {}).get("instruction_count", 0) for r in items)
            if denominator:
                result["scores"]["instruction_" + variant] = numerator / denominator
                result['instruction_count'] = denominator
                result['instruction_' + variant + '_correct'] = numerator
        for key in ("input_tokens", "generated_tokens", "elapsed_seconds", "model_calls", "tool_calls",
                    'inference_seconds', 'total_model_calls', 'total_input_tokens', 'total_generated_tokens'):
            values = [r[key] for r in items if isinstance(r.get(key), (int, float))]
            result["mean_" + key] = sum(values) / len(values) if values else None
        result['categories'] = {}
        for category in sorted({r.get('category', 'unspecified') for r in items}):
            category_items = [r for r in items if r.get('category', 'unspecified') == category]
            valid = [r for r in category_items if r.get('score') is not None]
            result['categories'][category] = {'attempted': len(category_items), 'scored': len(valid),
                'successes': sum(bool(r.get('success')) for r in valid),
                'non_scoring_diagnostic': category == 'format_sensitivity'}
        summary.append(result)
    return summary
