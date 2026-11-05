"""Algorithms 1 and 2, with explicit choices for unspecified representations.

See docs/algorithm_spec.md and docs/reproduction_choices.md. This is an
educational implementation, with no claim of proven cryptographic security.
"""

from __future__ import annotations

import hashlib
import random
import secrets
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

IntArray = NDArray[np.int64]
PLACES = 256


@dataclass(frozen=True)
class CipherConfig:
    """Operational choices not numerically specified by the paper."""

    nonce_bytes: int = 16
    mixing_steps: int = 256
    warmup_steps: int = 1024

    def __post_init__(self) -> None:
        if not 1 <= self.nonce_bytes <= PLACES:
            raise ValueError("nonce_bytes must be between 1 and 256")
        if self.mixing_steps < 0 or self.warmup_steps < 0:
            raise ValueError("mixing_steps and warmup_steps must be nonnegative")


@dataclass(frozen=True)
class SecretKey:
    """Input matrix I, output matrix O, and initial marking M0."""

    input_matrix: IntArray
    output_matrix: IntArray
    initial_marking: IntArray

    def __post_init__(self) -> None:
        for name, shape in (
            ("input_matrix", (PLACES, PLACES)),
            ("output_matrix", (PLACES, PLACES)),
            ("initial_marking", (PLACES,)),
        ):
            array = np.asarray(getattr(self, name))
            if array.shape != shape or not np.issubdtype(array.dtype, np.integer):
                raise ValueError(f"{name} must be an integer array of shape {shape}")
            array = np.array(array, dtype=np.int64, copy=True)
            array.setflags(write=False)
            object.__setattr__(self, name, array)
        if np.any((self.input_matrix < 0) | (self.input_matrix > 4)):
            raise ValueError("input arc weights must be in [0, 4]")
        if np.any((self.output_matrix < 0) | (self.output_matrix > 4)):
            raise ValueError("this key profile uses output arc weights in [0, 4]")
        if np.any((self.initial_marking < 10) | (self.initial_marking > 255)):
            raise ValueError("initial marking entries must be in [10, 255]")
        if np.any(self.output_matrix.sum(axis=1) < self.input_matrix.sum(axis=0)):
            raise ValueError("output row sums must cover corresponding input column sums")

    def fingerprint(self) -> str:
        digest = hashlib.sha256()
        for array in (self.input_matrix, self.output_matrix, self.initial_marking):
            digest.update(array.astype("<i8", copy=False).tobytes(order="C"))
        return digest.hexdigest()


