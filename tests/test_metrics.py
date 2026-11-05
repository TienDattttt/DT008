import math

import numpy as np
import pytest

from petri_cipher.metrics import (
    correlations,
    differential,
    entropy,
    global_ssim,
    gvd,
    image_metrics,
    mae,
    mse,
    psnr,
)


def test_entropy_known_distributions():
    assert entropy(np.zeros((16, 16), dtype=np.uint8)) == 0
    assert entropy(np.arange(256, dtype=np.uint8).reshape(16, 16)) == 8


def test_metrics_do_not_overflow_unsigned_pixels():
    zeros = np.zeros((8, 8), dtype=np.uint8)
    maximum = np.full((8, 8), 255, dtype=np.uint8)
    assert mse(zeros, maximum) == 65025
    assert mae(zeros, maximum) == 255
    assert psnr(zeros, maximum) == 0
    assert differential(zeros, maximum) == {"npcr": 100, "uaci": 100}


def test_exact_recovery_metrics():
    image = np.arange(256, dtype=np.uint8).reshape(16, 16)
    measured = image_metrics(image, image, image)
    assert measured["mse_decrypted"] == 0
    assert measured["ssim_decrypted"] == 1
    assert math.isinf(psnr(image, image))
    assert gvd(image, image) == 0


def test_literal_ssim_equation_with_known_population_moments():
    first = np.array([[0, 2], [0, 2]], dtype=np.uint8)
    second = np.array([[2, 0], [2, 0]], dtype=np.uint8)
    # Both means=1, population variances=1, population covariance=-1.
    c2 = (0.03 * 255) ** 2
    assert global_ssim(first, second) == pytest.approx((c2 - 2) / (c2 + 2))


def test_differential_uses_image_size_and_255():
    first = np.zeros((8, 8), dtype=np.uint8)
    second = first.copy()
    second[0, 0] = 128
    actual = differential(first, second)
    assert actual["npcr"] == 100 / 64
    assert actual["uaci"] == pytest.approx(100 * 128 / (64 * 255))


def test_constant_correlation_is_explicitly_undefined():
    assert all(value is None for value in correlations(np.zeros((8, 8), np.uint8)).values())


def test_rejects_different_shapes():
    with pytest.raises(ValueError):
        mse(np.zeros((8, 8), np.uint8), np.zeros((9, 9), np.uint8))
