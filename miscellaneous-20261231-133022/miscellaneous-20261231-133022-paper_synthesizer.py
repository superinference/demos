"""Paper Synthesizer: parse, inspect, and render a compact text score."""

from __future__ import annotations

import hashlib
import re
import sys
import unittest
from dataclasses import dataclass
from typing import Iterable


NOTE_RE = re.compile(r"\A([A-Ga-g])([#b]?)(-?\d+):(\d+)\Z")
NATURAL_PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
CHORD_NAMES = {
    (0, 4, 7): "major",
    (0, 3, 7): "minor",
    (0, 3, 6): "diminished",
}


@dataclass(frozen=True)
class Note:
    name: str
    octave: int
    duration: int

    @property
    def midi(self) -> int:
        return (self.octave + 1) * 12 + NATURAL_PITCH[self.name[0]] + (1 if "#" in self.name else -1 if "b" in self.name else 0)

    @property
    def pitch_class(self) -> int:
        return self.midi % 12


def parse_score(text: str) -> list[Note]:
    """Parse whitespace-separated NOTE:DURATION tokens; | is a visual bar separator."""
    notes: list[Note] = []
    for token in text.replace("|", " ").split():
        match = NOTE_RE.fullmatch(token)
        if not match:
            raise ValueError(f"invalid note token: {token!r}")
        letter, accidental, octave_text, duration_text = match.groups()
        duration = int(duration_text)
        octave = int(octave_text)
        if duration <= 0:
            raise ValueError(f"duration must be positive: {token!r}")
        if not -1 <= octave <= 9:
            raise ValueError(f"octave out of range: {token!r}")
        notes.append(Note(letter.upper() + accidental, octave, duration))
    if not notes:
        raise ValueError("score is empty")
    validate_score(notes)
    return notes


def validate_score(notes: Iterable[Note], steps: int = 16) -> None:
    notes = list(notes)
    if not notes:
        raise ValueError("score is empty")
    total = sum(note.duration for note in notes)
    if total != steps:
        raise ValueError(f"score must span exactly {steps} steps, got {total}")
    if any(note.duration <= 0 for note in notes):
        raise ValueError("durations must be positive")


def timing(notes: Iterable[Note]) -> list[tuple[int, int, Note]]:
    """Return (start, end, note) intervals in score time."""
    position = 0
    result = []
    for note in notes:
        result.append((position, position + note.duration, note))
        position += note.duration
    return result


def render_piano_roll(notes: Iterable[Note], steps: int = 16) -> str:
    notes = list(notes)
    validate_score(notes, steps)
    rows = sorted({note.midi for note in notes}, reverse=True)
    intervals = timing(notes)
    lines = ["      " + " ".join(f"{step + 1:02d}" for step in range(steps))]
    for midi in rows:
        label = next(note.name + str(note.octave) for note in notes if note.midi == midi)
        cells = [".."] * steps
        for start, end, note in intervals:
            if note.midi == midi:
                for index in range(start, end):
                    cells[index] = "##"
        lines.append(f"{label:>5} " + " ".join(cells))
    return "\n".join(lines)


def harmony(notes: Iterable[Note]) -> list[str]:
    """Label each contiguous four-step phrase by its pitch-class collection."""
    notes = list(notes)
    validate_score(notes)
    labels = []
    for phrase_start in range(0, 16, 4):
        pitch_classes = sorted({note.pitch_class for start, end, note in timing(notes) if start < phrase_start + 4 and end > phrase_start})
        best = "cluster"
        for root in pitch_classes:
            intervals = tuple(sorted((pitch - root) % 12 for pitch in pitch_classes))
            if intervals in CHORD_NAMES:
                best = f"{PITCH_NAMES[root]} {CHORD_NAMES[intervals]}"
                break
        labels.append(f"steps {phrase_start + 1:02d}-{phrase_start + 4:02d}: {best} ({', '.join(PITCH_NAMES[p] for p in pitch_classes)})")
    return labels


def checksum(notes: Iterable[Note]) -> str:
    normalized = " ".join(f"{note.name}{note.octave}:{note.duration}" for note in notes)
    return hashlib.sha256(normalized.encode("ascii")).hexdigest()[:12]


DEFAULT_SCORE = "C4:2 E4:2 G4:4 | F4:2 A4:2 C5:4"


def report(score_text: str) -> str:
    notes = parse_score(score_text)
    return "\n".join([
        "PAPER SYNTHESIZER",
        "=================",
        f"Score: {score_text}",
        "",
        "Piano roll (16 steps; ## = sounding):",
        render_piano_roll(notes),
        "",
        "Harmony:",
        *[f"- {label}" for label in harmony(notes)],
        "",
        f"Checksum: {checksum(notes)}",
    ])


class PaperSynthesizerTests(unittest.TestCase):
    def test_parsing_normalizes_case_and_bars(self):
        notes = parse_score("c4:2 | E4:2 G4:12")
        self.assertEqual([note.name for note in notes], ["C", "E", "G"])
        self.assertEqual([note.duration for note in notes], [2, 2, 12])

    def test_validation_rejects_wrong_total(self):
        with self.assertRaises(ValueError):
            parse_score("C4:2 E4:2")

    def test_timing_is_contiguous(self):
        intervals = timing(parse_score(DEFAULT_SCORE))
        self.assertEqual([(start, end) for start, end, _ in intervals], [(0, 2), (2, 4), (4, 8), (8, 10), (10, 12), (12, 16)])

    def test_rendering_has_sixteen_columns(self):
        rendered = render_piano_roll(parse_score(DEFAULT_SCORE))
        rows = rendered.splitlines()
        self.assertEqual(len(rows[0].split()), 16)
        self.assertIn("C5", rendered)
        self.assertIn("##", rendered)

    def test_checksum_is_deterministic(self):
        notes = parse_score(DEFAULT_SCORE)
        self.assertEqual(checksum(notes), checksum(notes))


if __name__ == "__main__":
    if "test" in sys.argv[1:]:
        unittest.main(argv=[sys.argv[0]])
    else:
        score = " ".join(argument for argument in sys.argv[1:] if argument != "--demo") or DEFAULT_SCORE
        try:
            print(report(score))
        except ValueError as error:
            raise SystemExit(f"error: {error}")
