"""Check exploratory shortcuts against the full cipher and controlled masks."""

import numpy as np
import pytest

from petri_cipher import core, metrics
from scripts.study_differential import suffix_metrics
from scripts.study_occlusion import extract_mask


@pytest.mark.parametrize("delta", [0, 1, 7, 127, 128, 255])
def test_suffix_histogram_matches_full_algorithm2(delta):
    key = core.generate_key(730)
    config = core.CipherConfig(16, 0, 0)
    nonce = bytes(range(16))
    original = bytes(range(64))
    base = np.frombuffer(core.encrypt(original, key, config, nonce)[16:], np.uint8)
    for index in (0, 17, 63):
        changed = bytearray(original)
        changed[index] ^= delta
        actual = np.frombuffer(core.encrypt(bytes(changed), key, config, nonce)[16:], np.uint8)
        histogram = np.bincount(base[index:], minlength=256).astype(np.int64)
        expected = metrics.differential(base.reshape(8, 8), actual.reshape(8, 8))
        assert suffix_metrics(histogram, len(original), delta) == pytest.approx(expected)


def test_figure_mask_retains_edge_regions_and_removes_cipher_speckles():
    panel = np.full((30, 30), 160, np.uint8)
    panel[:7, :7] = 20
    panel[15:22, 15:22] = 20
    panel[10, 10] = 0
    expected = np.zeros_like(panel, dtype=bool)
    expected[:7, :7] = True
    expected[15:22, 15:22] = True
    actual = extract_mask(panel, panel.shape, 80, minimum_component=20)
    np.testing.assert_array_equal(actual, expected)
    projected = extract_mask(panel, (60, 60), 80, minimum_component=20)
    np.testing.assert_array_equal(projected, np.repeat(np.repeat(expected, 2, 0), 2, 1))
