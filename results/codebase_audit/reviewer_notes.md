# Independent review closure

The core, security, and metric/notebook reviews read the current source and the
archived article directly. None found a production algorithm or formula defect.

- Algorithm 1: dense enabling, five-token halt batches, weighted transition
  selection, matrix orientation, complete-state SHA-256 and digest byte zero agree.
- Algorithm 2: nonce XOR, unweighted sum seed, discarded warm-up hashes, IV zero
  and incoming-ciphertext feedback on decryption agree.
- All ten security analyses exist. Structural key count is distinct from the
  public seeded fixture. Benchmark nonce reuse is an explicit protocol deviation.
- MSE, MAE, PSNR, global SSIM and GVD were independently remeasured on all five
  complete image pairs; raw timing means agree with the saved repetitions.
- Supplemental SSIM and Figure 10 masks do not establish the authors' exact
  settings or masks. Differential and NIST differences remain reported.

Final evidence QA independently checked all 131 reference comparisons, 65 metric
comparisons, 651 verifier checks and all 345 current baseline hashes. Both new
64-byte plaintext API probes decrypt correctly using their stored nonce prefixes;
the two nonces differ. Wrong key differs by exactly one marking bit. Official
NIST outputs reparse as 15 families, 188 subtests: 161 pass, 1 fail, 26 N/A.

The audit did not rerun image timing benchmarks, official STS or notebook Run All.
The notebook's existing default-mode execution was validated. Its full REBUILD
branch has not been exercised as part of that notebook validation.

Final report QA caught and corrected one draft wording error: notebook noise
experiments use cached-keystream replay decryption, not the full decryption API.
Full API operations are present for Clock roundtrip, wrong key and cropping.
The independent reference and replay tests check the equivalence separately.

Two new tests cover default nonce requests and secret-key archive contents.
The complete suite passes 103 tests. Production cipher, science configuration,
historical measurements and notebook were not modified.
