from research.root_cause_benchmark import run_benchmark


def test_deterministic_benchmark_has_known_cases_and_baselines():
    report = run_benchmark()
    assert report["known_root_cause"] is True
    assert report["cases_evaluated"] == 24
    assert 0.0 <= report["results"]["rcc_top1_accuracy"] <= 1.0
    assert 0.0 <= report["results"]["first_failed_accuracy"] <= 1.0
    assert all("formula_components" in case for case in report["cases"])


def test_benchmark_records_rcc_rankings_and_ps_values():
    report = run_benchmark()
    assert all(case["candidate_ranking"] for case in report["cases"])
    assert all(0.0 <= case["ps"] <= 1.0 for case in report["cases"])
    assert all(0.0 <= case["rcc"] <= 1.0 for case in report["cases"])
