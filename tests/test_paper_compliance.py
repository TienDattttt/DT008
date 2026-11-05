"""Check that the compliance observer detects real hash and recovery behavior."""

import pytest

from petri_cipher import core
from scripts.verify_paper_compliance import forced_halt_probe, trace_encryption


@pytest.fixture(scope="module")
def key():
    return core.generate_key(730)


def test_observer_counts_phases_without_changing_cipher(key):
    config = core.CipherConfig(16, 3, 5)
    plaintext, nonce = bytes(range(32)), bytes(range(16))
    expected = core.encrypt(plaintext, key, config, nonce)
    original_hashlib, original_generator = core.hashlib, core.PetriGenerator
    actual, trace = trace_encryption(plaintext, key, config, nonce)
    assert actual == expected
    assert core.hashlib is original_hashlib
    assert core.PetriGenerator is original_generator
    for phase, steps in (("warmup", 8), ("pixels", 32)):
        assert trace[phase]["steps"] == trace[phase]["sha256_calls"] == steps
        assert trace[phase]["one_hash_per_step"]
        assert trace[phase]["full_state_hashed"]
        assert trace[phase]["digest_byte_zero"]


@pytest.mark.parametrize("fault", ["extra_hash", "wrong_byte"])
def test_observer_detects_hash_or_extraction_fault(key, monkeypatch, fault):
    original_next = core.PetriGenerator.next_byte

    def faulty_next(generator):
        value = original_next(generator)
        if fault == "extra_hash":
            core.hashlib.sha256(b"unexpected extra hash")
            return value
        return value ^ 1

    monkeypatch.setattr(core.PetriGenerator, "next_byte", faulty_next)
    _, trace = trace_encryption(bytes(range(8)), key, core.CipherConfig(16, 1, 1), bytes(16))
    for counts in trace.values():
        if fault == "extra_hash":
            assert counts["sha256_calls"] == 2 * counts["steps"]
            assert not counts["one_hash_per_step"]
            assert not counts["full_state_hashed"]
        else:
            assert not counts["digest_byte_zero"]


def test_forced_halt_distinguishes_events_tokens_and_batches():
    observed = forced_halt_probe()
    # 4 tokens/place * 256 places; recovery stops only after a full batch of 5.
    expected_tokens = ((4 * 256 + 4) // 5) * 5
    assert observed["halt_events"] == 1
    assert observed["injected_tokens"] == expected_tokens
    assert observed["recovery_batches"] == expected_tokens // 5
    assert observed["sha256_input_bytes"] == [256 * 8]
    assert (observed["marking_min"], observed["marking_max"]) == (4, 5)
