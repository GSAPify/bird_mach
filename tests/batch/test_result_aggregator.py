"""Tests for ResultAggregator."""
from bird_mach.batch.result_aggregator import ResultAggregator


def test_missing_metrics_do_not_drag_down_averages():
    agg = ResultAggregator()
    agg.add({"rms": 0.5, "tempo": 120.0})
    agg.add({})
    summary = agg.summarize()
    assert summary.successful == 2
    assert summary.avg_rms == 0.5
    assert summary.avg_tempo == 120.0


def test_nan_metrics_do_not_poison_the_averages():
    from bird_mach.batch.result_aggregator import ResultAggregator
    agg = ResultAggregator()
    agg.add({"rms": float("nan"), "tempo": float("inf")})
    agg.add({"rms": 0.5, "tempo": 120.0})
    summary = agg.summarize()
    assert summary.avg_rms == 0.5
    assert summary.avg_tempo == 120.0
    assert summary.successful == 2


def test_none_duration_is_treated_as_unknown():
    from bird_mach.batch.result_aggregator import ResultAggregator
    agg = ResultAggregator()
    agg.add({"duration_s": None})
    agg.add({"duration_s": 2.5})
    assert agg.summarize().total_duration_s == 2.5
