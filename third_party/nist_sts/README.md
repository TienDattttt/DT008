# Official NIST Statistical Test Suite 2.1.2

Source: <https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software>.
The complete official `sts-2_1_2.zip` archive is retained unchanged. Its SHA-256 is
`0238d2f1d26e120e3cc748ed2d4c674cdc636de37fc4027c76cc2a394fff9157`.
This is a hash of our official download, not an upstream signed checksum.

`source/` contains byte-for-byte original C sources, headers, makefile, the
default nonoverlapping template file (`template9`), and NIST's `data.e` reference
stream. The source code includes its original permission notices. No statistical
algorithm or source file is patched. `-fcommon` accommodates the legacy global
declarations. Zig 0.13.0 supplies the Windows C toolchain; its archive hash comes
from the official Zig download index. Build logs and executable provenance are
under `.tools/nist_sts/`.

Build from the project root:

```powershell
.\.venv\Scripts\python.exe scripts/setup_nist.py --validate
```

The validation runs the original `data.e` sample and checks all 16 values shown
in NIST SP 800-22r1a Appendix B, Example #2. A tolerance of 0.000002 covers
six-decimal output precision; it does not change the test results. The detailed
validation report is `third_party/nist_sts/validation.json`, with the full raw
reference run retained under `.tools/nist_reference/`.

Run all 15 test families, using one 1,000,000-bit sequence and the original STS
defaults:

```powershell
.\.venv\Scripts\python.exe -m petri_cipher.nist results/reproduction/keystream.bin results/reproduction/nist
```

The paper does not disclose the sequence length, number of sequences, or test
parameters used for its Table 1. The chosen protocol therefore cannot reproduce
those exact p-values. NIST recommends 1,000,000 bits for its spectral test.
Raw STS results are kept, including 148 nonoverlapping template p-values, two
cumulative-sum p-values, two serial p-values, eight random-excursion p-values,
and 18 random-excursion-variant p-values per sequence. Their families are never
collapsed into a single invented p-value.

For one sequence, only first-level p-values are interpreted. The original
`finalAnalysisReport.txt` is retained for audit, but its second-level uniformity
and proportion analysis cannot support a claim from one sequence. If a random
excursion test reports fewer than 500 cycles, the wrapper reports that sequence
as not applicable rather than treating STS's placeholder zeros as failures.

The wrapper preserves the original binary input order: most significant bit
first within each byte. The sequence length must be divisible by 32 because the
official binary reader consumes four bytes at a time. Extra bytes in the input
are not tested and their count is recorded.

## NIST software disclaimer

NIST states that the software was developed by employees of the US Federal
Government in their official duties, is in the public domain under 17 USC 105,
and is an experimental system supplied without guarantees. See the official
download page and the full notices at the start of `source/src/assess.c`.
