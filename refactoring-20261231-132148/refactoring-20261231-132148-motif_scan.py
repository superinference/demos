#!/usr/bin/env python3
"""Compare a deliberately slow DNA motif scan with an indexed scan."""

from __future__ import annotations

import argparse

DNA = (
    "ACGTGACCTGACCGTACGTAGGCTAACCGTTAACGGTACGTACCTGATCGGATCGA"
    "ACGTACGTGACCTAGGCTAACCGTTACGTGACCTGACCGTACGTAGGCTAACCGTTA"
    "ACGGTACGTACCTGATCGGATCGAACGTACGTGACCTAGGCTAACCGTTACGTGACC"
    "TGACCGTACGTAGGCTAACCGTTAACGGTACGTACCTGATCGGATCGAACGTACGTG"
    "ACCTAGGCTAACCGTTACGTGACCTGACCGTACGTAGGCTAACCGTTAACGGTACGT"
    "ACCTGATCGGATCGAACGTACGTGACCTAGGCTAACCGTTACGTGACCTGACCGTAC"
    "GTAGGCTAACCGTTAACGGTACGTACCTGATCGGATCGAACGTACGTGACCTAGGCT"
    "AACCGTTACGTGACCTGACCGTACGTAGGCTAACCGTTAACGGTACGTACCTGATCG"
    "GATCGAACGTACGTGACCTAGGCTAACCGTTACGTGACCTGACCGTACGTAGGCTAA"
    "CCGTTAACGGTACGTACCTGATCGGATCGAACGTACGTGACCTAGGCTAACCGTT"
)

MOTIFS = (
    "ACGT", "GACCT", "AACCG", "CGTAC", "GCTAAC", "GATCGA",
    "TTAAC", "GGATC", "ACCTG", "GTACG", "CCGTT", "TAGGCT",
)


def slow_scan(sequence: str, motifs: tuple[str, ...]) -> dict[str, list[int]]:
    """Scan every possible position independently for every motif."""
    results: dict[str, list[int]] = {}
    for motif in motifs:
        positions = []
        for position in range(len(sequence) - len(motif) + 1):
            if sequence[position:position + len(motif)] == motif:
                positions.append(position)
        results[motif] = positions
    return results


def indexed_scan(sequence: str, motifs: tuple[str, ...]) -> dict[str, list[int]]:
    """Index each sequence substring once, then look up each motif."""
    index: dict[str, list[int]] = {}
    lengths = {len(motif) for motif in motifs}
    for length in lengths:
        for position in range(len(sequence) - length + 1):
            substring = sequence[position:position + length]
            index.setdefault(substring, []).append(position)
    return {motif: index.get(motif, []).copy() for motif in motifs}


def format_results(results: dict[str, list[int]]) -> str:
    return "\n".join(
        f"{motif}: {', '.join(map(str, positions)) or 'none'}"
        for motif, positions in results.items()
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slow", action="store_true", help="use repeated slicing")
    parser.add_argument("--fast", action="store_true", help="use the indexed scan")
    args = parser.parse_args()

    if args.slow and args.fast:
        parser.error("choose at most one scan mode")
    scanner = slow_scan if args.slow else indexed_scan
    print(format_results(scanner(DNA, MOTIFS)))


if __name__ == "__main__":
    main()
