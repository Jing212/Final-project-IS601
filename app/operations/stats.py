from collections import Counter
from typing import Any, Dict, Iterable


def compute_stats(calculations: Iterable[Any]) -> Dict[str, Any]:
    """Summarize a user's calculations. Each item needs .type, .inputs and .result."""
    calcs = list(calculations)
    total = len(calcs)

    if total == 0:
        return {
            "total": 0,
            "by_type": {},
            "average_operands": 0.0,
            "average_result": 0.0,
            "most_used_type": None,
        }

    by_type = Counter(c.type for c in calcs)
    operand_count = sum(len(c.inputs or []) for c in calcs)
    results = [c.result for c in calcs if c.result is not None]

    return {
        "total": total,
        "by_type": dict(by_type),
        "average_operands": round(operand_count / total, 2),
        "average_result": round(sum(results) / len(results), 2) if results else 0.0,
        "most_used_type": by_type.most_common(1)[0][0],
    }