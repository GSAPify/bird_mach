"""Tests for onset patterns."""
import numpy as np
from bird_mach.spectral.onset_patterns import compute_onset_pattern, classify_rhythm

class TestOnsetPatterns:
    def test_regular(self):
        times = np.arange(0, 4, 0.5)
        result = compute_onset_pattern(times)
        assert result["regularity"] > 0.9

    def test_density(self):
        times = np.linspace(0, 1, 10)
        result = compute_onset_pattern(times)
        assert result["density"] > 5

    def test_classify(self):
        assert classify_rhythm(0.9, 4) == "metronomic"
        assert classify_rhythm(0.3, 0.5) == "sparse"

    def test_too_few(self):
        result = compute_onset_pattern(np.array([0.0, 1.0]))
        assert result["regularity"] == 0.0


def test_unsorted_onsets_give_the_same_pattern_as_sorted():
    import numpy as np
    from bird_mach.spectral.onset_patterns import compute_onset_pattern
    ordered = compute_onset_pattern(np.array([0.0, 1.0, 2.0, 3.0]))
    shuffled = compute_onset_pattern(np.array([3.0, 1.0, 2.0, 0.0]))
    assert shuffled == ordered
    assert shuffled["mean_interval_s"] > 0
    assert 0.0 <= shuffled["regularity"] <= 1.0
