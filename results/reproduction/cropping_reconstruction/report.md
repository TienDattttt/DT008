# Figure 10 occlusion reconstruction

Declared reconstruction, not exact replication of Table 7. The official Waterloo camera candidate visually matches Figure 10; author-original pixels, resolution and masks remain unverified.

Input: 256 x 256, unchanged 8-bit grayscale TIFF. Selected ciphertext pixels were replaced with zero, preserving length and nonce.

## Measured reconstruction

| Case | Effective area % | MSE | PSNR dB | Global SSIM | Local SSIM |
| --- | --- | --- | --- | --- | --- |
| corner | 19.830322 | 1418.741104 | 16.611772 | 0.834700 | 0.797097 |
| center | 14.955139 | 1960.478394 | 15.207183 | 0.746793 | 0.828683 |
| random | 35.125732 | 3563.733704 | 12.611751 | 0.568169 | 0.568980 |

## Published Table 7 reference

The following values are references, never inputs to mask generation or metrics.

| Case | Effective area % | MSE | PSNR dB | SSIM |
| --- | --- | --- | --- | --- |
| corner | 19.77 | 1437.56 | 16.55 | 0.7963 |
| center | 14.91 | 1943.84 | 15.24 | 0.8305 |
| random | 32.87 | 2841.69 | 13.6 | 0.6059 |

Mask coordinates, rounding rules and seeds are saved in config.json and rectangles.json. No mask was adjusted to fit Table 7. Global and local SSIM are reported separately with the conventions documented for the main study.

![Occluded ciphertext and recovered images](occlusion_grid.png)

[Article](https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273)
