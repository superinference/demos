"""Merge meeting intervals expressed as integer minutes."""


def merge_intervals(intervals):
    """Return sorted, merged intervals; reject malformed or reversed ranges.

    Zero-length intervals are valid. Intervals sharing an endpoint are merged.
    """
    validated = []
    for interval in intervals:
        try:
            start, end = interval
        except (TypeError, ValueError) as exc:
            raise ValueError("Each interval must contain two integer minutes") from exc
        if type(start) is not int or type(end) is not int:
            raise ValueError("Each interval must contain two integer minutes")
        if start > end:
            raise ValueError("Interval start must not exceed its end")
        validated.append((start, end))

    merged = []
    for start, end in sorted(validated):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


if __name__ == "__main__":
    meetings = [(30, 45), (0, 15), (15, 35), (60, 75)]
    print(f"{meetings} -> {merge_intervals(meetings)}")
