"""A tiny Bloom filter built from scratch (stdlib only).

Bit array of `m` bits, `k = 3` independent hash functions.
"""

from __future__ import annotations

import hashlib

M_BITS = 64
K = 3


def _hash_fnv1a(data: bytes) -> int:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _hash_djb2(data: bytes) -> int:
    h = 5381
    for b in data:
        h = ((h << 5) + h + b) & 0xFFFFFFFFFFFFFFFF
    return h


def _hash_sha256_int(data: bytes) -> int:
    return int.from_bytes(hashlib.sha256(data).digest()[:8], "big")


HASH_FUNCS = (_hash_fnv1a, _hash_djb2, _hash_sha256_int)


class BloomFilter:
    def __init__(self, m_bits: int = M_BITS, k: int = K) -> None:
        self.m_bits = m_bits
        self.k = k
        self.bits = bytearray((m_bits + 7) // 8)

    def _set_bit(self, idx: int) -> None:
        self.bits[idx // 8] |= 1 << (idx % 8)

    def _get_bit(self, idx: int) -> bool:
        return bool(self.bits[idx // 8] & (1 << (idx % 8)))

    def positions(self, word: str) -> list[int]:
        data = word.encode("utf-8")
        return [fn(data) % self.m_bits for fn in HASH_FUNCS[: self.k]]

    def add(self, word: str) -> None:
        for idx in self.positions(word):
            self._set_bit(idx)

    def __contains__(self, word: str) -> bool:
        return all(self._get_bit(idx) for idx in self.positions(word))

    def bits_set(self) -> int:
        return sum(1 for i in range(self.m_bits) if self._get_bit(i))


PRESENT_WORDS = [
    "apple", "banana", "cherry", "date", "elder", "fig",
    "grape", "honey", "iris", "jasmine", "kiwi", "lemon",
]

ABSENT_WORDS = [
    "mango", "nectarine", "orange", "papaya", "quince", "raspberry",
    "strawberry", "tangerine", "ugli", "vanilla", "watermelon", "xigua",
    "yam", "zucchini", "almond", "brazil", "cashew", "damson",
    "endive", "fennel",
]


def main() -> None:
    bf = BloomFilter()
    for word in PRESENT_WORDS:
        bf.add(word)

    print(f"{'word':<14}{'expected':<10}{'reported':<10}{'outcome'}")
    print("-" * 44)

    true_positives = 0
    false_negatives = 0
    false_positives = 0

    for word in PRESENT_WORDS:
        expected = True
        reported = word in bf
        if reported and expected:
            outcome = "true positive"
            true_positives += 1
        elif not reported and expected:
            outcome = "FALSE NEGATIVE"
            false_negatives += 1
        print(f"{word:<14}{str(expected):<10}{str(reported):<10}{outcome}")

    for word in ABSENT_WORDS:
        expected = False
        reported = word in bf
        if reported and not expected:
            outcome = "false positive"
            false_positives += 1
        else:
            outcome = "true negative"
        print(f"{word:<14}{str(expected):<10}{str(reported):<10}{outcome}")

    print("-" * 44)
    print(
        f"bits set: {bf.bits_set()}/{bf.m_bits} | "
        f"true positives: {true_positives} | "
        f"false negatives: {false_negatives} | "
        f"false positives: {false_positives}"
    )


if __name__ == "__main__":
    main()
