"""Image metrics with explicit pixel comparisons and floating-point arithmetic."""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray
from skimage.metrics import structural_similarity

ImageArray = NDArray[np.uint8]


def _pair(first: ImageArray, second: ImageArray) -> tuple[NDArray, NDArray]:
    if first.shape != second.shape or first.ndim != 2:
        raise ValueError("metrics require two grayscale images of equal shape")
    return first.astype(np.float64), second.astype(np.float64)


def entropy(image: ImageArray) -> float:
    counts = np.bincount(image.ravel(), minlength=256)
    probabilities = counts[counts > 0] / image.size
    return float(-np.sum(probabilities * np.log2(probabilities)))


def correlations(image: ImageArray) -> dict[str, float | None]:
    """Pearson correlation using all adjacent pairs (sampling unspecified in paper)."""
    pairs = {
        "horizontal": (image[:, :-1], image[:, 1:]),
        "vertical": (image[:-1, :], image[1:, :]),
        "diagonal": (image[:-1, :-1], image[1:, 1:]),
    }
    result = {}
    for direction, (first, second) in pairs.items():
        a, b = first.astype(np.float64).ravel(), second.astype(np.float64).ravel()
        a -= a.mean()
        b -= b.mean()
        denominator = float(np.sqrt(np.dot(a, a) * np.dot(b, b)))
        result[direction] = float(np.dot(a, b) / denominator) if denominator else None
    return result


def mse(first: ImageArray, second: ImageArray) -> float:
    a, b = _pair(first, second)
    return float(np.mean((a - b) ** 2))


def mae(first: ImageArray, second: ImageArray) -> float:
    a, b = _pair(first, second)
    return float(np.mean(np.abs(a - b)))


def psnr(first: ImageArray, second: ImageArray) -> float:
    error = mse(first, second)
    return 10 * math.log10(255**2 / error) if error else math.inf


def ssim(first: ImageArray, second: ImageArray) -> float:
    """Explicitly configured local-window SSIM diagnostic."""
    _pair(first, second)
    return float(
        structural_similarity(
            first,
            second,
            data_range=255,
            win_size=7,
            gaussian_weights=False,
            use_sample_covariance=True,
            K1=0.01,
            K2=0.03,
        )
    )


def global_ssim(first: ImageArray, second: ImageArray) -> float:
    """Literal Equation 12 using whole-image population moments."""
    a, b = _pair(first, second)
    mean_a, mean_b = float(a.mean()), float(b.mean())
    centered_a, centered_b = a - mean_a, b - mean_b
    variance_a = float(np.mean(centered_a**2))
    variance_b = float(np.mean(centered_b**2))
    covariance = float(np.mean(centered_a * centered_b))
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    numerator = (2 * mean_a * mean_b + c1) * (2 * covariance + c2)
    denominator = (mean_a**2 + mean_b**2 + c1) * (variance_a + variance_b + c2)
    return numerator / denominator


def _average_neighbor_difference(image: ImageArray) -> float:
    pixels = image.astype(np.float64)
    center = pixels[1:-1, 1:-1]
    difference = sum(
        (center - neighbor) ** 2
        for neighbor in (pixels[:-2, 1:-1], pixels[2:, 1:-1], pixels[1:-1, :-2], pixels[1:-1, 2:])
    )
    return float(np.mean(difference / 4))


def gvd(original: ImageArray, encrypted: ImageArray) -> float:
    _pair(original, encrypted)
    before = _average_neighbor_difference(original)
    after = _average_neighbor_difference(encrypted)
    return (after - before) / (after + before) if after + before else 0.0


def differential(first: ImageArray, second: ImageArray) -> dict[str, float]:
    a, b = _pair(first, second)
    return {
        "npcr": float(np.mean(a != b) * 100),
        "uaci": float(np.mean(np.abs(a - b)) / 255 * 100),
    }


def recovery_metrics(original: ImageArray, recovered: ImageArray) -> dict[str, float]:
    return {
        "mse": mse(original, recovered),
        "psnr": psnr(original, recovered),
        "ssim": ssim(original, recovered),
        "ssim_global": global_ssim(original, recovered),
    }


def image_metrics(original: ImageArray, encrypted: ImageArray, decrypted: ImageArray) -> dict:
    return {
        "entropy": entropy(encrypted),
        "correlation": correlations(encrypted),
        "correlation_original": correlations(original),
        "mse_encrypted": mse(original, encrypted),
        "mae_encrypted": mae(original, encrypted),
        "psnr_encrypted": psnr(original, encrypted),
        "ssim_encrypted": ssim(original, encrypted),
        "ssim_global_encrypted": global_ssim(original, encrypted),
        "mse_decrypted": mse(original, decrypted),
        "ssim_decrypted": ssim(original, decrypted),
        "ssim_global_decrypted": global_ssim(original, decrypted),
        "gvd": gvd(original, encrypted),
    }