def generate_key(seed: int) -> SecretKey:
    """Generate a reproducible experimental key, not a production secret.

    O's adjustment procedure is not supplied by the authors. This profile adds
    one token of arc weight at a random unsaturated entry until each deficit is
    filled; every output entry stays in [0, 4].
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    inputs = rng.integers(0, 5, size=(PLACES, PLACES), dtype=np.int64)
    outputs = rng.integers(0, 5, size=(PLACES, PLACES), dtype=np.int64)
    for transition in range(PLACES):
        deficit = int(inputs[:, transition].sum() - outputs[transition].sum())
        for _ in range(max(0, deficit)):
            candidates = np.flatnonzero(outputs[transition] < 4)
            place = int(rng.choice(candidates))
            outputs[transition, place] += 1
    initial = rng.integers(10, 256, size=PLACES, dtype=np.int64)
    return SecretKey(inputs, outputs, initial)


def save_key(key: SecretKey, path: Path) -> None:
    np.savez_compressed(
        path,
        input_matrix=key.input_matrix,
        output_matrix=key.output_matrix,
        initial_marking=key.initial_marking,
    )


def load_key(path: Path) -> SecretKey:
    with np.load(path, allow_pickle=False) as archive:
        return SecretKey(
            archive["input_matrix"], archive["output_matrix"], archive["initial_marking"]
        )


class PetriGenerator:
    """Deterministic state evolution and SHA-256 extraction (Algorithm 1)."""

    def __init__(self, key: SecretKey, nonce: bytes, config: CipherConfig) -> None:
        if len(nonce) != config.nonce_bytes:
            raise ValueError("nonce length does not match config")
        self.key = key
        self.marking = key.initial_marking.copy()
        self.marking[: len(nonce)] ^= np.frombuffer(nonce, dtype=np.uint8)
        self.rng = random.Random(int(self.marking.sum()))
        self.weights = np.arange(1, PLACES + 1, dtype=np.int64)
        self.all_transitions = np.arange(PLACES, dtype=np.int64)
        self.max_input = key.input_matrix.max(axis=1)
        self.injections = 0
        for _ in range(config.mixing_steps + config.warmup_steps):
            self.next_byte()

    def enabled_transitions(self) -> IntArray:
        # Places holding at least their maximum input weight cannot disable
        # any transition. Filtering them is exactly equivalent to testing I<=M
        # over the full matrix, and avoids most redundant comparisons.
        constrained = np.flatnonzero(self.marking < self.max_input)
        if not constrained.size:
            return self.all_transitions
        enabled = np.all(
            self.key.input_matrix[constrained] <= self.marking[constrained, None], axis=0
        )
        return np.flatnonzero(enabled)

    def evolve(self, auxiliary: int) -> None:
        """Fire one transition; recover halts in five-token batches."""
        enabled = self.enabled_transitions()
        counter = 0
        while not enabled.size:
            for _ in range(5):
                place = (auxiliary + counter) % PLACES
                self.marking[place] += 1
                counter += 1
            enabled = self.enabled_transitions()
        self.injections += counter
        weighted_sum = int(self.weights @ self.marking)
        transition = int(enabled[weighted_sum % enabled.size])
        self.marking -= self.key.input_matrix[:, transition]
        self.marking += self.key.output_matrix[transition]

    def next_byte(self) -> int:
        # Algorithm 2 draws r_i even if this step never enters halt recovery.
        auxiliary = self.rng.randrange(256)
        self.evolve(auxiliary)
        state_bytes = self.marking.astype("<i8", copy=False).tobytes(order="C")
        return hashlib.sha256(state_bytes).digest()[0]


def generate_keystream(key: SecretKey, nonce: bytes, config: CipherConfig, length: int) -> bytes:
    if length < 0:
        raise ValueError("length must be nonnegative")
    generator = PetriGenerator(key, nonce, config)
    return bytes(generator.next_byte() for _ in range(length))


def encrypt(
    plaintext: bytes, key: SecretKey, config: CipherConfig, nonce: bytes | None = None
) -> bytes:
    """Algorithm 2 encryption; returns exactly nonce || ciphertext."""
    nonce = secrets.token_bytes(config.nonce_bytes) if nonce is None else nonce
    generator = PetriGenerator(key, nonce, config)
    ciphertext = bytearray(len(plaintext))
    previous = 0
    for index, value in enumerate(plaintext):
        previous = value ^ generator.next_byte() ^ previous
        ciphertext[index] = previous
    return nonce + ciphertext


def decrypt(blob: bytes, key: SecretKey, config: CipherConfig) -> bytes:
    """Algorithm 2 decryption; feedback always uses incoming ciphertext."""
    if len(blob) < config.nonce_bytes:
        raise ValueError("ciphertext blob is shorter than its nonce")
    nonce, ciphertext = blob[: config.nonce_bytes], blob[config.nonce_bytes :]
    generator = PetriGenerator(key, nonce, config)
    plaintext = bytearray(len(ciphertext))
    previous = 0
    for index, value in enumerate(ciphertext):
        plaintext[index] = value ^ generator.next_byte() ^ previous
        previous = value
    return bytes(plaintext)


def encrypt_with_keystream(plaintext: bytes, stream: bytes) -> bytes:
    """Replay the exact feedback recurrence for untimed controlled experiments."""
    if len(plaintext) != len(stream):
        raise ValueError("plaintext and stream must have equal lengths")
    mixed = np.frombuffer(plaintext, dtype=np.uint8) ^ np.frombuffer(stream, dtype=np.uint8)
    return np.bitwise_xor.accumulate(mixed).tobytes()


def decrypt_with_keystream(ciphertext: bytes, stream: bytes) -> bytes:
    if len(ciphertext) != len(stream):
        raise ValueError("ciphertext and stream must have equal lengths")
    cipher = np.frombuffer(ciphertext, dtype=np.uint8)
    result = cipher ^ np.frombuffer(stream, dtype=np.uint8)
    result = result.copy()
    result[1:] ^= cipher[:-1]
    return result.tobytes()


def extract_keystream(plaintext: bytes, ciphertext: bytes) -> bytes:
    """Recover the used stream for audits with known plaintext and IV=0."""
    return decrypt_with_keystream(ciphertext, plaintext)
