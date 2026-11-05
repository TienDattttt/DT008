# Independent execution QA

The current script and its archived copy have the same SHA-256 as result.json.
The core and metric source hashes also agree. Core source was not modified.

An independent reviewer remeasured the saved PNGs and ciphertext payloads without
calling petri_cipher.metrics. All printed entropy, correlations, GVD, lossless
recovery, wrong-key metrics, differential NPCR/UACI and CPA counts agree.

The key archives differ by exactly one marking bit; input/output matrices agree.
The primary, differential and second-CPA blobs share the recorded nonce. These
are full cipher calls in the executed script, with no cached-keystream replay.

Trace totals are 263424 SHA-256 calls: 1280 discarded initialization steps and
262144 pixel steps. Halt events are 118 during initialization and 52743 during
pixel processing. Injected tokens equal five times the number of recovery batches.
Observer unit tests also detect deliberately added hashes and wrong output bytes.

The run passes 20 of 22 checks. Only the requested differential thresholds fail.
Exit code 1 reports those failed thresholds; it is not an execution exception.

Timing is one measured roundtrip after one complete untimed warm-up. It excludes
instrumentation. result.json records timing_repeats=1 and timing_warmup_roundtrips=1.
The nested config is the source project profile; its timing.repeats=3 is not used
by this standalone script. The measured values are not three-run averages.

The complete test suite passes 107 tests; Ruff check and format check pass.
The CPA percentage and wrong-key distortion diagnostics do not prove general
cryptographic security or complete randomness.
