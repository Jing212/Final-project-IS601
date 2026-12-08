from types import SimpleNamespace

from app.operations.stats import compute_stats


def calc(type_, inputs, result):
    return SimpleNamespace(type=type_, inputs=inputs, result=result)


def test_empty_list():
    stats = compute_stats([])
    assert stats["total"] == 0
    assert stats["by_type"] == {}
    assert stats["average_operands"] == 0.0
    assert stats["average_result"] == 0.0
    assert stats["most_used_type"] is None


def test_single_calculation():
    stats = compute_stats([calc("addition", [10, 5], 15)])
    assert stats["total"] == 1
    assert stats["by_type"] == {"addition": 1}
    assert stats["average_operands"] == 2.0
    assert stats["average_result"] == 15.0
    assert stats["most_used_type"] == "addition"


def test_multiple_types_and_averages():
    stats = compute_stats([
        calc("addition", [1, 2], 3),
        calc("addition", [1, 2, 3], 6),
        calc("division", [20, 4], 5),
    ])
    assert stats["total"] == 3
    assert stats["by_type"] == {"addition": 2, "division": 1}
    assert stats["average_operands"] == 2.33
    assert stats["average_result"] == 4.67
    assert stats["most_used_type"] == "addition"


def test_ignores_missing_results():
    stats = compute_stats([calc("addition", [1, 2], None), calc("addition", [2, 3], 5)])
    assert stats["average_result"] == 5.0