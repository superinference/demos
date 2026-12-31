#!/usr/bin/env python3
"""Rank festival short films by average jury score and print stats."""

import json
import os
import sys
from pathlib import Path

DATA_FILE = Path(__file__).with_name("films.json")
BOLD_YELLOW = "\033[1;33m"
RESET = "\033[0m"

HEADERS = ["Rank", "Title", "Director", "Min", "Avg"]
ALIGN = [">", "<", "<", ">", ">"]


def load_films(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    films = data["films"] if isinstance(data, dict) else data
    jury = data.get("jury") if isinstance(data, dict) else None
    if len(films) != 12:
        raise ValueError(f"expected 12 films, found {len(films)}")
    for film in films:
        scores = film["scores"]
        if isinstance(scores, dict):
            if jury and set(scores) != set(jury):
                raise ValueError(f"{film['title']}: scores do not match the jury list")
            values = list(scores.values())
        else:
            values = list(scores)
        if len(values) != 3:
            raise ValueError(f"{film['title']}: expected 3 jury scores, got {len(values)}")
        film["score_values"] = [float(v) for v in values]
        film["avg"] = sum(film["score_values"]) / len(film["score_values"])
    return films, (data.get("festival") if isinstance(data, dict) else None)


def format_table(rows):
    widths = [max(len(str(cell)) for cell in [HEADERS[i], *(row[i] for row in rows)]) for i in range(len(HEADERS))]
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def format_row(cells):
        return "|" + "|".join(f" {str(cell):{ALIGN[i]}{widths[i]}} " for i, cell in enumerate(cells)) + "|"

    lines = [border, format_row(HEADERS), border]
    lines.extend(format_row(row) for row in rows)
    lines.append(border)
    return lines


def main():
    film_list, festival = load_films(DATA_FILE)
    ranked = sorted(film_list, key=lambda f: (-f["avg"], f["runtime_minutes"], f["title"].casefold()))

    rows = [
        [str(i), f["title"], f["director"], str(f["runtime_minutes"]), f"{f['avg']:.2f}"]
        for i, f in enumerate(ranked, start=1)
    ]
    table = format_table(rows)

    use_color = bool(os.environ.get("FORCE_COLOR")) or (sys.stdout.isatty() and not os.environ.get("NO_COLOR"))

    if festival:
        print(f"\n{festival} — Jury Ranking\n")
    print(table[0])
    print(table[1])
    print(table[2])
    print(f"{BOLD_YELLOW}{table[3]}{RESET}" if use_color else table[3])
    for line in table[4:]:
        print(line)

    all_scores = [score for f in film_list for score in f["score_values"]]
    avg_jury = sum(all_scores) / len(all_scores)
    top_three = ranked[:3]
    avg_top_runtime = sum(f["runtime_minutes"] for f in top_three) / len(top_three)
    winner = ranked[0]

    print()
    print(f"Average jury score (all {len(film_list)} films, {len(all_scores)} scores): {avg_jury:.2f}")
    print(f"Average runtime of the top three films: {avg_top_runtime:.1f} min")
    print(f"Winner: {winner['title']} (dir. {winner['director']}) — average score {winner['avg']:.2f}")


if __name__ == "__main__":
    main()