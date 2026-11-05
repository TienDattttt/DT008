"""Figures rendered from measured arrays and recorded experiment results."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


def _save(figure: plt.Figure, path: Path) -> None:
    figure.tight_layout()
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)


def image_grid(images: dict, path: Path) -> None:
    """Show original, ciphertext and actual decrypted images in three rows."""
    names = list(images)
    figure, axes = plt.subplots(3, len(names), figsize=(3 * len(names), 8), squeeze=False)
    for column, name in enumerate(names):
        for row, field in enumerate(("original", "encrypted", "decrypted")):
            image = images[name][field]
            axes[row, column].imshow(image, cmap="gray", vmin=0, vmax=255)
            axes[row, column].set_axis_off()
            if row == 0:
                height, width = image.shape
                axes[row, column].set_title(f"{name.title()}\n{width} x {height}")
        for row, label in enumerate(("Original", "Encrypted", "Decrypted")):
            axes[row, 0].text(
                -0.1,
                0.5,
                label,
                transform=axes[row, 0].transAxes,
                rotation=90,
                va="center",
                ha="right",
            )
    _save(figure, path)


def histograms(images: dict, path: Path) -> None:
    figure, axes = plt.subplots(len(images), 2, figsize=(11, 2.3 * len(images)), squeeze=False)
    for row, (name, arrays) in enumerate(images.items()):
        for column, field in enumerate(("original", "encrypted")):
            counts = np.bincount(arrays[field].ravel(), minlength=256)
            axes[row, column].bar(np.arange(256), counts, width=1, color="#235b88")
            axes[row, column].set(
                xlim=(0, 255),
                title=f"{name.title()}: {field}",
                xlabel="Gray level",
                ylabel="Pixel count",
            )
    _save(figure, path)


def _adjacent(image: np.ndarray, direction: str) -> tuple[np.ndarray, np.ndarray]:
    if direction == "horizontal":
        return image[:, :-1].ravel(), image[:, 1:].ravel()
    if direction == "vertical":
        return image[:-1, :].ravel(), image[1:, :].ravel()
    return image[:-1, :-1].ravel(), image[1:, 1:].ravel()


def correlation_scatter(images: dict, folder: Path, seed: int) -> list[str]:
    """Use a fixed sample only for plotting; numerical metrics use all pairs."""
    paths = []
    rng = np.random.default_rng(seed)
    for name, arrays in images.items():
        figure, axes = plt.subplots(2, 3, figsize=(10, 6), squeeze=False)
        for row, field in enumerate(("original", "encrypted")):
            for column, direction in enumerate(("horizontal", "vertical", "diagonal")):
                first, second = _adjacent(arrays[field], direction)
                indices = rng.choice(first.size, size=min(3000, first.size), replace=False)
                axes[row, column].scatter(
                    first[indices],
                    second[indices],
                    s=1,
                    alpha=0.35,
                    color="#235b88",
                    rasterized=True,
                )
                axes[row, column].set(
                    xlim=(0, 255),
                    ylim=(0, 255),
                    title=f"{field}: {direction}",
                    xlabel="Pixel intensity",
                    ylabel="Adjacent intensity",
                )
        figure.suptitle(f"{name.title()}: fixed sample of up to 3,000 adjacent pairs")
        path = folder / f"correlation_{name}.png"
        _save(figure, path)
        paths.append(path.name)
    return paths


def key_sensitivity(images: dict, wrong_images: dict, path: Path) -> None:
    figure, axes = plt.subplots(
        len(wrong_images), 3, figsize=(10, 3.4 * len(wrong_images)), squeeze=False
    )
    for row, (name, wrong) in enumerate(wrong_images.items()):
        for column, (label, array) in enumerate(
            (
                ("Original", images[name]["original"]),
                ("Correct-key decryption", images[name]["decrypted"]),
                ("One-bit marking change", wrong),
            )
        ):
            axes[row, column].imshow(array, cmap="gray", vmin=0, vmax=255)
            axes[row, column].set(title=f"{name.title()}: {label}")
            axes[row, column].set_axis_off()
    _save(figure, path)


def noise_grid(noise_images: list[dict], path: Path) -> None:
    figure, axes = plt.subplots(
        2, len(noise_images), figsize=(3 * len(noise_images), 6), squeeze=False
    )
    for column, case in enumerate(noise_images):
        for row, field in enumerate(("encrypted", "recovered")):
            axes[row, column].imshow(case[field], cmap="gray", vmin=0, vmax=255)
            axes[row, column].set_axis_off()
            axes[row, column].set_title(f"{case['density']:.0%}: {field}")
    _save(figure, path)


def differential_positions(results: dict, path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(11, 4))
    fractions = np.linspace(0, 1, 200)
    axes[0].plot(fractions, 100 * (1 - fractions), "--", color="black", label="XOR recurrence")
    axes[1].plot(
        fractions,
        100 * (1 - fractions) / 255,
        "--",
        color="black",
        label="XOR recurrence for bit 0 flip",
    )
    for name, cases in results.items():
        x = [case["index"] / case["pixel_count"] for case in cases]
        axes[0].plot(x, [case["npcr"] for case in cases], "o", label=name.title(), alpha=0.7)
        axes[1].plot(x, [case["uaci"] for case in cases], "o", label=name.title(), alpha=0.7)
    for axis, ylabel in zip(axes, ("NPCR (%)", "UACI (%)"), strict=False):
        axis.set(xlabel="Changed byte index / image byte count", ylabel=ylabel)
        axis.grid(alpha=0.2)
        axis.legend(fontsize=8)
    figure.suptitle("One-pixel bit-0 change, same key and nonce; cached identical keystream")
    _save(figure, path)


def cpa_grid(cases: list[dict], path: Path) -> None:
    figure, axes = plt.subplots(len(cases), 4, figsize=(12, 3.2 * len(cases)), squeeze=False)
    for row, case in enumerate(cases):
        columns = (
            (case["first_name"].title(), case["first"]),
            (case["second_name"].title(), case["second"]),
            ("Plaintext XOR", case["plain_xor"]),
            ("Ciphertext XOR, fresh nonce", case["cipher_xor"]),
        )
        for column, (label, array) in enumerate(columns):
            axes[row, column].imshow(array, cmap="gray", vmin=0, vmax=255)
            axes[row, column].set_title(label)
            axes[row, column].set_axis_off()
    _save(figure, path)


def create_figures(
    output: Path,
    images: dict,
    summary: dict,
    wrong_images: dict,
    noise_images: list[dict],
    cpa_images: list[dict],
) -> list[str]:
    folder = output / "figures"
    folder.mkdir(exist_ok=True)
    image_grid(images, folder / "image_grid.png")
    histograms(images, folder / "histograms.png")
    names = ["image_grid.png", "histograms.png"]
    names.extend(correlation_scatter(images, folder, summary["metadata"]["seed"]))
    differential_positions(summary["differential"], folder / "differential_positions.png")
    names.append("differential_positions.png")
    if wrong_images:
        key_sensitivity(images, wrong_images, folder / "key_sensitivity.png")
        names.append("key_sensitivity.png")
    if noise_images:
        noise_grid(noise_images, folder / "noise.png")
        names.append("noise.png")
    if cpa_images:
        cpa_grid(cpa_images, folder / "cpa.png")
        names.append("cpa.png")
    return [f"figures/{name}" for name in names]
