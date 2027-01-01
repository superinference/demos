from datetime import datetime, timedelta
from random import Random


SPECIES = (
    "American Robin",
    "Barn Swallow",
    "Blue Jay",
    "European Starling",
    "House Sparrow",
    "Mourning Dove",
    "Northern Cardinal",
    "Red-winged Blackbird",
)


def make_sightings():
    rng = Random(2027)
    start = datetime(2027, 1, 1)
    return [
        (rng.choice(SPECIES), start + timedelta(minutes=rng.randrange(30 * 24 * 60)))
        for _ in range(1200)
    ]


def main():
    sightings = make_sightings()
    totals = {}
    for species, sighted_at in sightings:
        if species in totals:
            count, earliest = totals[species]
            totals[species] = (count + 1, min(earliest, sighted_at))
        else:
            totals[species] = (1, sighted_at)

    print("Species\tCount\tEarliest sighting")
    for species in sorted(totals):
        count, earliest = totals[species]
        print(f"{species}\t{count}\t{earliest:%Y-%m-%d %H:%M}")


if __name__ == "__main__":
    main()
