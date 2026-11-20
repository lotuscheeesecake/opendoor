import sys

sys.path.insert(0, "scripts")
from stats import cluster_bootstrap_ci, mcnemar_exact  # noqa: E402


def test_mcnemar_known_values():
    assert mcnemar_exact([(True, False)] * 5 + [(False, True)] * 5)[2] == 1.0
    assert abs(mcnemar_exact([(True, False)] * 8)[2] - 2 / 256) < 1e-12
    assert mcnemar_exact([(True, True)])[2] == 1.0


def test_bootstrap_clusters_and_constant_outcome():
    rows = [{"i": i % 10, "y": 1} for i in range(100)]
    assert cluster_bootstrap_ci(rows, lambda r: r["i"], lambda r: r["y"]) == (1.0, 1.0, 1.0)
    rows = [{"i": i, "y": int(i < 5)} for i in range(10)]
    p, lo, hi = cluster_bootstrap_ci(rows, lambda r: r["i"], lambda r: r["y"])
    assert p == 0.5 and lo < 0.5 < hi
