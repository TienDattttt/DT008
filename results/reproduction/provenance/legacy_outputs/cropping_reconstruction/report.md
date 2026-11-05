# Figure 10 occlusion reconstruction

This is a separately declared reconstruction, not exact replication of Table 7.
The official Waterloo camera image visually matches Figure 10. The authors' original
file bytes, input resolution, masks and random seed are not available.

The original 256 x 256 grayscale TIFF was used without pixel transformations.
Each selected ciphertext pixel was replaced with zero; ciphertext length and nonce
were preserved. Every result below was measured after full deterministic decryption.

## Measured reconstruction

| Case | Effective area (%) | MSE | PSNR (dB) | Global SSIM | Local SSIM |
| --- | ---: | ---: | ---: | ---: | ---: |
| corner | 19.830322 | 1418.741104 | 16.611772 | 0.834700 | 0.797097 |
| center | 14.955139 | 1960.478394 | 15.207183 | 0.746793 | 0.828683 |
| random | 35.125732 | 3563.733704 | 12.611751 | 0.568169 | 0.568980 |

## Published Table 7 reference values

These values are transcribed references, not output of this reconstruction.

| Case | Effective area (%) | MSE | PSNR (dB) | SSIM |
| --- | ---: | ---: | ---: | ---: |
| corner | 19.77 | 1437.56 | 16.55 | 0.7963 |
| center | 14.91 | 1943.84 | 15.24 | 0.8305 |
| random | 32.87 | 2841.69 | 13.60 | 0.6059 |

SSIM implementation details in the paper are incomplete. Global SSIM follows its
literal equation; local SSIM uses the same documented scikit-image convention as
the main experiment. These columns are not interchangeable.

The mask side is floor(sqrt(nominal fraction * pixel count)). Center placement
uses integer floor offsets. Four corner squares use the four image corners.
Random squares draw top then left using the configured PCG64 seed, with overlap
allowed. All coordinates, masks and actual areas are saved in the run directory.
No mask, seed, image or parameter was adjusted to fit the published values.

![Occluded ciphertext and recovered images](occlusion_grid.png)

Source: https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273

Image: https://links.uwaterloo.ca/Repository/TIF/camera.tif
