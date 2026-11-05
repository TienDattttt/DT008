"""Independent checks of state evolution, feedback, and deterministic recovery."""

import hashlib
import random

import numpy as np
import pytest

from petri_cipher.core import (
    CipherConfig,
    PetriGenerator,
    SecretKey,
    decrypt,
    decrypt_with_keystream,
    encrypt,
    encrypt_with_keystream,
    extract_keystream,
    generate_key,
    generate_keystream,
    load_key,
    save_key,
)


@pytest.fixture(scope="module")
def key():
    return generate_key(12345)


def reference_stream(key, nonce, config, length):
    """Direct dense transcription, independent from the optimized class."""
    marking = key.initial_marking.copy()
    for index, value in enumerate(nonce):
        marking[index] ^= value
    rng = random.Random(sum(int(value) for value in marking))
    result = bytearray()
    steps = config.mixing_steps + config.warmup_steps
    for step in range(steps + length):
        auxiliary = rng.randrange(256)
        enabled = [t for t in range(256) if np.all(marking >= key.input_matrix[:, t])]
        counter = 0
        while not enabled:
            for _ in range(5):
                marking[(auxiliary + counter) % 256] += 1
                counter += 1
            enabled = [t for t in range(256) if np.all(marking >= key.input_matrix[:, t])]
        weighted = sum((p + 1) * int(marking[p]) for p in range(256))
        transition = enabled[weighted % len(enabled)]
        marking = marking - key.input_matrix[:, transition] + key.output_matrix[transition]
        value = hashlib.sha256(marking.astype("<i8").tobytes()).digest()[0]
        if step >= steps:
            result.append(value)
    return bytes(result)


def test_matches_direct_algorithm_transcription(key):
    config = CipherConfig(16, 7, 13)
    nonce = bytes(range(16))
    assert generate_keystream(key, nonce, config, 100) == reference_stream(key, nonce, config, 100)


def test_dense_and_filtered_enabling_agree(key):
    generator = PetriGenerator(key, bytes(16), CipherConfig(16, 0, 0))
    rng = np.random.default_rng(5)
    for _ in range(25):
        generator.marking[:] = rng.integers(0, 10, size=256)
        expected = np.flatnonzero(np.all(key.input_matrix <= generator.marking[:, None], axis=0))
        np.testing.assert_array_equal(generator.enabled_transitions(), expected)


def test_halt_recovery_injects_five_then_rechecks():
    inputs = np.full((256, 256), 4, dtype=np.int64)
    key = SecretKey(inputs, inputs.T, np.full(256, 10, dtype=np.int64))
    generator = PetriGenerator(key, bytes(16), CipherConfig(16, 0, 0))
    generator.marking[:] = 0
    generator.evolve(0)
    assert generator.injections == 1025  # 1024 required; stop only after a complete batch.
    assert generator.marking[0] == 5
    assert np.all(generator.marking[1:] == 4)


def test_marking_does_not_wrap_at_255():
    key = SecretKey(
        np.zeros((256, 256), dtype=np.int64),
        np.ones((256, 256), dtype=np.int64),
        np.full(256, 255, dtype=np.int64),
    )
    generator = PetriGenerator(key, bytes(16), CipherConfig(16, 0, 0))
    generator.next_byte()
    assert np.all(generator.marking == 256)


@pytest.mark.parametrize("length", [0, 1, 257, 4096])
def test_round_trip_and_replay(key, length):
    config = CipherConfig(16, 3, 5)
    nonce = bytes(range(16))
    plaintext = random.Random(42).randbytes(length)
    blob = encrypt(plaintext, key, config, nonce)
    assert blob[:16] == nonce
    assert len(blob) == length + 16
    assert decrypt(blob, key, config) == plaintext
    stream = generate_keystream(key, nonce, config, length)
    assert encrypt_with_keystream(plaintext, stream) == blob[16:]
    assert decrypt_with_keystream(blob[16:], stream) == plaintext
    assert extract_keystream(plaintext, blob[16:]) == stream


def test_default_encryption_requests_fresh_nonce_each_time(key, monkeypatch):
    config = CipherConfig(16, 3, 5)
    nonces = (bytes(range(16)), bytes(reversed(range(16))))
    requested_sizes = []

    def entropy_source(size):
        requested_sizes.append(size)
        return nonces[len(requested_sizes) - 1]

    monkeypatch.setattr("petri_cipher.core.secrets.token_bytes", entropy_source)
    plaintext = bytes(range(64))
    fingerprint = key.fingerprint()
    for expected_nonce in nonces:
        blob = encrypt(plaintext, key, config)
        assert blob[: config.nonce_bytes] == expected_nonce
        assert len(blob) == len(plaintext) + config.nonce_bytes
        assert decrypt(blob, key, config) == plaintext
    assert requested_sizes == [config.nonce_bytes, config.nonce_bytes]
    assert key.fingerprint() == fingerprint


def test_saved_key_contains_only_secret_components(key, tmp_path):
    path = tmp_path / "key.npz"
    save_key(key, path)
    with np.load(path, allow_pickle=False) as archive:
        assert set(archive.files) == {"input_matrix", "output_matrix", "initial_marking"}
    assert load_key(path).fingerprint() == key.fingerprint()


def test_fixed_nonce_differential_identity(key):
    config = CipherConfig(16, 0, 0)
    first = bytes(range(100))
    altered = bytearray(first)
    altered[50] ^= 1
    c1 = encrypt(first, key, config, bytes(16))[16:]
    c2 = encrypt(bytes(altered), key, config, bytes(16))[16:]
    difference = np.frombuffer(c1, np.uint8) ^ np.frombuffer(c2, np.uint8)
    assert np.all(difference[:50] == 0)
    assert np.all(difference[50:] == 1)


def test_ciphertext_corruption_affects_current_and_next_byte(key):
    config = CipherConfig(16, 0, 0)
    plaintext = bytes(range(100))
    blob = bytearray(encrypt(plaintext, key, config, bytes(16)))
    blob[16 + 50] ^= 7
    recovered = decrypt(bytes(blob), key, config)
    differences = np.frombuffer(plaintext, np.uint8) ^ np.frombuffer(recovered, np.uint8)
    assert np.flatnonzero(differences).tolist() == [50, 51]
    assert differences[50] == differences[51] == 7


def test_key_constraints_persistence_and_immutability(key, tmp_path):
    assert np.all(key.output_matrix.sum(axis=1) >= key.input_matrix.sum(axis=0))
    with pytest.raises(ValueError):
        key.initial_marking[0] = 10
    path = tmp_path / "key.npz"
    save_key(key, path)
    assert load_key(path).fingerprint() == key.fingerprint()
    assert generate_key(12345).fingerprint() == key.fingerprint()


def test_rejects_invalid_nonce_and_truncated_blob(key):
    with pytest.raises(ValueError, match="nonce length"):
        encrypt(b"test", key, CipherConfig(), b"short")
    with pytest.raises(ValueError, match="shorter"):
        decrypt(b"short", key, CipherConfig())
